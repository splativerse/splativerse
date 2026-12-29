"""Compare eight edge evaluations with and without a learned time step."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from relax import (EVEN, REFERENCE, TEST, TRAIN, apply_flux, cases, propose,
                   relax, schedule, train)


def heun(z, depth, friction, resistance):
    # Each stage limits its own exports. A convex average keeps all donors
    # nonnegative, with the same integrated mobility as eight Euler passes.
    stock = np.full_like(z, depth)
    bed = z - depth
    for _ in range(4):
        start = stock.copy()
        for _ in range(2):
            apply_flux(stock, 1., *propose(bed + stock, friction, resistance, .24))
        stock = (stock + start) * .5
    return stock - depth


def predict(z, depth, friction, resistance, rule):
    stock = np.full_like(z, depth)
    bed = z - depth
    request, fluxes = propose(bed + stock, friction, resistance, .12)
    ratio = np.percentile(request, 95, axis=(-2, -1)) / depth
    threshold, low, high = rule
    first = np.where(ratio <= threshold, low, high)[..., None, None]
    # Reuse the first sweep, including its signs, for the chosen first step.
    scale = first / .12
    apply_flux(stock, 1., request * scale, [(a, b, f * scale) for a, b, f in fluxes])
    for rate, share in schedule((first, 1., 1.))[1:]:
        apply_flux(stock, share, *propose(bed + stock, friction, resistance, rate))
    return stock - depth


def fit(z, gravity):
    # Use exactly the same charts, forcings and weights as relax.train.
    rates = np.arange(1, 24) / 100
    ratios, losses = [], []
    for i, condition in enumerate(TRAIN):
        args, = cases(z[i::4], [condition], gravity)
        h, depth, friction, resistance = args
        request, _ = propose(h-depth+depth, friction, resistance, .12)
        ratios.extend(np.percentile(request, 95, axis=(-2, -1)) / depth)
        ref = relax(*args, REFERENCE)
        errors = []
        for rate in rates:
            delta = relax(*args, schedule((rate, 1., 1.)))
            errors.append(np.mean(((delta-ref)/depth)**2, axis=(-2, -1)) / len(h))
        losses.extend(np.transpose(errors))
    # A decision stump. Require at least eight training charts on both sides.
    x, costs = np.asarray(ratios), np.asarray(losses)
    options = []
    for threshold in np.unique(x):
        left = x <= threshold
        if min(left.sum(), (~left).sum()) < 8:
            continue
        a, b = costs[left].sum(axis=0), costs[~left].sum(axis=0)
        options.append((a.min()+b.min(), threshold, rates[a.argmin()], rates[b.argmin()]))
    return min(options)[1:], rates[costs.sum(axis=0).argmin()]


def run(source, loads):
    survey = json.loads(loads.read_text())
    hosts = survey['gravityMps2']
    with np.load(source/'training.npz') as data:
        z = data['height']
        assert z.shape == (80, 31, 31) and np.isfinite(z).all()
        assert len(np.unique(data['coords'], axis=0)) == len(z)
    dry = np.flatnonzero(z.min(axis=(1, 2)) > 0)
    training, held = z[dry[dry < 64]], z[dry[dry >= 64]]
    assert dry[dry >= 64].tolist() == survey['charts'] and len(training) == 63
    assert all(np.isfinite(g) and g > 0 for g in hosts.values())
    planet = hosts['5158/p3']
    shared = train(training, planet)
    rule, constant = fit(training, planet)
    methods = dict(equal=lambda *a: relax(*a, EVEN),
                   shared=lambda *a: relax(*a, schedule(shared)),
                   constant=lambda *a: relax(*a, schedule((constant, 1., 1.))),
                   conditioned=lambda *a: predict(*a, rule),
                   heun=heun, halfStep=lambda *a: relax(*a, [(.005, 1.)]*192),
                   reference=lambda *a: relax(*a, REFERENCE))
    results = {}
    for host, gravity in hosts.items():
        rows = []
        for args in cases(held, TEST, gravity):
            ref = relax(*args, REFERENCE)
            request, _ = propose(held-args[1]+args[1], args[2], args[3], .12)
            row = dict(request95=(np.percentile(request, 95, axis=(-2, -1))/args[1]).tolist(),
                       quiet=(request.max(axis=(-2, -1)) == 0).tolist())
            for key, method in methods.items():
                d = method(*args)
                assert np.isfinite(d).all() and d.min() >= -args[1]-1e-10
                assert np.max(abs(d.sum(axis=(-2,-1)))) < 1e-9
                np.testing.assert_allclose(method(np.rot90(held, axes=(-2,-1)), *args[1:]),
                                           np.rot90(d, axes=(-2,-1)), atol=1e-10)
                active = abs(ref) >= .001
                row[key] = dict(worstMm=float(1000*np.max(abs(ref-d))),
                                rmsMm=(1000*np.sqrt(np.mean((ref-d)**2, axis=(-2,-1)))).tolist(),
                                reversed=int((active & (ref*d < 0) & (abs(d)>=.001)).sum()),
                                missed=int((active & (abs(d)<.001)).sum()),
                                extra=int((~active & (abs(d)>=.001)).sum()))
            rows.append(row)
        results[host] = rows
    # A one-rate split must recover the direct schedule including the cap.
    for args in cases(held, TEST, planet):
        np.testing.assert_allclose(predict(*args, (0., constant, constant)),
                                   relax(*args, schedule((constant, 1., 1.))), atol=1e-10)
    times = {}
    args = next(cases(held[:1], TEST, planet))
    for key, method in methods.items():
        samples = []
        for _ in range(21):
            t = perf_counter()
            method(*args)
            samples.append(1000*(perf_counter()-t))
        times[key] = float(np.median(samples[1:]))
    return dict(rule=list(map(float, rule)), constant=float(constant), shared=shared.tolist(), scenarios=TEST, gravityMps2=hosts,
                charts=survey['charts'], scores=results, medianMs=times)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('guide', type=Path)
    parser.add_argument('loads', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = run(args.guide, args.loads)
    with args.output.open('x') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    print('Split, lower and upper rates', report['rule'])
    for key, ms in report['medianMs'].items():
        print(f'{key:13} {ms:6.3f} ms', end='')
        for host, rows in report['scores'].items():
            rms = np.sqrt(np.mean(np.square([r[key]['rmsMm'] for r in rows])))
            count = sum(r[key]['reversed'] for r in rows)
            print(f'  {host} {rms:6.1f} mm {count:3} reversed', end='')
        print()
