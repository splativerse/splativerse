"""Measure changes to openings and cast shadows in matched shader trials.

Run with BASELINE CANDIDATE after two completed deck journeys. Dark overhead
pixels stand in for openings on these two bright decks. Use the baseline's
darkest decile after 2 px smoothing, keeping its cutoff fixed in the trial.
Compare the entire under-deck image against its own clear control with the
same gamma approximation as runtime/deck.py. Inspect the films as well.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from deck_contrast import CAMERA, registration, rms, same_except_taper


def read(folder, world, *, diagnose_shadow=False):
    poses = registration(folder, world, diagnose_shadow=diagnose_shadow)
    with (folder / "checks.jsonl").open() as log:
        shadow, = (r for r in map(json.loads, log)
                   if "measured" in r and r["camera"]["body"] == world)
    clear = shadow["camera"]
    for key in CAMERA:
        a, b = poses["below"][key], clear[key]
        if a != b and (key not in ("position", "forward", "up")
                       or not np.allclose(a, b, atol=1e-6, rtol=0)):
            raise ValueError(f"{world} clear pose differs at {key}")

    def rgb(view):
        with Image.open(folder / f"{world}-{view}.png") as image:
            if image.size != (800, 600):
                raise ValueError(f"{world}-{view} expected 800 by 600")
            return np.asarray(image.convert("RGB"), float)[24:-24, 24:-24]

    above = rgb("above") @ [0.2126, 0.7152, 0.0722]
    below, control = rgb("below"), rgb("clear")
    if control.min() <= 5 or control.max() >= 223:
        raise ValueError(f"{world} clear image too dark or bright")
    for key, image in (("shadow", below), ("clear", control)):
        y, x = (size // 2 for size in image.shape[:2])
        centre = image[y-4:y+4, x-4:x+4].mean(axis=(0, 1))
        if not np.array_equal(centre, shadow[key]):
            raise ValueError(f"{world} {key} capture differs from logged centre")
    transmission = ((below / control)**2.2).mean(axis=2)
    return poses, control, gaussian_filter(above, 2), transmission


def compare(world, baseline, candidate, *, diagnose_shadow=False, taper=False):
    a, clear, x, t = read(baseline, world)
    b, other, y, u = read(candidate, world, diagnose_shadow=diagnose_shadow)
    matched = same_except_taper(a, b) if taper else a == b
    if not matched or not np.array_equal(clear, other):
        raise ValueError(f"{world} requires identical holds, source maps and clear image")
    cutoff = np.quantile(x, .10)
    old, new = x <= cutoff, y <= cutoff
    if old.all():
        raise ValueError(f"{world} no overhead contrast in baseline")
    values = dict(cutoff=cutoff, areaRatio=new.sum()/old.sum(),
                  openingIoU=(old & new).sum()/(old | new).sum(),
                  transmissionShift=(u-t).mean(), transmissionRmse=rms(u-t),
                  transmissionP95Error=np.quantile(np.abs(u-t), .95))
    return dict(world=world, **{k: round(float(v), 6) for k, v in values.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--diagnose-shadow", action="store_true",
                        help="Inspect a candidate stopped at the final p1 shadow failure")
    parser.add_argument('--taper', action='store_true', help='Only allow a new local taper')
    args = parser.parse_args()
    try:
        rows = [compare(world, args.baseline, args.candidate,
                        diagnose_shadow=args.diagnose_shadow, taper=args.taper) for world in ("p5", "p1")]
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))
    for row in rows:
        print(json.dumps(row))
    if args.diagnose_shadow:
        raise SystemExit("Diagnostic only. The candidate failed the p1 shadow check.")
