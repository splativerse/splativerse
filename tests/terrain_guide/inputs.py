"""Measure ambiguity when the same heights admit different material responses."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from relax import REFERENCE, relax


def ambiguity(values, axes):
    """Equal weights. Squared loss is minimised by the conditional mean."""
    expected = values.mean(axis=axes, keepdims=True)
    residual = values - expected
    # For the 1 mm activity decision, the most frequent class minimises errors.
    active = (abs(values) >= .001).mean(axis=axes)
    return dict(rmsMm=float(np.sqrt(np.mean(residual**2)) * 1000),
                worstMeanErrorMm=float(np.max(abs(residual)) * 1000),
                activityErrorFraction=float(np.minimum(active, 1-active).mean()))


def cases(source, loads):
    survey = json.loads(loads.read_text())
    gravity = survey['gravityMps2']
    inputs = dict(gravityMps2=[gravity['5158/p3'], gravity['1/p5.m1']],
                  stockM=[.25, 4.], friction=[.04, .18], resistanceMps2=[0., .04])
    with np.load(source/'training.npz') as data:
        height = data['height']
        assert height.shape == (80, 31, 31) and np.isfinite(height).all()
        dry = [i for i in range(64, 80) if height[i].min() > 0]
        assert dry == survey['charts'] and len(dry) == 15
        z = height[dry]
    assert all(np.isfinite(g) and g > 0 for g in inputs['gravityMps2'])
    changes = np.empty((2,)*len(inputs) + z.shape)
    for idx in itertools.product(range(2), repeat=len(inputs)):
        g, stock, friction, resistance = (v[i] for v, i in zip(inputs.values(), idx))
        delta = relax(z, stock, friction, resistance/g, REFERENCE)
        assert np.isfinite(delta).all() and delta.min() >= -stock-1e-10
        assert np.max(abs(delta.sum(axis=(-2,-1)))) < 1e-9
        changes[idx] = delta
    # Without additional resistance, gravity cancels. A learned estimator
    # cannot be credited for predicting a gravity effect in these pairs.
    np.testing.assert_array_equal(changes[0,:,:,0], changes[1,:,:,0])
    return inputs, dry, changes


def run(source, loads):
    inputs, charts, changes = cases(source, loads)
    missing = {key: ambiguity(changes, (i,)) for i, key in enumerate(inputs)}
    # Two targets for identical visible inputs. The best possible RMS is
    # half the RMS separation. Check against the grouped computation.
    for i, result in enumerate(missing.values()):
        spread = np.diff(changes, axis=i)
        np.testing.assert_allclose(result['rmsMm'], np.sqrt(np.mean(spread**2))*500)
    missing['material'] = ambiguity(changes, (1, 2, 3))
    missing['all'] = ambiguity(changes, (0, 1, 2, 3))
    assert missing['all']['rmsMm'] >= max(v['rmsMm'] for v in missing.values())
    return dict(inputs=inputs, charts=charts, withheld=missing)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('loads', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = run(args.source, args.loads)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    for key, result in report['withheld'].items():
        print(f"{key:18} {result['rmsMm']:7.1f} mm   {result['activityErrorFraction']:7.3%}")
