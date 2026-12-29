"""Test whether sparse terrain can prove the centre spill depth on another world."""
import argparse
from heapq import heappop, heappush
import json
import math
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, label

from edges import SAMPLE, observe, read_grid
from holdout import natural, wide, wide_fit
from scales import CONTROLS

SIDE = 31
CENTRE = SIDE**2 // 2
BUDGET = 64
# Choose by interface alone before reading any spill depths. No training seed repeats.
NEW = [(217, 'p2', 'mineral'), (222, 'p3.m4', 'ice'), (218, 'p1', None)]
# Keep a separate pair for the rim check developed after the route trial.
RIM_CHECK = [(226, 'p12.m3', 'ice'), (228, 'p7', 'mineral')]
SITES = [(a, b) for a in (-60, -30, 30, 60) for b in (-135, -45, 45, 135)]
DELTAS = [i*SIDE+j for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


def escape(heights):
    """Minimum possible highest elevation on an eight-neighbour path to any edge."""
    heap = [(heights[CENTRE], 0, CENTRE)]
    previous = {CENTRE: None}
    while heap:
        level, steps, i = heappop(heap)
        y, x = divmod(i, SIDE)
        if min(x, y) == 0 or max(x, y) == SIDE-1:
            path = []
            while i is not None:
                path.append(i)
                i = previous[i]
            return level, path[::-1]
        # Entry cost depends only on the destination. The first predecessor
        # popped has the lowest level of any path that could reach this cell.
        for delta in DELTAS:
            j = i + delta
            if j not in previous and heights[j] < np.inf:
                previous[j] = i
                heappush(heap, (max(level, heights[j]), steps+1, j))
    return np.inf, []


def bounds(observed):
    """Unknown cells can be arbitrarily low or impassable."""
    known = np.isfinite(observed)
    return tuple(escape(np.where(known, observed, fill))[0] for fill in (-np.inf, np.inf))


def rim(candidate, high):
    """Find the first ring blocking every escape below the current upper bound."""
    square = candidate.reshape(SIDE, SIDE)
    neighbours = np.ones((3, 3), dtype=bool)
    regions, _ = label(square < high, structure=neighbours)
    basin = regions == regions.flat[CENTRE]
    return np.flatnonzero(binary_dilation(basin, structure=neighbours) & ~basin)


def probe(estimate, observed, read, *, check_rim, budget=BUDGET):
    """Use predictions to choose a path. Only observations can prove the result."""
    observed = observed.copy()
    paid = []
    while True:
        low, high = bounds(observed)
        if low == high or len(paid) == budget:
            return low, high, paid
        known = np.isfinite(observed)
        # A better way out must stay strictly below the measured route's crest.
        candidate = np.where(known, observed, estimate)
        candidate[known & (observed >= high)] = np.inf
        crest, path = escape(candidate)
        if check_rim and crest >= high:
            # A second measured route cannot prove that a lower route is
            # absent. Check the enclosing barrier in order of weakest point.
            cells = rim(candidate, high)
            path = cells[np.argsort(candidate[cells], kind='stable')].tolist()
        missing = [i for i in path if not known[i]][:budget-len(paid)]
        assert missing
        observed[missing] = read(missing)
        paid.extend(missing)


def reaches_edge(allowed):
    """Independent connectivity check at one proposed spill elevation."""
    regions, _ = label(allowed.reshape(SIDE, SIDE), structure=np.ones((3, 3), bool))
    centre = regions.flat[CENTRE]
    return centre != 0 and (centre in regions[[0, -1], :] or centre in regions[:, [0, -1]])


def compare(z, truth, weights):
    parent = z[None, ::2, ::2]
    grid = z.ravel()
    start = float(grid[CENTRE])
    assert escape(grid)[0] - start == truth
    observed = np.full(z.shape, np.nan)
    observed[::2, ::2] = parent[0]
    observed = observed.ravel()
    observed[CENTRE] = start
    assert np.isfinite(observed).sum() == 257
    results = {}
    for name, heights in [('cubic', natural(parent)), ('trained', wide(parent, weights))]:
        estimate = heights.ravel()
        estimate[CENTRE] = start
        guess = escape(estimate)[0] - start
        for check_rim in (False, True):
            low, high, paid = probe(estimate, observed, grid.__getitem__, check_rim=check_rim)
            assert low - start <= truth <= high - start
            assert len(set(paid)) == len(paid) <= BUDGET
            # Validate each proof independently using only the recorded probes.
            if low == high:
                replay = observed.copy()
                replay[paid] = grid[paid]
                assert reaches_edge(replay <= high)
                assert not reaches_edge((replay < low) | np.isnan(replay))
            key = name + ('Rim' if check_rim else '')
            results[key] = dict(estimateM=float(guess), lowerM=float(low-start),
                                upperM=float(high-start) if np.isfinite(high) else None, probes=paid)
    return results


def survey(sampler, world):
    seed, body, material = world
    site = observe(sampler, seed, body, 0, 0, 960)['targets'][0]
    radius = math.ceil(15 * site['bodies.site-elevation']['resolutionM'])
    for lat, lon in SITES:
        chart = observe(sampler, seed, body, lat, lon, radius)
        _, z = read_grid(chart, radius, material)
        spill = chart['targets'][0]['bodies.spill-depth']
        assert spill['status'] == 'available' and spill['unit'] == 'm'
        yield z, spill['value'], radius/15


def run(sampler):
    train, test = CONTROLS[2:], CONTROLS[:2] + NEW + RIM_CHECK
    assert len({seed for seed, _, _ in train+test}) == len(train+test)
    heights = [z for world in train for z, _, _ in survey(sampler, world)]
    weights = wide_fit(np.stack(heights))
    report = dict(training=train, weights=[w.tolist() for w in weights], worlds={})
    for world in test:
        seed, body, material = world
        rows = []
        for (lat, lon), (z, depth, pitch) in zip(SITES, survey(sampler, world), strict=True):
            rows.append(dict(lat=lat, lon=lon, depthM=depth, **compare(z, depth, weights)))
        summary = {}
        for name in ('cubic', 'trained', 'cubicRim', 'trainedRim'):
            exact = [r[name] for r in rows if r[name]['lowerM'] == r[name]['upperM']]
            summary[name] = dict(
                meanAbsoluteErrorM=float(np.mean([abs(r[name]['estimateM']-r['depthM']) for r in rows])),
                missed=sum(r[name]['estimateM'] == 0 < r['depthM'] for r in rows),
                invented=sum(r['depthM'] == 0 < r[name]['estimateM'] for r in rows),
                proven=len(exact), positiveProven=sum(r['lowerM'] > 0 for r in exact),
                probes=sum(len(r[name]['probes']) for r in rows))
        report['worlds'][f'{seed}/{body}'] = dict(material=material, pitchM=pitch,
            group='rim' if world in RIM_CHECK else 'new' if world in NEW else 'prior',
            positive=sum(r['depthM'] > 0 for r in rows), summary=summary, charts=rows)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--sample', type=Path, default=SAMPLE)
    args = parser.parse_args()
    result = run(args.sample)
    with args.output.open('x') as out:
        json.dump(result, out, allow_nan=False, indent=2)
        out.write('\n')
