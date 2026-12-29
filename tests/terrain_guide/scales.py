"""Check the support of the 64 m pilot against unrelated generated worlds."""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from evaluate import cubic, linear, rmse
from transport import PITCH
from catchments import query


CONTROLS = [(1, "p5.m1", "ice"), (10, "p9", "mineral"), (55, "p2", "mineral"),
            (6, "p4", None), (5158, "p6", None)]


def survey(seed, body, expected):
    local, = query(seed, body, [(0, 0, 960)], life=False)
    target = local["targets"][0]
    for name in ("landscape-spacing", "site-grade", "site-curvature"):
        assert target["bodies." + name]["status"] == "unsupported"
    source = target["bodies.site-elevation"]
    pitch = source["resolutionM"]
    assert source["status"] == "available" and pitch > 960
    radius = math.ceil(15*pitch)
    charts = query(seed, body, [(0, lon, radius) for lon in (0, 90)], life=False)
    grids = []
    for chart, lon in zip(charts, (0, 90), strict=True):
        assert chart["anchor"] == dict(latitudeDeg=0, longitudeDeg=lon, heightM=0)
        target = chart["targets"][0]
        material = target["bodies.interface-material"]
        assert material["value"] == expected
        assert material["status"] == ("available" if expected else "unknown")
        spacing = target["bodies.landscape-spacing"]
        grid = spacing["grid"]
        assert grid["side"] == 31 and grid["seaLevelM"] is None
        assert math.isclose(grid["referenceRadiusM"]*math.pi/360, pitch)
        assert spacing["value"] == radius/15 and spacing["value"] > PITCH
        height = np.array(grid["groundM"]).reshape(1, 31, 31)
        assert np.isfinite(height).all() and np.ptp(height) > 0
        grids.append((lon, spacing["value"], material, height))
    return grids


def measure(seed, body, expected, weights=None):
    records = []
    for lon, pitch, material, height in survey(seed, body, expected):
        # Only interpolation is scale independent. Do not invent a 64 m
        # chart, a sea datum, a loose layer or a material for these worlds.
        parent = height[:, ::2, ::2]
        errors = {name: rmse(method(parent), height) for name, method in
                  (("linear", linear), ("cubic", cubic))}
        if weights is not None:
            from stencil import reconstruct
            estimate = reconstruct(parent, weights)
            assert np.array_equal(estimate[:, ::2, ::2], parent)
            errors["stencil"] = rmse(estimate, height)
        records.append(dict(longitudeDeg=lon, spacingM=pitch,
                            reliefM=float(np.ptp(height)), interpolationRmseM=errors,
                            interface=material["value"], status=material["status"]))
    assert records[0]["reliefM"] != records[1]["reliefM"]
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stencil", type=Path, help="Test frozen interpolation weights from stencil.py")
    args = parser.parse_args()
    weights = json.loads(args.stencil.read_text())["weights"] if args.stencil else None
    result = {f"{seed}/{body}": measure(seed, body, expected, weights)
              for seed, body, expected in CONTROLS}
    with args.output.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    for key, rows in result.items():
        print(key, rows[0]["status"], round(rows[0]["spacingM"], 1),
              "m per step, RMS error in metres", [row["interpolationRmseM"] for row in rows])
