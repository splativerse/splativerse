"""Compare 64 extra physical heights per chart with a frozen 16 m height fit."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from evaluate import latency, rmse
from exchange import ANCHOR, PITCH, exchange, metrics, sites
from holdout import HIDDEN
from objectives import neighbours, net, predict

BUDGET = 64
METHODS = ('none', 'uniform', 'gross', 'cancellation', 'logistic')
FEATURES = ('asinh(netMm)', 'log1p(abs(netMm))', 'log1p(grossMm)',
            '(grossMm-abs(netMm))/max(grossMm,1)', 'abs(netMm)<1', 'wet')
# Each of the 14 x 14 retained interior decisions uses four hidden heights.
EDGES = neighbours(np.arange(31*31).reshape(1, 31, 31)).reshape(-1, 4)
STENCILS = [set(row) for row in EDGES.tolist()]
SPACED = np.ravel_multi_index(np.ix_([1, 5, 8, 12], [1, 5, 8, 12]), (14, 14))
UNIFORM = sorted(set().union(*(STENCILS[i] for i in SPACED.flat)))


def features(flow):
    q = flow.net[ANCHOR] * 1000
    gross = (flow.incoming + flow.outgoing)[ANCHOR] * 1000
    return np.stack((np.arcsinh(q), np.log1p(abs(q)), np.log1p(gross),
                     (gross-abs(q))/np.maximum(gross, 1), abs(q) < 1,
                     flow.initial[ANCHOR] == 0), axis=-1).reshape(-1, len(FEATURES))


def fit_ranker(train, weights):
    """Keep the height fit frozen. Predict a reversal or a miss among all decisions."""
    full = predict(train[:, ::2, ::2], weights)
    flows = [exchange(z) for z in full]
    actual = net(train)
    proposed = np.stack([f.net[ANCHOR] for f in flows])
    errors = (abs(actual) >= .001) & ((abs(proposed) < .001) | (actual*proposed < 0))
    target = errors.ravel().astype(float)
    x = np.vstack([features(f) for f in flows])
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1
    x = (x-mean)/scale

    def objective(w):
        score = x @ w[1:] + w[0]
        delta = expit(score) - target
        loss = (np.logaddexp(0, score) - target*score).sum() + .5*(w[1:] @ w[1:])
        return loss, np.r_[delta.sum(), x.T @ delta + w[1:]]

    result = minimize(objective, np.zeros(x.shape[1]+1), jac=True, method='L-BFGS-B',
                      options=dict(ftol=1e-13))
    assert result.success, result.message
    return dict(features=FEATURES, mean=mean.tolist(), scale=scale.tolist(),
                intercept=float(result.x[0]), coefficients=result.x[1:].tolist(),
                loss='summed binary cross-entropy + 0.5 * squared L2 norm of standardized slopes',
                target='active reference and (reversal or estimate below 1 mm)',
                trainingCharts=len(train), decisions=target.size, positives=int(target.sum()))


def choose(full, method, ranker):
    """Use only the reconstruction. Return flat indices before revealing any probes."""
    if method == 'none':
        return []
    if method == 'uniform':
        return UNIFORM
    flow = exchange(full)
    if method == 'logistic':
        x = (features(flow)-ranker['mean'])/ranker['scale']
        # Ranking logits gives the same order as ranking probabilities.
        score = x @ ranker['coefficients'] + ranker['intercept']
    else:
        assert method in ('gross', 'cancellation')
        score = (flow.incoming + flow.outgoing)[ANCHOR]
        if method == 'cancellation':
            # Large competing flows can leave a small, uncertain net change.
            score /= np.maximum(abs(flow.net[ANCHOR]), .001)
    order = np.argsort(-score.ravel(), kind='stable').tolist()

    # Take complete stencils in rank order, paying once for shared heights.
    used, prefix = set(), set()
    for i in order:
        added = STENCILS[i] - used
        if added and len(used) + len(added) <= BUDGET:
            used.update(added)
            if len(used) == BUDGET:
                return sorted(used)
            if len(used) % 4 == 0:
                prefix = used.copy()
    # An unfillable tail gets one disjoint pass from the last multiple of
    # four. Each probe touches at most two of 196 stencils, so 64 always fit.
    for i in order:
        if prefix.isdisjoint(STENCILS[i]):
            prefix.update(STENCILS[i])
            if len(prefix) == BUDGET:
                return sorted(prefix)
    raise AssertionError('incomplete probe budget')


def score(truth, reference, full, indices):
    mask = np.zeros_like(HIDDEN)
    mask.flat[indices] = True
    assert mask.sum() == len(indices) and np.all(HIDDEN[mask])
    count = mask.ravel()[EDGES].sum(axis=1)
    complete = count == 4
    assert np.array_equal(np.unique(EDGES[complete]), indices)

    updated = full.copy()
    updated[mask] = truth[mask]
    assert np.array_equal(updated[~HIDDEN], truth[~HIDDEN])
    estimate = exchange(updated)
    actual, proposed = reference.net[ANCHOR].ravel(), estimate.net[ANCHOR].ravel()
    assert np.array_equal(actual[complete], proposed[complete])
    row = metrics(reference, estimate)
    active = int(np.count_nonzero(abs(actual) >= .001))
    false_flow = int(np.count_nonzero((abs(actual) < .001) & (abs(proposed) >= .001)))
    return dict(**row, decisions=actual.size, active=active, falseFlow=false_flow,
                correct=active-row['reversed']-row['nearZero'], probes=len(indices),
                complete=int(complete.sum()), partial=int(np.count_nonzero((count > 0) & ~complete)),
                probeIndices=indices)


def summarize(rows):
    totals = {key: sum(row[key] for row in rows.values())
              for key in ('decisions', 'active', 'correct', 'reversed', 'nearZero', 'falseFlow',
                          'wetDisagreements', 'probes', 'complete', 'partial')}
    rms = rmse(np.array([row['netRmsErrorMm'] for row in rows.values()]), 0)
    return dict(**totals, netRmsErrorMm=rms, charts=rows)


def study(archive, objectives, points, charts):
    matched = json.loads(objectives.read_text())['matched']
    weights = np.array(matched['coefficients']['height'])
    assert weights.shape == (13,) and np.isfinite(weights).all()
    with np.load(archive) as data:
        heights = data['height']
        assert heights.shape == (80, 31, 31) and np.isfinite(heights).all()
        assert len(np.unique(data['coords'], axis=0)) == 80
    ranker = fit_ranker(heights[:64], weights)
    held = {str(i): heights[i] for i in range(64, 80)}
    coast = {name: grid for name, grid, *_ in sites(points, charts)}
    assert len(coast) == 9
    report = dict(pitchM=PITCH, retainedPerChart=256, budgetPerChart=BUDGET,
                  thresholdMm=1, coefficients=weights.tolist(), logistic=ranker)
    forecasts = []
    for label, group in [('holdout', held), ('coast', coast)]:
        rows = {method: {} for method in METHODS}
        for name, truth in group.items():
            full = predict(truth[None, ::2, ::2].copy(), weights)[0]
            forecasts.append(full)
            plans = {method: choose(full, method, ranker) for method in METHODS}
            reference = exchange(truth)
            for method, indices in plans.items():
                assert len(indices) == (0 if method == 'none' else BUDGET)
                rows[method][name] = score(truth, reference, full, indices)
        report[label] = {method: summarize(table) for method, table in rows.items()}
        baseline = report[label]['none']
        original = matched[label]['height']
        for key in ('active', 'correct', 'reversed', 'nearZero', 'wetDisagreements'):
            assert baseline[key] == original[key]
        assert abs(baseline['netRmsErrorMm'] - original['netRmsErrorMm']) < 1e-9

    # Extra wall time for selection only, including the preliminary exchange
    # for each informed method. The fixed plan is reusable across all charts.
    timing = {method: latency(lambda: [choose(z, method, ranker) for z in forecasts])/len(forecasts)
              for method in METHODS}
    return report, timing


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path, help='80 original 16 m charts from objectives.py')
    cli.add_argument('objectives', type=Path, help='Matching objectives.py JSON with frozen coefficients')
    cli.add_argument('points', type=Path, help='Direct coastal samples from exchange.py')
    cli.add_argument('charts', type=Path, help='Shifted coastal samples from exchange.py')
    cli.add_argument('output', type=Path, help='New JSON report with zero-based row-major probe indices')
    cli.add_argument('--timing', type=Path, help='Optional new JSON file for median selection ms per chart')
    args = cli.parse_args()
    report, timing = study(args.archive, args.objectives, args.points, args.charts)
    with args.output.open('x') as out:
        json.dump(report, out, allow_nan=False, indent=2)
        out.write('\n')
    if args.timing:
        with args.timing.open('x') as out:
            json.dump(dict(selectionMsPerChart=timing), out, allow_nan=False, indent=2)
            out.write('\n')
    print('group method correct reversed missed false rms_mm complete selection_ms')
    for label in ('holdout', 'coast'):
        for method, row in report[label].items():
            print(label, method, row['correct'], row['reversed'], row['nearZero'], row['falseFlow'],
                  round(row['netRmsErrorMm'], 3), row['complete'], round(timing[method], 5))
