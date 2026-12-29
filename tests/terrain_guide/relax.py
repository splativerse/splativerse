"""Train a short conservative solver on a synthetic dry slope experiment."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.optimize import minimize

from transport import PITCH

# Fixed scenarios. Gravity comes from the two slope surveys. Stock, friction
# and additional resisting acceleration are arbitrary experimental controls.
TRAIN = ((.5, .05, 0.), (1., .15, .01), (3., .08, .03), (6., .25, .04))
TEST = ((2., .12, .02), (.25, .18, .005), (4., .04, .04))
PAIRS = ((np.s_[..., :-1, :], np.s_[..., 1:, :]),
         (np.s_[..., :, :-1], np.s_[..., :, 1:]))
REFERENCE = [(.01, 1.)]*96
EVEN = [(.12, 1.)]*8


def propose(h, friction, resistance_g, rate):
    """Requested export per donor and signed transfers before stock limits."""
    request = np.zeros_like(h)
    fluxes = []
    for a, b in PAIRS:
        slope = (h[a]-h[b])/PITCH
        # Downslope load minus both resisting terms, divided by gravity.
        excess = (np.abs(slope)-friction)/np.sqrt(1+slope*slope) - resistance_g
        flux = np.copysign(rate*PITCH*np.maximum(0., excess), slope)
        request[a] += np.maximum(0., flux)
        request[b] += np.maximum(0., -flux)
        fluxes.append((a, b, flux))
    return request, fluxes


def apply_flux(stock, share, request, fluxes):
    """Apply the feasible part of each transfer to both cells in place."""
    factor = np.minimum(1., np.divide(share*stock, request,
                                     out=np.ones_like(stock), where=request > 0))
    for a, b, flux in fluxes:
        moved = flux*np.where(flux > 0, factor[a], factor[b])
        stock[a] -= moved
        stock[b] += moved


def relax(z, depth, friction, resistance_g, schedule):
    """Exchange stock across each edge once per pass, with closed boundaries."""
    stock = np.full_like(z, depth)
    bed = z - depth
    for rate, share in schedule:
        apply_flux(stock, share, *propose(bed + stock, friction, resistance_g, rate))
    return stock - depth


def schedule(params):
    # Preserve total numerical mobility. Learn how fast to spend stock at
    # the start and later in the relaxation, shared across all materials.
    rate, first, rest = params
    return [(rate, first)]*4 + [(.24-rate, rest)]*4


def cases(z, settings, gravity):
    for depth, friction, extra in settings:
        yield z, depth, friction, extra/gravity


def train(z, gravity):
    # Disjoint whole charts. Rotate the four forcing conditions through
    # the training set. Charge the same weight for each fractional error.
    samples = []
    for i, condition in enumerate(TRAIN):
        args, = cases(z[i::4], [condition], gravity)
        samples.append((args, relax(*args, REFERENCE)))

    def loss(params):
        return sum(np.mean(((relax(*args, schedule(params))-ref)/args[1])**2)
                   for args, ref in samples)/len(samples)

    result = minimize(loss, [.12, .75, .9], method="L-BFGS-B",
                      bounds=[(.01, .23), (.05, 1.), (.05, 1.)],
                      options=dict(ftol=1e-12, gtol=1e-8))
    if not result.success:
        raise RuntimeError(result.message)
    return result.x


def score(z, settings, g, params):
    rows = []
    for args in cases(z, settings, g):
        ref = relax(*args, REFERENCE)
        row = {}
        for name, plan in (("reference", REFERENCE), ("halfStep", [(.005, 1.)]*192),
                           ("even", EVEN), ("fit", schedule(params))):
            assert np.isclose(sum(k for k, _ in plan), .96)
            d = relax(*args, plan)
            assert np.isfinite(d).all() and d.min() >= -args[1]-1e-10
            assert np.max(abs(d.sum(axis=(-2,-1)))) < 1e-9
            active = abs(ref) >= .001
            row[name] = dict(rmsMm=float(np.sqrt(np.mean((d-ref)**2))*1000),
                             perChartMm=(np.sqrt(np.mean((d-ref)**2, axis=(1, 2)))*1000).tolist(),
                             maxMm=float(np.max(abs(d-ref))*1000),
                             active=int(active.sum()),
                             missed=int((active & (abs(d)<.001)).sum()),
                             reversed=int((active & (ref*d < 0) & (abs(d)>=.001)).sum()),
                             invented=int((~active & (abs(d)>=.001)).sum()))
        rows.append(row)
    return rows


def run(source, loads):
    with np.load(source/'training.npz') as data:
        z = data['height']
        assert z.shape == (80, 31, 31) and np.isfinite(z).all()
        assert len(np.unique(data['coords'], axis=0)) == 80
    dry = np.flatnonzero(z.min((1, 2)) > 0)
    training, held = z[dry[dry < 64]], z[dry[dry >= 64]]
    assert len(training) == 63 and len(held) == 15
    report = json.loads(loads.read_text())
    assert report["charts"] == dry[dry >= 64].tolist()
    hosts = report["gravityMps2"]
    assert all(np.isfinite(g) and g > 0 for g in hosts.values())
    planet, moon = hosts["5158/p3"], hosts["1/p5.m1"]
    params = train(training, planet)
    # In friction alone gravity must cancel. A flat surface stays still.
    fixed = next(cases(held, TRAIN, planet))
    assert np.array_equal(relax(*fixed, EVEN), relax(*next(cases(held, TRAIN, moon)), EVEN))
    assert not relax(np.zeros_like(held), *fixed[1:], schedule(params)).any()
    # A two-cell slope can exchange material only downhill. A donor
    # cannot spend more than the stock it held at the start of the step.
    pair = np.array([[64., 0.]])
    np.testing.assert_allclose(relax(pair, .1, 0., 0., EVEN[:1]), [[-.1, .1]])
    assert not relax(pair, 1., 1., 0., EVEN).any()
    np.testing.assert_allclose(relax(held.transpose(0,2,1), *fixed[1:], schedule(params)),
                               relax(*fixed, schedule(params)).transpose(0,2,1), atol=1e-10)
    scores = {host: score(held, TEST, g, params) for host, g in hosts.items()}
    timings = {}
    args = next(cases(held[:1], TEST, planet))
    for name, plan in (("reference", REFERENCE), ("even", EVEN), ("fit", schedule(params))):
        times = []
        for _ in range(18):
            start = perf_counter()
            relax(*args, plan)
            times.append((perf_counter()-start)*1000)
        timings[name] = float(np.median(times[1:]))
    return dict(gravityMps2=hosts, parameters=params.tolist(), settings=TEST,
                training=TRAIN, charts=report["charts"], scores=scores, medianMs=timings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guide", type=Path)
    parser.add_argument("loads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = run(args.guide, args.loads)
    with args.output.open("x") as out:
        json.dump(report, out, allow_nan=False, indent=2)
        out.write("\n")
    print(report['parameters'], report['medianMs'])
