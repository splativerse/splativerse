"""Test independent dry-v1 charts against a common physical edge on each held-out world.

Heights come from Bodies. The overlapping tiles and interpolation are an offline
experiment. Grades use the reference chart's adjacent probes, in metres per metre.
"""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess

for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
from scipy.ndimage import map_coordinates

from holdout import natural, wide, wide_fit
from scales import CONTROLS

SAMPLE = Path(__file__).resolve().parents[3] / "bodies/build/bin/sample"

# Reference latitude, longitude, centre separation from the reference in grid steps.
SITES = {"equator0": (0, 0, 9), "equator90": (0, 90, 9), "equator45": (0, 45, 9),
         "halfStep": (0, 45, 9.5), "dateLine": (60, 180, 9)}
ROWS = np.arange(-10, 11)
# Centre, west, east, south, north on the reference chart.
X = np.broadcast_to([0, -1, 1, 0, 0], (len(ROWS), 5))
Y = ROWS[:, None] + [0, 0, 0, -1, 1]


def frame(lat, lon):
    a, b = np.radians([lat, lon])
    up = np.array([np.cos(a)*np.sin(b), np.sin(a), np.cos(a)*np.cos(b)])
    east = np.array([np.cos(b), 0, -np.sin(b)])
    return np.array([east, np.cross(up, east), up])


def direction(basis, x, y, step):
    """Great-circle chart used by Bodies. One step subtends step radians."""
    angle = np.hypot(x, y) * step
    scale = step * np.sinc(angle / np.pi)
    return np.stack([x*scale, y*scale, np.cos(angle)], axis=-1) @ basis


def inverse(basis, points, step):
    x, y, z = np.moveaxis(points @ basis.T, -1, 0)
    angle = np.arctan2(np.hypot(x, y), z)
    scale = 1 / (step * np.sinc(angle / np.pi))
    x, y = x*scale, y*scale
    assert np.max(abs(direction(basis, x, y, step) - points)) < 1e-14
    return x + 15, y + 15


def read_grid(sample, radius, material):
    assert (sample["radius"], sample["seconds"], sample["resolutionM"]) == (radius, 36000, 2)
    target = sample["targets"][0]
    interface = target["bodies.interface-material"]
    assert interface["value"] == material
    assert interface["status"] == ("available" if material else "unknown")
    spacing = target["bodies.landscape-spacing"]
    assert spacing["status"] == "available" and spacing["value"] == radius/15
    assert "dry-v1" in spacing["validity"] and spacing["unit"] == "m"
    grid = spacing["grid"]
    assert grid["side"] == 31 and grid["order"] == "east then north from southwest"
    assert grid["seaLevelM"] is None
    sphere = grid["referenceRadiusM"]
    assert math.isclose(spacing["resolutionM"], sphere*np.pi/360, rel_tol=1e-12)
    assert radius == math.ceil(15 * spacing["resolutionM"])
    z = np.array(grid["groundM"]).reshape(31, 31)
    assert np.isfinite(z).all()
    return sphere, z


def observe(sampler, seed, body, lat, lon, radius):
    site = dict(id="site", kind="scene", parent=body, asset="survey/reference",
                latitude=lat, longitude=lon, height=0)
    data = "".join(json.dumps(row) + "\n" for row in (dict(id="star", seed=seed), site))
    command = [sampler, "--with=landscape", "site", "0", "0",
               "0", "36000", str(radius), "--resolution=2", body]
    sample = json.loads(subprocess.check_output(command, input=data, text=True, timeout=15))
    assert sample["anchor"] == dict(latitudeDeg=lat, longitudeDeg=lon, heightM=0)
    assert sample["parent"] == sample["targets"][0]["id"] == body
    return sample


def controls(sampler, folder, seed, body, material):
    """Use ordinary captured site records when supplied, or sample fresh controls."""
    local = observe(sampler, seed, body, 0, 0, 960)["targets"][0]
    assert local["bodies.landscape-spacing"]["status"] == "unsupported"
    source = local["bodies.site-elevation"]
    assert source["status"] == "available" and source["resolutionM"] > 960
    radius = math.ceil(15 * source["resolutionM"])
    if folder is None:
        samples = [observe(sampler, seed, body, 0, lon, radius) for lon in (0, 90)]
    else:
        capture = json.loads((folder / f"{seed}-{body}.json").read_text())
        assert (capture["seed"], capture["body"]) == (seed, body)
        samples = [chart["sample"] for chart in capture["charts"]]
    charts, spheres = [], []
    for lon, sample in zip((0, 90), samples, strict=True):
        assert sample["anchor"] == dict(latitudeDeg=0, longitudeDeg=lon, heightM=0)
        assert sample["targets"][0]["id"] == body
        sphere, z = read_grid(sample, radius, material)
        assert sample["targets"][0]["bodies.landscape-spacing"]["resolutionM"] == source["resolutionM"]
        charts.append(z)
        spheres.append(sphere)
    assert spheres[0] == spheres[1]
    print(f"{seed}/{body}", "support (m)", source["resolutionM"], "spacing (m)", radius/15)
    return radius, spheres[0], np.stack(charts)


def project(tile, coords, side, margin, weights):
    # Parent columns 12 and 3 are the nominal inner edges for west and east.
    # Retain the same outer boundary while varying the inward overlap.
    start, stop = (0, 24+2*margin) if side == -1 else (6-2*margin, 30)
    field = tile[:, start:stop+1]
    x, y = coords
    assert x.min() >= start and x.max() <= stop and y.min() >= 0 and y.max() <= 30
    at = np.array([y, x-start])
    parent = field[None, ::2, ::2]
    result = {}
    for method, z, stride in (("full", field, 1), ("linear", parent[0], 2),
                              ("natural", natural(parent)[0], 1),
                              ("fit13", wide(parent, weights)[0], 1)):
        sample_stride = 2 // stride
        assert np.array_equal(z[::sample_stride, ::sample_stride], parent[0])
        result[method] = map_coordinates(z, at/stride, order=1, mode="constant", cval=np.nan)
        assert np.isfinite(result[method]).all()
    return result


def measures(z, points, sphere):
    """Compare signed east and north grades along the same two surface arcs."""
    def grade(a, b):
        angle = 2*np.arcsin(np.linalg.norm(points[:, a]-points[:, b], axis=1)/2)
        return (z[:, b] - z[:, a]) / (sphere*angle)
    return np.column_stack([z[:, 0], grade(1, 2), grade(3, 4)])


def metrics(delta):
    h = delta[..., 0]
    return dict(heightRmseM=np.sqrt(np.mean(h**2)), maxHeightM=np.max(abs(h)),
                eastGradeRmse=np.sqrt(np.mean(delta[..., 1]**2)),
                northGradeRmse=np.sqrt(np.mean(delta[..., 2]**2)),
                gradeVectorRms=np.sqrt(np.mean(np.sum(delta[..., 1:]**2, axis=-1))))


def trial(sampler, seed, body, radius, sphere, material, site, weights, archive):
    def query(a, b):
        sample = observe(sampler, seed, body, a, b, radius)
        reference, grid = read_grid(sample, radius, material)
        assert reference == sphere
        return grid

    lat, lon, distance = SITES[site]
    basis = frame(lat, lon)
    step = radius/15/sphere
    points = direction(basis, X, Y, step)
    truth = query(lat, lon)
    if lat == 0 and lon in (0, 90):
        assert np.array_equal(truth, archive[lon//90])
    # Cross-check projection, row orientation and physical probe locations
    # against newly anchored provider samples off both axes of the reference.
    for row, probe in [(2, 1), (-3, 2)]:
        v = points[row, probe]
        a, b = np.degrees([np.arcsin(v[1]), np.arctan2(v[0], v[2])])
        direct = query(a, b)
        assert abs(direct[15, 15] - truth[15+Y[row, probe], 15+X[row, probe]]) < 1e-6
    ref = measures(truth[15+Y, 15+X], points, sphere)
    anchors, projections = [], []
    for side in (-1, 1):
        vector = direction(basis, side*distance, 0, step)
        a, b = np.degrees([np.arcsin(vector[1]), np.arctan2(vector[0], vector[2])])
        anchors.append([a, b])
        tile = query(a, b)
        coords = inverse(frame(a, b), points, step)
        projections.append({m: project(tile, coords, side, m, weights) for m in (2, 3)})
    # The height probes lie on the angular bisector of the two tile centres.
    axes = [frame(*anchor)[2] for anchor in anchors]
    assert np.max(abs(points[:, 0] @ (axes[0] - axes[1]))) < 1e-14
    result = {}
    for margin in (2, 3):
        west, east = (p[margin] for p in projections)
        for method in west:
            a, b = [measures(f[method], points, sphere) for f in (west, east)]
            errors = np.stack([a-ref, b-ref])
            result[f"{method}-{margin}"] = dict(
                gap=metrics(a-b), error=metrics(errors),
                west=a.tolist(), east=b.tolist())
    for name in ("linear", "full"):
        for side in ("west", "east"):
            np.testing.assert_allclose(result[f"{name}-2"][side], result[f"{name}-3"][side],
                                       atol=1e-9, rtol=0)
        del result[f"{name}-2"]
    if lat == 0 and distance == 9:
        # At the equator, the centre probe lands exactly on both full grids.
        for side in ("west", "east"):
            assert abs(result["full-3"][side][10][0] - ref[10, 0]) < 1e-8
    return dict(reference=ref.tolist(), anchorsDeg=anchors, methods=result)


def summarize(worlds):
    """Give each surveyed edge equal weight, retaining each worst point."""
    summary = {}
    for group, keys in [("all", SITES), *((k, [k]) for k in SITES)]:
        sites = [(w, k, world["sites"][k]) for w, world in worlds.items() for k in keys]
        summary[group] = {}
        for method in sites[0][2]["methods"]:
            rows = [site["methods"][method] for _, _, site in sites]
            peak = int(np.argmax([r["gap"]["maxHeightM"] for r in rows]))
            worst = rows[peak]
            index = int(np.argmax(abs(np.array(worst["west"])[:, 0] - np.array(worst["east"])[:, 0])))
            summary[group][method] = dict(
                medianGapM=np.median([r["gap"]["heightRmseM"] for r in rows]),
                medianErrorM=np.median([r["error"]["heightRmseM"] for r in rows]),
                medianGradeGap=np.median([r["gap"]["gradeVectorRms"] for r in rows]),
                medianGradeError=np.median([r["error"]["gradeVectorRms"] for r in rows]),
                maxGapM=worst["gap"]["maxHeightM"],
                worst=[*sites[peak][:2], int(ROWS[index])])
    return summary


def study(sampler, folder):
    worlds, charts = {}, {}
    for seed, body, material in sorted(CONTROLS, key=lambda row: str(row[0])):
        key = f"{seed}/{body}"
        radius, sphere, charts[key] = controls(sampler, folder, seed, body, material)
        worlds[key] = dict(seed=seed, body=body, radius=radius, sphere=sphere, material=material)
    assert len(charts) == 5
    for key, world in worlds.items():
        train = np.concatenate([z for k, z in charts.items() if k != key])
        assert train.shape == (8, 31, 31)
        weights = wide_fit(train)
        sites = {s: trial(sampler, **world, site=s, weights=weights, archive=charts[key]) for s in SITES}
        assert sites["equator45"]["reference"] == sites["halfStep"]["reference"]
        world.update(sites=sites, spacingM=world["radius"]/15)
    return dict(sites=SITES, rows=ROWS.tolist(), fields=["heightM", "eastGrade", "northGrade"],
                summary=summarize(worlds), worlds=worlds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New JSON file with profiles and summary metrics")
    parser.add_argument("--sample", type=Path, default=SAMPLE,
                        help="Bodies sample binary (default: sibling bodies/build/bin/sample)")
    parser.add_argument("--charts", type=Path,
                        help="Read five SEED-BODY.json files with seed, body and charts[].sample "
                             "at 0 and 90 degrees east. Otherwise resample the training controls.")
    args = parser.parse_args()
    result = study(args.sample.resolve(), args.charts)
    with args.output.open("x") as out:
        json.dump(result, out, allow_nan=False)
        out.write("\n")
    for method, values in result["summary"]["all"].items():
        print(method, "max gap (m)", values["maxGapM"], "at", *values["worst"])
