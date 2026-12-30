"""Compare displayed streaks, bands and matching detail at deck camera holds."""
import argparse
import csv
from itertools import groupby
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter1d

# Capture order. Half-open row ranges avoid the limb and the small bright disc.
ROWS = dict(approach=(376, 576), across=(60, 260), above=(24, 576),
            inside=(24, 576), below=(24, 576), horizon=(24, 224), underside=(340, 540))
CAMERA = ("body position forward up horizontalFovDeg verticalFovDeg pixels epochSeconds "
          "exposureMode exposureStops spectralMapping").split()


def same_except_taper(a, b):
    """Require an untapered reference. Keep every other field, including both map hashes."""
    old, new = (r['sphere']['sheet'] for r in (a, b))
    if ('taper' in old or 'taper' not in new or not 0 <= new['taper'] <= .75
            or 'fractions' not in old or 'detail' not in old):
        return False
    return dict(a, sphere=dict(a['sphere'], sheet=dict(old, taper=new['taper']))) == b


def held_cameras(folder, world, frames=None):
    sidecar, = folder.glob(f"ice-{world}-*.jsonl")
    with sidecar.open() as log:
        holds = [list(group) for mode, group in groupby(map(json.loads, log), lambda c: c["navigation"])
                 if mode == "flight"]
    if len(holds) != len(ROWS) + 3:
        raise ValueError(f"{sidecar} expected three lead-in holds and seven captures")
    result = {}
    fields = CAMERA if frames is None else [*CAMERA, "bodyCenter", "bodyRadius"]
    for view, hold in zip(ROWS, holds[3:], strict=True):
        camera = {key: hold[0][key] for key in fields}
        if (camera["body"] != world or camera["epochSeconds"] != 0 or camera["pixels"] != [800, 600]
                or camera["exposureMode"] != "fixed"
                or any(c[key] != value for c in hold for key, value in camera.items())):
            raise ValueError(f"{sidecar} unexpected or moving camera at {view}")
        result[view] = camera
        if frames is not None:
            frames[view] = hold[len(hold) // 2]["frameNumber"]
    return result


def registration(folder, world, *, diagnose_shadow=False, frames=None):
    result = held_cameras(folder, world, frames)
    with (folder / "checks.jsonl").open() as log:
        checks = list(map(json.loads, log))
    if diagnose_shadow:
        # Both movies exist when the second body's shadow stops the journey.
        # Only inspect that specific failure, never a truncated capture.
        if not (len(checks) == 10 and all(c["passed"] is True for c in checks[:-1])
                and checks[-1]["passed"] is False
                and checks[-1]["step"] == "Measure the shadow under the band at fixed exposure"
                and checks[-1]["camera"]["body"] == "p1"
                and len(checks[-1]["probes"]) == 8
                and checks[-1]["measured"] is not None
                and abs(checks[-1]["measured"] - checks[-1]["expected"]) >= .06):
            raise ValueError(f"{folder} expected a final p1 transmission discrepancy")
    elif len(checks) != 12 or not all(check["passed"] is True for check in checks):
        raise ValueError(f"{folder} requires a complete passing deck journey")
    inside, = (r["within"] for r in checks if "within" in r and r["within"]["body"] == world)
    result["sphere"], = (s for s in inside["distant"]["spheres"] if s["id"] == world)
    return result


def rms(x):
    return np.sqrt(np.mean(x*x))


def contrast(y, length, offset):
    # Response to a vertical stripe. Transpose for horizontal bands.
    smooth = uniform_filter1d(y, length, axis=0)
    return smooth - (np.roll(smooth, offset, 1) + np.roll(smooth, -offset, 1)) / 2


def measure(path, rows):
    with Image.open(path) as image:
        if image.size != (800, 600):
            raise ValueError(f"{path} expected 800 by 600")
        y = np.asarray(image.convert("RGB"), float) @ [0.2126, 0.7152, 0.0722]
    crop = np.s_[slice(*rows), 24:-24]
    directions = []
    for length, offset in ((17, 4), (41, 12)):
        directions.extend((rms(contrast(y, length, offset)[crop]),
                           rms(contrast(y.T, length, offset).T[crop])))
    detail = (gaussian_filter(y, 1.5) - gaussian_filter(y, 6))[crop]
    return y[crop], detail, (*directions, rms(detail))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--diagnose-shadow", action="store_true",
                        help="Inspect a candidate stopped at the final p1 shadow failure")
    change = parser.add_mutually_exclusive_group()
    change.add_argument("--taper", action="store_true", help="Only allow a new local taper")
    change.add_argument("--profile", action="store_true",
                        help="Compare a uniform fallback with a profiled band at identical camera holds")
    args = parser.parse_args()
    folders = (args.baseline, args.candidate)
    rows = []
    for world in ("p5", "p1"):
        a = registration(args.baseline, world)
        b = registration(args.candidate, world, diagnose_shadow=args.diagnose_shadow)
        if args.profile:
            # Only the radial distribution and support may change. In
            # particular, require identical images for the global and fine maps.
            old, new = (r["sphere"]["sheet"] for r in (a, b))
            if "fractions" in old or len(new.pop("fractions", [])) != 4:
                parser.error(f"{world} expected a uniform and a profiled layer")
            for layer in (old, new):
                for key in ("radiusRatio", "thicknessRatio"):
                    layer.pop(key)
        elif not args.taper:
            # The filtered provider trial changes just this tile.
            old, new = (r["sphere"]["sheet"]["detail"].pop("rgbaSha256") for r in (a, b))
            if old != new:
                print(f"{world} detail tile changed from {old} to {new}", file=sys.stderr)
        if args.taper:
            if not same_except_taper(a, b):
                parser.error(f"{world} expected only an added taper")
        elif a != b:
            parser.error(f"{world} mismatch at {next(name for name in a if a[name] != b[name])}")
        for view, region in ROWS.items():
            pose = world + "-" + view
            (y, d, base), (z, e, test) = (measure(folder / (pose + ".png"), region) for folder in folders)
            gain = np.mean(d*e) / np.mean(d*d) if rms(d) else None
            values = [v for pair in zip(base, test) for v in pair]
            values.extend((gain, rms(z-y), np.mean(z-y)))
            rows.append([pose, *("" if v is None else f"{v:.6f}" for v in values)])
    writer = csv.writer(sys.stdout, lineterminator="\n")
    names = ("vertical4", "horizontal4", "vertical12", "horizontal12", "detail")
    writer.writerow(["pose", *(n+"_"+r for n in names for r in ("base", "test")),
                     "detail_gain", "luma_rmse", "mean_shift"])
    writer.writerows(rows)
    if args.diagnose_shadow:
        raise SystemExit("Diagnostic only. The candidate failed the p1 shadow check.")


if __name__ == "__main__":
    main()
