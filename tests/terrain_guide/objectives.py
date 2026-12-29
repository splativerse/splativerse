"""Test losses for missing heights, slopes and local exchange on the same 13 weights."""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

import train_sites

from edges import controls, SAMPLE
from evaluate import rmse
from exchange import ANCHOR, AREA, PITCH, exchange, metrics, sites
from holdout import HIDDEN, natural, wide, wide_fit
from scales import CONTROLS
from transport import transfer, UNSEEN


def predict(parent, coefficients):
    return wide(parent, (coefficients[:8], coefficients[8:]))


def terms(z):
    # Fit in grid units. On broad relief each world has a different
    # spacing, so convert to physical units only for held-out scoring.
    middle = z[:, 2:-2:2, 2:-2:2]
    east, west = z[:, 2:-2:2, 3:-1:2], z[:, 2:-2:2, 1:-2:2]
    north, south = z[:, 3:-1:2, 2:-2:2], z[:, 1:-2:2, 2:-2:2]
    return (z[:, HIDDEN], np.stack((east-west, north-south)), east+west+north+south-4*middle)


def fit(train):
    parent = train[:, ::2, ::2]
    base = predict(parent, np.zeros(13))
    # The operator is affine in its coefficients. Measure response to
    # each basis vector once. Give each loss its own baseline scale.
    changes = [terms(predict(parent, axis)-base) for axis in np.eye(13)]
    matrices, targets, result = [], [], {}
    for label, delta, features in zip(('height', 'slope', 'curvature'), terms(train-base),
                                      zip(*changes, strict=True), strict=True):
        scale = np.linalg.norm(delta)
        assert scale > 0
        matrices.append(np.stack(features, axis=-1).reshape(-1, 13)/scale)
        targets.append(delta.ravel()/scale)
        coef, _, rank, _ = np.linalg.lstsq(np.vstack(matrices), np.concatenate(targets), rcond=None)
        assert rank == 13
        result[label] = coef
    assert np.allclose(result['height'], np.concatenate(wide_fit(train)), atol=1e-9, rtol=0)
    return result


def compare(truth, weights, pitch):
    parent = truth[:, ::2, ::2]
    models = {'natural': natural(parent), **{k: predict(parent, w) for k, w in weights.items()}}
    for label, full in models.items():
        assert np.array_equal(full[:, ::2, ::2], parent)
        error, grade, curvature = terms(full-truth)
        yield label, full, dict(heightM=rmse(error, 0), grade=rmse(grade, 0)/(2*pitch),
                                curvaturePerM=rmse(curvature, 0)/pitch**2)


def capture(probe, folder, destination):
    with np.load(folder/'training.npz') as data:
        coords = data['coords']
    deadline = time.monotonic()+150
    offsets = np.arange(-15, 16)*PITCH/train_sites.SPACING

    def chart(centre):
        points = [train_sites.position(centre, x, y) for y in offsets for x in offsets]
        return train_sites.sample(probe, points, deadline).reshape(31, 31)

    with ThreadPoolExecutor(max_workers=4) as pool:
        heights = np.stack(list(pool.map(chart, coords)))
    with destination.open('xb') as out:
        np.savez(out, height=heights, coords=coords)


def net(z):
    return np.stack([exchange(grid).net[ANCHOR] for grid in z])


def neighbours(z):
    return np.stack((z[:, 2:-2:2, 1:-2:2], z[:, 2:-2:2, 3:-1:2],
                     z[:, 1:-2:2, 2:-2:2], z[:, 3:-1:2, 2:-2:2]), axis=-1)


def direct(train, weights):
    # Only the eight edge weights affect flux at the retained heights.
    parent = train[:, ::2, ::2]
    base = predict(parent, np.zeros(13))
    changes = [predict(parent, axis)-base for axis in np.eye(13)[:8]]
    features = [terms(delta) for delta in changes]
    matrices, targets = [], []
    for k, delta in enumerate(terms(train-base)[:2]):
        scale = np.linalg.norm(delta)
        matrices.append(np.stack([f[k] for f in features], axis=-1).reshape(-1, 8)/scale)
        targets.append(delta.ravel()/scale)
    x, t = np.vstack(matrices), np.concatenate(targets)
    midpoint = np.maximum(0, train[:, 2:-2:2, 2:-2:2])[..., None]
    adjacent = neighbours(base)
    dx = np.stack([neighbours(d) for d in changes], axis=-1)

    def flow(w):
        # Jacobian of exchange() at the retained cells. Each edge can
        # export at most one quarter of a half-metre stock.
        heights = adjacent+dx@w
        slope = 8/AREA
        flux = (np.maximum(heights, 0)-midpoint)*slope
        active = (heights > 0) & (abs(flux) < .125)
        derivative = np.einsum('...i,...ij->...j', active, dx)*slope
        return np.clip(flux, -.125, .125).sum(axis=-1), derivative

    def signed(q):
        # Preserve sign while compressing large transfers above 1 mm.
        return np.arcsinh(q/.001)

    truth = net(train)
    baseline = flow(np.zeros(8))[0]
    amount = np.linalg.norm(baseline-truth)
    direction = np.linalg.norm(signed(baseline)-signed(truth))

    def residual(w):
        q, _ = flow(w)
        return np.r_[x@w-t, (q-truth).ravel()/amount,
                     (signed(q)-signed(truth)).ravel()/direction]

    def jacobian(w):
        q, d = flow(w)
        return np.vstack([x, d.reshape(-1, 8)/amount,
                          (d/np.hypot(q, .001)[..., None]).reshape(-1, 8)/direction])

    result = least_squares(residual, weights[:8], jac=jacobian, max_nfev=50)
    assert result.success, result.message
    solution = np.r_[result.x, weights[8:]]
    for coefficients in (solution, weights):
        reference = net(predict(parent, coefficients))
        assert np.max(abs(flow(coefficients[:8])[0]-reference)) < 1e-10
    return solution


def measure(contacts, weights):
    coast = np.stack(list(contacts.values()))
    active = int(np.count_nonzero(abs(net(coast)) >= .001))
    coastal_results = {}
    for label, full, scores in compare(coast, weights, PITCH):
        rows = {name: metrics(exchange(grid), exchange(pred))
                for (name, grid), pred in zip(contacts.items(), full, strict=True)}
        totals = {key: sum(row[key] for row in rows.values())
                  for key in ('reversed', 'nearZero', 'wetDisagreements')}
        rms = rmse(np.array([r['netRmsErrorMm'] for r in rows.values()]), 0)
        correct = active - totals['nearZero'] - totals['reversed']
        coastal_results[label] = dict(**scores, **totals, netRmsErrorMm=rms,
                                      active=active, correct=correct, charts=rows)
    return coastal_results


def study(folder, points, charts, sampler, resampled):
    with np.load(folder/'training.npz') as data:
        z = data['height']
    dry = np.flatnonzero(z.min(axis=(1, 2)) > 0)
    train, test = z[dry[dry < 64]], z[dry[dry >= 64]]
    assert (len(train), len(test)) == (63, 15)
    weights = fit(train)
    reference = transfer(test, UNSEEN)
    dry_results = {}
    for label, full, scores in compare(test, weights, 64):
        delta = transfer(full, UNSEEN)
        dry_results[label] = dict(**scores, transferM=rmse(delta, reference),
                                  finalM=rmse(full+delta, test+reference))

    # Evaluate on new coastal charts at a different scale using actual
    # wet masks and finite export caps. Never refit using the test exchange.
    contacts = {key: grid for key, grid, *_ in sites(points, charts)}
    assert len(contacts) == 9
    coastal_results = measure(contacts, weights)
    with np.load(resampled) as survey, np.load(folder/'training.npz') as source:
        same_scale = survey['height']
        assert np.array_equal(survey['coords'], source['coords'])
        assert same_scale.shape == (80, 31, 31) and np.isfinite(same_scale).all()
        assert np.allclose(same_scale[:, 15, 15], z[:, 15, 15], atol=1e-6, rtol=0)
    matched = fit(same_scale[:64])
    matched['direct'] = direct(same_scale[:64], matched['height'])
    held = {str(i): grid for i, grid in enumerate(same_scale[64:], 64)}
    local = dict(coefficients={k: v.tolist() for k, v in matched.items()},
                 holdout=measure(held, matched), coast=measure(contacts, matched))

    # Hold out each world from a separate fit on broad relief. There is
    # no local sediment evidence here, so evaluate only shape.
    maps = {f'{seed}/{body}': controls(sampler, None, seed, body, material)
            for seed, body, material in CONTROLS}
    broad = {}
    for key, (radius, _, grids) in maps.items():
        other = np.concatenate([data[2] for k, data in maps.items() if k != key])
        broad[key] = {name: scores for name, _, scores in compare(grids, fit(other), radius/15)}
    return dict(coefficients={k: v.tolist() for k, v in weights.items()},
                dry=dry_results, coast=coastal_results, broad=broad, matched=local)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('folder', 'points', 'charts', 'output'):
        cli.add_argument(arg, type=Path)
    cli.add_argument('--sample', type=Path, default=SAMPLE)
    cli.add_argument('--sites', type=Path, required=True, help='16 m sample archive')
    cli.add_argument('--capture', type=Path, metavar='WIND_FETCH', help='Build a new sample archive')
    args = cli.parse_args()
    if args.capture:
        capture(args.capture, args.folder, args.sites)
    report = study(args.folder, args.points, args.charts, args.sample, args.sites)
    with args.output.open('x') as out:
        json.dump(report, out, allow_nan=False, indent=2)
        out.write('\n')
    for method, metrics_ in report['matched']['coast'].items():
        print(method, 'mm RMS', round(metrics_['netRmsErrorMm'], 3), 'opposite', metrics_['reversed'],
              'below threshold', metrics_['nearZero'])
