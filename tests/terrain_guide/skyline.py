"""Can sparse heights predict terrain obstruction at a fixed 0.1 degree elevation?

Each chart pays for 256 parents and the centre. The second trial spends
16 more heights per world on four complete cardinal neighbourhoods.
The directional sweep is a control, separate from the generated primary.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

from edges import SAMPLE, observe, read_grid
from evaluate import linear
from holdout import natural, wide, wide_fit
from scales import CONTROLS

ELEVATION = 0.1
EQUATOR = [(0, 0), (0, 90)]
SITES = [(a, b) for a in (-60, -30, 30, 60) for b in (-135, -45, 45, 135)]
FEATURES = ["intercept", "near", "disagreement", "peakDeg"]


def horizon(z, pitch, sphere, planar=False):
    """Independent replay of the dry disk in Bodies modules/exposure/exposure.h."""
    az = np.radians(np.arange(72)*5.)[:, None]
    east, north = np.sin(az), np.cos(az)
    # Sample both families of grid crossings. Clamp crossings beyond
    # the disk to its rim, so repeated samples cannot change the maximum.
    rates = np.abs(np.hstack([east, north]))
    steps = np.minimum(15, np.arange(1, 16)/np.maximum(rates[..., None], 1e-15))
    steps = steps.reshape(72, 30)
    yx = np.array([15 + north*steps, 15 + east*steps])
    angle = steps*pitch/sphere
    result = []
    for chart in z:
        dz = map_coordinates(chart, yx, order=1, mode="nearest") - chart[15, 15]
        r = sphere + chart[15, 15] + dz
        rise, run = dz - 2*r*np.sin(angle/2)**2, r*np.sin(angle)
        if planar:
            rise, run = dz, steps*pitch
        result.append(np.degrees(np.maximum(0, np.arctan2(rise, run).max(axis=1))))
    return np.stack(result)


def surveys(seed, body, material, sampler, archive):
    if archive:
        samples = []
        for folder in archive:
            data = json.loads((folder/f"{seed}-{body}.json").read_text())
            assert (data["seed"], data["body"]) == (seed, body)
            samples.extend(c["sample"] for c in data["charts"])
        radius = samples[0]["radius"]
    else:
        local = observe(sampler, seed, body, 0, 0, 960)["targets"][0]
        assert local["bodies.landscape-spacing"]["status"] == "unsupported"
        radius = math.ceil(15*local["bodies.site-elevation"]["resolutionM"])
        samples = [observe(sampler, seed, body, a, b, radius) for a, b in EQUATOR + SITES]
    grids, horizons, visibility = [], [], []
    for sample, (a, b) in zip(samples, EQUATOR + SITES, strict=True):
        assert sample["anchor"] == dict(latitudeDeg=a, longitudeDeg=b, heightM=0)
        target = sample["targets"][0]
        assert sample["parent"] == target["id"] == body
        r, z = read_grid(sample, radius, material)
        if grids:
            assert sphere == r
        sphere = r
        record = target["bodies.horizon"]
        assert record["status"] == "available" and record["unit"] == "degree"
        assert len(record["value"]) == 72
        grids.append(z)
        horizons.append(record["value"])
        visibility.append(target["bodies.slope-incidence"]["primary"]["visibility"])
    z, truth = np.stack(grids), np.array(horizons)
    pitch = radius/15
    np.testing.assert_allclose(horizon(z, pitch, sphere), truth, atol=1e-10, rtol=0)
    return z[:2], z[2:], truth[2:], pitch, sphere, Counter(visibility[2:])


def errors(h, truth):
    return np.sum((h >= ELEVATION) != (truth >= ELEVATION), axis=1)


def metrics(h, truth):
    actual, predicted = truth >= ELEVATION, h >= ELEVATION
    return dict(rmsDeg=float(np.sqrt(np.mean((h-truth)**2))),
                falseClear=int(np.sum(actual & ~predicted)),
                falseBlock=int(np.sum(predicted & ~actual)),
                chartErrors=errors(h, truth).tolist())


def estimates(parent, centre, pitch, sphere, weights):
    fields = dict(linear=linear(parent), natural=natural(parent), fit13=wide(parent, weights))
    for z in fields.values():
        assert np.array_equal(z[:, ::2, ::2], parent)
        z[:, 15, 15] = centre
    h = {key: horizon(z, pitch, sphere) for key, z in fields.items()}
    # Ranking sees only the two untrained interpolators and the paid centre.
    near = np.sum(abs(h["natural"]-ELEVATION) <= ELEVATION/2, axis=1)
    x = np.column_stack([np.ones(len(parent)), near, errors(h["linear"], h["natural"]),
                         h["natural"].max(axis=1)])
    return fields, h, x


def run(sampler, archive):
    data = {f"{s}/{b}": surveys(s, b, m, sampler, archive) for s, b, m in CONTROLS}
    worlds, designs = {}, {}
    for name, (_, z, truth, pitch, sphere, visibility) in data.items():
        # Fit the interpolator on eight equatorial charts from other worlds.
        train = np.concatenate([row[0] for key, row in data.items() if key != name])
        weights = wide_fit(train)
        fields, h, x = estimates(z[:, ::2, ::2].copy(), z[:, 15, 15].copy(), pitch, sphere, weights)
        # All charts with four more measurements give training labels and
        # an upper budget comparison. They are never inputs to the selector.
        for key, y in fields.items():
            y[:, 14:17, 14:17] = z[:, 14:17, 14:17]  # four corners already known
            h[key+"Plus4"] = horizon(y, pitch, sphere)
        h["planarFull"] = horizon(z, pitch, sphere, planar=True)
        scores = {key: metrics(q, truth) for key, q in h.items()}
        worlds[name] = dict(pitchM=pitch, referenceRadiusM=sphere, primary=visibility,
                            blocked=int(np.sum(truth >= ELEVATION)), peakDeg=float(truth.max()),
                            interpolation=[w.tolist() for w in weights],
                            scores=scores, horizonDeg=truth.tolist())
        base, patched = h["natural"], h["naturalPlus4"]
        saved = errors(base, truth) - errors(patched, truth)
        designs[name] = x, saved, base, patched

    for name, (x, _, base, patched) in designs.items():
        # Learn the signed number of errors avoided per chart. Each fold
        # excludes its entire test world from both inputs and labels.
        train = [row for key, row in designs.items() if key != name]
        a, b = (np.concatenate([row[i] for row in train]) for i in (0, 1))
        weights = np.linalg.lstsq(a, b, rcond=None)[0]
        plans = {"even": np.arange(0, 16, 5)}
        for key, priority in (("near", x[:, 1]), ("disagreement", x[:, 2]), ("fit", x@weights)):
            plans[key] = np.argsort(-priority, kind="stable")[:4]
        world = worlds[name]
        world.update(weights=weights.tolist(), features=x.tolist(), plans={})
        for key, indices in plans.items():
            assert len(set(indices)) == 4
            pred = base.copy()
            pred[indices] = patched[indices]
            world["plans"][key] = dict(charts=indices.tolist(), **metrics(pred, data[name][2]))
    return dict(elevationDeg=ELEVATION, azimuthStepDeg=5, seconds=36000, sites=SITES,
                features=FEATURES, worlds=worlds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--sample", type=Path, default=SAMPLE)
    source.add_argument("--archive", nargs=2, type=Path, metavar=("EQUATOR", "VALIDATION"))
    args = parser.parse_args()
    report = run(args.sample, args.archive)
    with args.output.open("x") as out:
        json.dump(report, out, allow_nan=False, indent=2)
        out.write("\n")
