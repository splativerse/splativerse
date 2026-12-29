"""Does turning the chart change the predicted net transfer at the same cell?"""

import argparse
import json
from pathlib import Path

import numpy as np

from evaluate import cubic, rmse
from transport import PITCH, UNSEEN, predict, transfer


METHODS = ("reference", "cubic", "network", "joint")
THRESHOLD_M = 0.1


def aligned(height, model, turns, reflect):
    # Reindex before subsampling. Odd side lengths preserve the parent lattice.
    grid = np.rot90(height[..., ::-1] if reflect else height, turns, axes=(-2, -1))
    parent = grid[:, ::2, ::2]
    learned, delta = predict(model, parent, UNSEEN)
    assert np.array_equal(learned[:, ::2, ::2], parent)
    values = np.stack([transfer(grid, UNSEEN), transfer(cubic(parent), UNSEEN),
                       transfer(learned, UNSEEN), delta])
    restored = np.rot90(values, -turns, axes=(-2, -1))
    return restored[..., ::-1] if reflect else restored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("transport", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with np.load(args.pilot / "training.npz") as data:
        height, coords = data["height"][64:], data["coords"][64:]
    with np.load(args.transport / "predictor.npz") as data:
        model = [data[f"arr_{i}"] for i in range(6)]
    assert height.shape == (16, 31, 31) and np.isfinite(height).all()

    # Identity first, then the other seven symmetries of the square.
    values = np.stack([aligned(height, model, k, flip)
                       for flip in (False, True) for k in range(4)])
    baseline = values[0]
    change = values[1:] - baseline
    assert np.isfinite(values).all()
    assert np.max(abs(change[:, :2])) < 1e-9  # full and cubic solver controls
    rms = np.sqrt(np.mean(change**2, axis=0))
    low, high = values.min(axis=0), values.max(axis=0)
    reversal = (low < -THRESHOLD_M) & (high > THRESHOLD_M)
    charts = np.arange(64, 64 + len(height))
    report = dict(charts=charts.tolist(), cells=height.size, pitchM=PITCH,
                  layer=UNSEEN._asdict(), orientations=len(values),
                  reversalThresholdM=THRESHOLD_M, methods={})
    for i, method in enumerate(METHODS):
        report["methods"][method] = dict(
            rmsChangeM=rmse(rms[i], 0),
            maxAbsChangeM=float(np.max(abs(change[:, i]))),
            reversalCells=int(reversal[i].sum()),
            baselineRmseM=rmse(baseline[i], baseline[0]),
            ensembleRmseM=rmse(values[:, i].mean(axis=0), baseline[0]))

    args.output.mkdir(parents=True)
    np.savez_compressed(args.output / "grids.npz", chart=charts, coords=coords,
                        methods=METHODS, heightM=height, baselineM=baseline,
                        minimumM=low, maximumM=high, rmsChangeM=rms, reversal=reversal)
    with (args.output / "report.json").open("x") as dest:
        json.dump(report, dest, indent=2, allow_nan=False)
        dest.write("\n")
    print(height.size, "held-out cells. Results in", args.output)


if __name__ == "__main__":
    main()
