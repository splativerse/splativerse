"""Fit interpolation on disjoint charts. Evaluate physical transport separately at 64 m."""
import argparse
import json
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.interpolate import CubicSpline

from evaluate import cubic, rmse
from scales import CONTROLS, survey
from stencil import extend, fit, reconstruct
from transport import Layer, transfer, UNSEEN

HIDDEN = np.ones((31, 31), bool)
HIDDEN[::2, ::2] = False
INTERIOR = np.zeros_like(HIDDEN)
INTERIOR[4:-4, 4:-4] = HIDDEN[4:-4, 4:-4]


def orbits(p, centre):
    """Average offsets related by reflection or square rotation about each prediction."""
    window = sliding_window_view(extend(extend(p)), (6 if centre else 5, 6), axis=(1, 2))
    # Collapse equal and opposite displacements, nearest row/column first.
    x = .5*(window[..., 2::-1] + window[..., 3:])
    y = .5*(x[..., 2::-1, :] + x[..., (3 if centre else 2):, :])
    if centre:
        y = .5*(y + y.swapaxes(-1, -2))
        i, j = np.triu_indices(3)
        y = y[..., i, j]
    else:
        y = y.reshape(*y.shape[:-2], 9)
    # Subtraction preserves planes, including the linearly extended boundary.
    return y[..., 0], y[..., 1:] - y[..., :1]


def wide_fit(z):
    p = z[:, ::2, ::2]
    weights = []
    for centre in (False, True):
        data = [(p, z)] if centre else [(p, z), (p.transpose(0,2,1), z.transpose(0,2,1))]
        xs, ys = [], []
        for parent, full in data:
            base, x = orbits(parent, centre)
            xs.append(x.reshape(-1, x.shape[-1]))
            ys.append((full[:, int(centre)::2, 1::2] - base).ravel())
        weights.append(np.linalg.lstsq(np.vstack(xs), np.concatenate(ys), rcond=None)[0])
    return weights


def wide(p, w):
    z = np.empty((len(p), 2*p.shape[1]-1, 2*p.shape[2]-1))
    z[:, ::2, ::2] = p
    for parent, target, centre in [(p, z, False), (p.transpose(0,2,1), z.transpose(0,2,1), False),
                                   (p, z, True)]:
        base, x = orbits(parent, centre)
        target[:, int(centre)::2, 1::2] = base + x @ w[int(centre)]
    return z


def natural(p):
    z = p
    for axis in (1, 2):
        x = np.arange(p.shape[axis])
        z = CubicSpline(x, z, axis=axis, bc_type="natural")(np.arange(2*len(x)-1)*.5)
    z[:, ::2, ::2] = p
    return z


def estimates(train, p):
    short, long = fit(train), wide_fit(train)
    plane = (5 + np.arange(16)[:, None]*2 - np.arange(16)[None, :]*6)[None]
    assert np.array_equal(wide(plane, long), (5 + np.arange(31)[:, None] - np.arange(31)[None, :]*3)[None])
    methods = dict(cubic=cubic(p), natural=natural(p), fit5=reconstruct(p, short), fit13=wide(p, long))
    for z in methods.values():
        assert np.array_equal(z[:, ::2, ::2], p)
    for reflect in (True, False):
        for k in range(4):
            def turn(v):
                return np.rot90(v[..., ::-1] if reflect else v, k, axes=(1, 2))
            assert np.max(abs(wide(turn(p), long)-turn(methods["fit13"]))) < 1e-9
    return methods, [w.tolist() for w in short+long]


def boundary(truth, weights):
    """Split a single chart at column 14. Both halves know the shared column.
    Score the three fine columns on each side that need neighbouring parents.
    Each method sees exactly the same known samples for a given overlap.
    """
    parent = truth[:, ::2, ::2]
    seam = 7
    rows = []
    for overlap in (0, 1, 2):
        left = parent[:, :, :seam+1+overlap]
        right = parent[:, :, seam-overlap:]
        for method, predict in (("natural", natural), ("fit13", lambda p: wide(p, weights))):
            a = predict(left)[:, :, 2*seam-3:2*seam+1]
            b = predict(right)[:, :, 2*overlap:2*overlap+4]
            # Keep the seam itself out of the error score. Report differences
            # between the two predictions there separately.
            error = np.concatenate((a[:, :, :-1]-truth[:, :, 2*seam-3:2*seam],
                                    b[:, :, 1:]-truth[:, :, 2*seam+1:2*seam+4]), axis=2)
            mask = HIDDEN[:, 1:4]
            error = np.concatenate((error[:, :, :3][:, mask], error[:, :, 3:][:, mask]), axis=1)
            if method == "fit13" and overlap == 2:
                full = predict(parent)
                assert np.allclose(a, full[:, :, 2*seam-3:2*seam+1], atol=1e-9, rtol=0)
                assert np.allclose(b, full[:, :, 2*seam:2*seam+4], atol=1e-9, rtol=0)
            rows.append(dict(method=method, overlap=overlap,
                             rimRmseM=np.sqrt(np.mean(error**2, axis=1)).tolist(),
                             seamMaxM=np.max(abs(a[:, :, -1]-b[:, :, 0]), axis=1).tolist()))
    return rows


def worlds():
    heights, metadata, result = {}, {}, {}
    for seed, body, material in sorted(CONTROLS, key=lambda row: str(row[0])):
        grids = survey(seed, body, material)
        key = f"{seed}/{body}"
        heights[key] = np.concatenate([grid[-1] for grid in grids])
        metadata[key] = dict(spacingM=grids[0][1], interface=material)
    assert len(heights) == 5
    for key, truth in heights.items():
        train = np.concatenate([z for other,z in heights.items() if other!=key])
        assert len(train) == 8
        fields, weights = estimates(train, truth[:, ::2, ::2])
        result[key] = dict(**metadata[key], weights=weights, boundary=boundary(truth, weights[-2:]))
        for label, mask in (("hiddenRmseM", HIDDEN), ("interiorRmseM", INTERIOR),
                            ("rimRmseM", HIDDEN & ~INTERIOR)):
            result[key][label] = {
                name:[rmse(y[mask], z[mask]) for y,z in zip(truth, field, strict=True)]
                for name,field in fields.items()}
    return result


def local(folder):
    with np.load(folder/"training.npz") as f:
        z = f["height"]
    dry = np.flatnonzero(z.min(axis=(1,2))>0)
    train, test = dry[dry<64], dry[dry>=64]
    assert (len(train),len(test)) == (63,15)
    truth = z[test]
    methods, weights = estimates(z[train], truth[:, ::2, ::2])
    results = {}
    for name, layer in dict(original=UNSEEN, shallow=Layer(.25, .08, .08, .02),
                            deep=Layer(10, .30, .03, .003)).items():
        delta = transfer(truth, layer)
        metrics = {}
        for model, base in methods.items():
            d = transfer(base, layer)
            metrics[model] = dict(transferRmseM=rmse(d, delta), finalRmseM=rmse(base+d, truth+delta),
                chartFinalRmseM=[rmse(a,b) for a,b in zip(base+d, truth+delta, strict=True)])
        results[name] = dict(layer=layer._asdict(), metrics=metrics)
    return dict(train=train.tolist(), test=test.tolist(), weights=weights, scenarios=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Regional pilot folder with training.npz")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = dict(worlds=worlds(), local=local(args.folder))
    with args.output.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
