"""Learn missing heights with square symmetry and leave transfer to the physical solver."""
import argparse
import json
from pathlib import Path

import numpy as np

from evaluate import cubic, latency, rmse
from transport import UNSEEN, transfer


def extend(z):
    # Extrapolate one parent beyond the boundary so a constant slope stays constant.
    x = np.concatenate((2*z[..., :1]-z[..., 1:2], z, 2*z[..., -1:]-z[..., -2:-1]), axis=-1)
    return np.concatenate((2*x[:, :1]-x[:, 1:2], x, 2*x[:, -1:]-x[:, -2:-1]), axis=1)


def pairs(x):
    return (x[..., 1:-2]+x[..., 2:-1])*.5, (x[..., :-3]+x[..., 3:])*.5


def edge(x):
    # Pool equal offsets about the middle of an edge. Subtract the nearest
    # mean so every correction vanishes for a plane, including at the rim.
    near, far = pairs(x)
    base = near[:, 1:-1]
    return base, (far[:, 1:-1]-base, .5*(near[:, :-2]+near[:, 2:])-base,
                  .5*(far[:, :-2]+far[:, 2:])-base)


def centre(x):
    near, far = pairs(x)
    inner, a = pairs(near.swapaxes(1, 2))
    b, outer = pairs(far.swapaxes(1, 2))
    terms = (.5*(a+b)-inner, outer-inner)
    return inner.swapaxes(1, 2), tuple(t.swapaxes(1, 2) for t in terms)


def groups(parent):
    x = extend(parent)
    yield edge(x), np.s_[:, ::2, 1::2]
    base, terms = edge(x.swapaxes(1, 2))
    yield (base.swapaxes(1, 2), tuple(t.swapaxes(1, 2) for t in terms)), np.s_[:, 1::2, ::2]
    yield centre(x), np.s_[:, 1::2, 1::2]


def fit(height):
    inputs = list(groups(height[:, ::2, ::2]))
    weights = []
    for rows in (inputs[:2], inputs[2:]):
        x = np.vstack([np.stack(terms, -1).reshape(-1, len(terms)) for (_, terms), _ in rows])
        y = np.concatenate([(height[key]-base).ravel() for (base, _), key in rows])
        weights.append(np.linalg.lstsq(x, y, rcond=None)[0])
    return weights


def reconstruct(parent, weights):
    z = np.empty((len(parent), 2*parent.shape[1]-1, 2*parent.shape[2]-1))
    z[:, ::2, ::2] = parent
    for ((base, terms), key), w in zip(groups(parent), (weights[0], weights[0], weights[1]), strict=True):
        z[key] = base + sum(a*b for a, b in zip(terms, w, strict=True))
    return z


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with np.load(args.pilot / "training.npz") as data:
        train, truth = data["height"][:64], data["height"][64:]
    assert train.shape == (64, 31, 31) and truth.shape == (16, 31, 31)
    weights = fit(train)
    y, x = np.indices((31, 31))
    plane = (50 + 3*x - 7*y)[None]
    assert np.array_equal(reconstruct(plane[:, ::2, ::2], weights), plane)
    parent = truth[:, ::2, ::2]
    expected = transfer(truth, UNSEEN)
    report = dict(weights=[w.tolist() for w in weights])
    for name, build in (("cubic", cubic), ("stencil", lambda p: reconstruct(p, weights))):
        z = build(parent)
        assert np.array_equal(z[:, ::2, ::2], parent)
        delta = transfer(z, UNSEEN)
        changes = []
        for flip in (False, True):
            for turns in range(4):
                p = np.rot90(parent[..., ::-1] if flip else parent, turns, axes=(-2, -1))
                aligned = np.rot90(transfer(build(p), UNSEEN), -turns, axes=(-2, -1))
                changes.append((aligned[..., ::-1] if flip else aligned)-delta)
        maximum = float(np.max(np.abs(changes)))
        assert maximum < 1e-9
        report[name] = dict(initialM=rmse(z, truth), transferM=rmse(delta, expected),
                            finalM=rmse(z+delta, truth+expected), maxChangeM=maximum,
                            medianMs=latency(lambda: transfer(build(parent[:1]), UNSEEN)),
                            chartFinalM=[rmse(a, b) for a, b in zip(z+delta, truth+expected)])
    with args.output.open("x") as dest:
        json.dump(report, dest, indent=2)
        dest.write("\n")


if __name__ == "__main__":
    main()
