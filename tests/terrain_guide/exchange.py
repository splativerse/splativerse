"""Check a 16 m coastal exchange at unchanged heights using fresh or archived surveys."""
import argparse
import json
import math
from pathlib import Path
from typing import NamedTuple

import numpy as np

from evaluate import rmse
from catchments import position, query
from holdout import HIDDEN, natural, wide
from regolith import PAIRS
from scales import CONTROLS

PITCH = 16
AREA = PITCH**2
DENSITY = 1600  # kg/m³, hypothetical uniform bulk density
ANCHOR = np.s_[2:-2:2, 2:-2:2]  # Exactly retained cells with four neighbours.
SHIFT = 64  # Charts were centred this far east of the direct 16 m surveys.
DIRECT = (15, 15 - SHIFT // PITCH)


def coasts():
    for seed, body, pair in PAIRS:
        sites = dict(zip(("hollow", "crest", "wet"), pair, strict=True))
        if seed == 5158:
            # Seam is 16 m east and 320 m south of steep. Keep full precision
            # for the second projection before the terminal rounds to 12 places.
            sites.update(peak=(2.151630100181, -134.994618263594),
                         steep=(2.156873156033, -135.000287987272),
                         seam=(2.1539953268872587, -135.00014399407198))
        yield seed, body, sites


def capture(points, charts, controls):
    """Use the normal terminal with temporary profiles. Keep each raw sample."""
    for folder in (points, charts, controls):
        folder.mkdir()
    for seed, body, locations in coasts():
        direct = query(seed, body, [(lat, lon, PITCH) for lat, lon in locations.values()])
        (points / f"{seed}.json").write_text(json.dumps(direct, allow_nan=False) + "\n")
        east = []
        for sample, (lat, lon) in zip(direct, locations.values(), strict=True):
            grid = sample["targets"][0]["bodies.landscape-spacing"]["grid"]
            anchor = dict(latitudeDeg=lat, longitudeDeg=lon)
            east.append((*position(anchor, SHIFT, 0, grid["referenceRadiusM"]), 240))
        shifted = query(seed, body, east)
        (charts / f"{seed}.json").write_text(json.dumps(shifted, allow_nan=False) + "\n")
    for seed, body, _ in CONTROLS:
        local, = query(seed, body, [(0, 0, 960)], life=False)
        pitch = local["targets"][0]["bodies.site-elevation"]["resolutionM"]
        assert pitch > 960
        samples = query(seed, body, [(0, lon, math.ceil(15*pitch)) for lon in (0, 90)], life=False)
        data = dict(seed=seed, body=body, charts=[dict(sample=s) for s in samples])
        (controls / f"{seed}-{body}.json").write_text(json.dumps(data, allow_nan=False) + "\n")


class Budget(NamedTuple):
    initial: np.ndarray
    incoming: np.ndarray
    outgoing: np.ndarray

    @property
    def net(self):
        return self.incoming - self.outgoing

    @property
    def final(self):
        return self.initial + self.net

    @property
    def residual_kg(self):
        return float(abs(self.final.sum() - self.initial.sum()) * AREA * DENSITY)


def exchange(z, depth=.5, mobility=8.):
    """Each edge gets a single signed transfer. No flux through the perimeter."""
    assert np.isfinite(z).all() and z.ndim == 2 and min(depth, mobility) >= 0
    head = np.maximum(0., z)
    result = Budget((z > 0)*depth, np.zeros_like(head), np.zeros_like(head))
    for left, right in [(np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])]:
        requested = (head[left] - head[right]) * mobility / AREA
        flow = np.clip(requested, -depth/4, depth/4)
        for source, sink, flux in [(left, right, flow), (right, left, -flow)]:
            sent = np.maximum(0., flux)
            result.outgoing[source] += sent
            result.incoming[sink] += sent
    assert np.all(result.outgoing <= result.initial)
    assert np.all(result.outgoing[z <= 0] == 0) and result.final.min() >= 0
    assert result.residual_kg < 1e-6 and abs(result.net.sum()) < 1e-10
    return result


def observation(sample, body):
    target, = sample["targets"]
    assert sample["parent"] == body == target["id"]
    assert sample["frame"] == "site.point" and sample["seconds"] == 36000 and sample["resolutionM"] == 2
    fields = [target["bodies.regolith-" + name] for name in ("in", "out", "depth")]
    status, = {f["status"] for f in fields}
    if status != "available":
        assert all(f["value"] is None for f in fields)
        return dict(status=status, reason=fields[0]["none"], exchangeM=None)
    # Depth revision 2 adds a scenario bound without changing the nominal
    # exchange. Retain the original reports for comparison.
    assert all(f["revision"] == "1" for f in fields[:2])
    assert fields[2]["revision"] in ("1", "2")
    assert all(f["unit"] == "m" and f["resolutionM"] == 2*sample["radius"] and
               f["value"] >= 0 for f in fields)
    return dict(status=status, exchangeM=[f["value"] for f in fields])


def controls(folder):
    blocked = {}
    for seed, body, _ in sorted(CONTROLS, key=lambda row: str(row[0])):
        path = folder / f"{seed}-{body}.json"
        data = json.loads(path.read_text())
        assert (data["seed"], data["body"]) == (seed, body)
        for site, lon in zip(data["charts"], (0, 90), strict=True):
            sample = site["sample"]
            assert sample["anchor"] == dict(latitudeDeg=0, longitudeDeg=lon, heightM=0)
            result = observation(sample, body)
            assert result["status"] in ("unsupported", "unknown")
            t = sample["targets"][0]
            assert t["bodies.landscape-spacing"]["grid"]["seaLevelM"] is None
            blocked[f"{path.stem} {lon}°"] = result
    return blocked


def sites(point_folder, chart_folder):
    for seed, body, locations in coasts():
        charts = json.loads((chart_folder / f"{seed}.json").read_text())
        points = json.loads((point_folder / f"{seed}.json").read_text())
        # The extra 5158 seam point was captured alongside the shifted grids.
        points.extend(c for c in charts if c["radius"] == PITCH)
        direct = [s for s in points if s["radius"] == PITCH]
        shifted = [s for s in charts if s["radius"] == 240]
        for (name, (lat, lon)), point, chart in zip(locations.items(), direct, shifted, strict=True):
            assert point["anchor"] == dict(latitudeDeg=round(lat, 12), longitudeDeg=round(lon, 12), heightM=0)
            assert chart["reality"] == point["reality"]
            observed = observation(point, body)
            assert observed["status"] == observation(chart, body)["status"] == "available"
            field = chart["targets"][0]["bodies.landscape-spacing"]
            assert field["status"] == "available" and field["value"] == PITCH and field["unit"] == "m"
            grid = field["grid"]
            assert grid["side"] == 31 and grid["order"] == "east then north from southwest"
            centre = point["targets"][0]["bodies.landscape-spacing"]["grid"]
            assert grid["seaLevelM"] == centre["seaLevelM"] and grid["seaLevelM"] is not None
            assert grid["referenceRadiusM"] == centre["referenceRadiusM"]
            east = position(point["anchor"], SHIFT, 0, grid["referenceRadiusM"])
            assert np.allclose(east, [chart["anchor"][k+"Deg"] for k in ("latitude", "longitude")],
                               atol=1e-10, rtol=0)
            z = np.array(grid["groundM"]).reshape(31, 31) - grid["seaLevelM"]
            yield f"{seed}/{body} {name}", z, point["anchor"], observed["exchangeM"]


def reversals(truth, model):
    return (abs(truth) >= .001) & (abs(model) >= .001) & (truth*model < 0)


def metrics(ref, est):
    """Evaluate net thickness changes where elevation is identical in both runs."""
    truth, model = ref.net[ANCHOR], est.net[ANCHOR]
    assert np.array_equal(ref.initial[ANCHOR], est.initial[ANCHOR])
    return dict(netRmsErrorMm=1000*rmse(model, truth),
                reversed=int(reversals(truth, model).sum()),
                nearZero=int(np.count_nonzero((abs(truth) >= .001) & (abs(model) < .001))),
                wetDisagreements=int(np.count_nonzero((ref.initial > 0) != (est.initial > 0))),
                massResidualKg=est.residual_kg)


def run(points, charts, holdout):
    weights = json.loads(holdout.read_text())["local"]["weights"]
    frozen = [np.array(w) for w in weights[-2:]]
    assert list(map(len, frozen)) == [8, 5]
    peak = np.full((3, 3), -1.)
    peak[1, 1] = 10.
    capped = exchange(peak)
    np.testing.assert_array_equal(capped.final, [[0, .125, 0], [.125, 0, .125], [0, .125, 0]])
    rows = {}
    for key, z, anchor, direct in sites(points, charts):
        ref = exchange(z)
        shifted = [x[DIRECT] for x in (ref.incoming, ref.outgoing, ref.final)]
        error = float(1000*np.max(np.abs(np.subtract(direct, shifted))))
        assert error < .01
        for field, turned in zip(ref, exchange(np.rot90(z)), strict=True):
            np.testing.assert_allclose(np.rot90(field), turned, atol=1e-12, rtol=0)
        assert not exchange(z, depth=0).final.any()
        assert not exchange(z, mobility=0).outgoing.any()
        assert not exchange(np.ones_like(z)).incoming.any()
        thin = exchange(z, depth=.125)
        assert np.all(thin.outgoing <= ref.outgoing)
        wet = z <= 0
        row = dict(anchor=anchor, directInOutDepthM=direct, maxShiftErrorMm=error,
                   retained=int(ref.net[ANCHOR].size),
                   active=int(np.count_nonzero(abs(ref.net[ANCHOR]) >= .001)),
                   stationaryRmsErrorMm=1000*rmse(0, ref.net[ANCHOR]),
                   wetCells=int(wet.sum()), initialKg=float(ref.initial.sum()*AREA*DENSITY),
                   massResidualKg=ref.residual_kg, movedM3=float(ref.outgoing.sum()*AREA),
                   submergedM3=float(ref.incoming[wet].sum()*AREA),
                   thinMovedM3=float(thin.outgoing.sum()*AREA), thinMassResidualKg=thin.residual_kg)
        models = {}
        parent = z[None, ::2, ::2]
        for label, full in (("natural", natural(parent)[0]), ("fit13", wide(parent, frozen)[0])):
            assert np.array_equal(full[::2, ::2], z[::2, ::2])
            values = metrics(ref, exchange(full))
            values["hiddenHeightRmsErrorM"] = rmse(full[HIDDEN], z[HIDDEN])
            models[label] = values
        row["models"] = models
        rows[key] = row
    return rows


def summarize(rows):
    # Each chart contributes the same number of hidden and retained points.
    def pooled(errors):
        return float(np.sqrt(np.mean(np.square(errors))))

    charts = list(rows.values())
    summary = dict(retained=sum(c["retained"] for c in charts), active=sum(c["active"] for c in charts),
                   stationaryRmsErrorMm=pooled([c["stationaryRmsErrorMm"] for c in charts]),
                   maxShiftErrorMm=max(c["maxShiftErrorMm"] for c in charts))
    residuals = [c[f] for c in charts for f in ("massResidualKg", "thinMassResidualKg")]
    for label in ("natural", "fit13"):
        models = [c["models"][label] for c in charts]
        residuals.extend(m["massResidualKg"] for m in models)
        summary[label] = {k: sum(m[k] for m in models) for k in ("reversed", "nearZero", "wetDisagreements")}
        for field in ("hiddenHeightRmsErrorM", "netRmsErrorMm"):
            summary[label][field] = pooled([m[field] for m in models])
    summary["maxMassResidualKg"] = max(residuals)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true", help="Collect points, charts and controls in new directories")
    parser.add_argument("points", type=Path, help="Direct sample arrays in 5158.json and 17305.json")
    parser.add_argument("charts", type=Path, help="Shifted 240 m surveys in matching files")
    parser.add_argument("controls", type=Path, help="Five SEED-BODY.json captures with equatorial charts")
    parser.add_argument("holdout", type=Path, help="Frozen local weights from holdout.py")
    parser.add_argument("output", type=Path, help="New JSON report")
    args = parser.parse_args()
    if args.capture:
        capture(args.points, args.charts, args.controls)
    rows = run(args.points, args.charts, args.holdout)
    result = dict(summary=summarize(rows), excluded=controls(args.controls), charts=rows)
    with args.output.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
