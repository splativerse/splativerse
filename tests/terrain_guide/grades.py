"""Transfer the same edge predictor from local relief to coarse dry maps."""
import argparse
import json
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from edges import SAMPLE, controls, observe, read_grid
from holdout import HIDDEN, natural, wide, wide_fit
from objectives import terms
from probes import BUDGET, EDGES, UNIFORM
from scales import CONTROLS

EDGE = np.unique(EDGES)
assert len(EDGE) == 420 and HIDDEN.ravel()[EDGE].all()


def second_difference(arr):
    return arr[..., 0] + arr[..., 2] - 2*arr[..., 1]


def features(parent, full):
    # Predict midpoint error using parent curvature in the two chart axes
    # and disagreement with other interpolants. Scale out local slope units.
    spline = natural(parent)
    arrays = [np.zeros_like(full) for _ in range(5)]
    for rotate in [False, True]:
        def axis(x):
            return x.swapaxes(1, 2) if rotate else x
        z = axis(parent)
        x = sliding_window_view(z, (3, 4), axis=(1, 2))
        a, b, c, d = np.moveaxis(x[..., 1, :], -1, 0)
        where = np.s_[:, 2:-2:2, 3:-2:2]
        values = [abs(axis(full)[where] - (b+c)/2),
                  abs(axis(full)[where] - axis(spline)[where]),
                  abs(b-c), np.hypot(a+c-2*b, b+d-2*c),
                  np.hypot(second_difference(x[..., 1]), second_difference(x[..., 2]))]
        for grid, v in zip(arrays, values, strict=True):
            axis(grid)[where] = v
    # The first and last midpoints on each retained row lack a fourth
    # parent. Extend the nearest valid roughness before comparing scores.
    for grid in arrays:
        grid[:, :, [1, -2]] = grid[:, :, [3, -4]]
        grid[:, [1, -2], :] = grid[:, [3, -4], :]
    return np.stack([v.reshape(len(parent), -1)[:, EDGE] for v in arrays], axis=-1)


def fit(z, weights=None):
    if weights is None:
        weights = wide_fit(z)
    parent = z[:, ::2, ::2]
    full = wide(parent, weights)
    x = features(parent, full)
    err = abs(full-z).reshape(len(z), -1)[:, EDGE]
    scale = np.maximum(np.sqrt(np.mean(x[..., 2]**2, axis=1)), 1e-12)
    design = (x/scale[:, None, None]).reshape(-1, 5)
    target = (err/scale[:, None]).ravel()
    slopes, _, rank, _ = np.linalg.lstsq(design, target, rcond=None)
    assert rank == 5
    return weights, slopes


def evaluate(z, pitch, model):
    weights, slopes = model
    parent = z[None, ::2, ::2].copy()
    full = wide(parent, weights)
    x = features(parent, full)[0]

    def priority(scores):
        return EDGE[np.argsort(-scores, kind="stable")[:BUDGET]]

    plans = {"base": [], "even": UNIFORM, "difference": priority(x[:,0]),
             "roughness": priority(x[:,3]), "model": priority(x@slopes)}
    truth = terms(z[None])[1]/(2*pitch)
    out = {}
    for key, plan in plans.items():
        assert len(set(plan)) == (0 if key == "base" else BUDGET)
        assert set(plan).issubset(EDGE)
        patched = full.copy()
        patched.flat[plan] = z.flat[plan]
        grade = terms(patched)[1]/(2*pitch)
        dot = np.sum(truth*grade,axis=0)
        out[key] = dict(rmsGrade=float(np.sqrt(np.mean(np.sum((grade-truth)**2,axis=0)))),
                        opposed=int(np.count_nonzero(dot<0)))
    return out


def summary(rows):
    return {k: dict(rmsGrade=float(np.sqrt(np.mean([r[k]["rmsGrade"]**2 for r in rows]))),
                    opposed=sum(r[k]["opposed"] for r in rows)) for k in rows[0]}


def run(source, folder, sampler):
    with np.load(source) as raw:
        z = raw["height"]
        assert z.shape == (80, 31, 31) and np.isfinite(z).all()
        assert len(np.unique(raw["coords"], axis=0)) == 80
        model = fit(z[:64])
        local = [evaluate(q, 16, model) for q in z[64:]]
    equator = {(seed, body): controls(sampler, folder, seed, body, mat)
               for seed, body, mat in CONTROLS}
    report = dict(local=summary(local), coefficients=model[1].tolist())
    for seed, body, material in CONTROLS:
        world = (seed, body)
        radius, sphere, _ = equator[world]
        # Keep the interpolator fixed. Only retrain the five error weights,
        # excluding this entire world. No off-equator sample enters training.
        train = np.concatenate([z for key, (_, _, z) in equator.items() if key != world])
        specialist = fit(train, model[0])
        details = []
        for lat in (-60, -30, 30, 60):
            for lon in (-135, -45, 45, 135):
                sample = observe(sampler, seed, body, lat, lon, radius)
                r, z = read_grid(sample, radius, material)
                assert sphere == r
                local = evaluate(z, radius/15, model)
                broad = evaluate(z, radius/15, specialist)
                assert all(local[k] == broad[k] for k in local if k != 'model')
                details.append(dict(latitude=lat, longitude=lon, **local, broad=broad['model']))
        scores = summary([{k: v for k, v in d.items() if k not in ('latitude', 'longitude')}
                          for d in details])
        report[f'{seed}/{body}'] = dict(pitchM=radius/15, material=material,
                                        coefficients=specialist[1].tolist(), scores=scores, charts=details)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='16 m archive from objectives.py')
    parser.add_argument('controls', type=Path, help='Two equatorial controls per body from exchange.py')
    parser.add_argument('output', type=Path)
    parser.add_argument('--sample', type=Path, default=SAMPLE)
    args = parser.parse_args()
    report = run(args.archive, args.controls, args.sample)
    with args.output.open('x') as out:
        json.dump(report, out, allow_nan=False, indent=2)
        out.write('\n')
