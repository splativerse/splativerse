"""Replay complete and selective plans against Ray's real batched terrain probe."""

import argparse
import json
from pathlib import Path
import time

import numpy as np

from probes import BUDGET, HIDDEN, PITCH, UNIFORM, choose, predict
from train_sites import SPACING, position, sample


def survey(executable, centres, method, weights, ranker, deadline):
    """Time one survey, including position generation and sampler JSON round trips."""
    retained = np.flatnonzero(~HIDDEN).tolist()
    sizes = []
    position_ms = sample_ms = selection_ms = 0.

    def measure(plans):
        nonlocal position_ms, sample_ms
        start = time.perf_counter()
        points = [position(centre, (j%31-15)*PITCH/SPACING, (j//31-15)*PITCH/SPACING)
                  for centre, indices in zip(centres, plans, strict=True) for j in indices]
        position_ms += (time.perf_counter()-start)*1000
        chunks = []
        for offset in range(0, len(points), 1024):
            batch = points[offset:offset+1024]
            sizes.append(len(batch))
            start = time.perf_counter()
            chunks.append(sample(executable, batch, deadline))
            sample_ms += (time.perf_counter()-start)*1000
        return np.concatenate(chunks).reshape(len(centres), -1)

    start = time.perf_counter()
    if method in ("uniform", "full"):
        plans = [retained + UNIFORM if method == "uniform" else list(range(961))] * len(centres)
        heights = measure(plans)
    else:
        # Finish every parent request before choosing a single extra height.
        parent = measure([retained] * len(centres))
        select = time.perf_counter()
        full = predict(parent.reshape(-1, 16, 16), weights)
        extra = [choose(z, method, ranker) for z in full]
        selection_ms = (time.perf_counter()-select)*1000
        heights = np.column_stack((parent, measure(extra)))
        plans = [retained + indices for indices in extra]
    elapsed = (time.perf_counter()-start)*1000
    timing = dict(charts=len(centres), batches=len(sizes), batchSizes=sizes, sites=sum(sizes),
                  groupMs=elapsed, positionMs=position_ms, selectionMs=selection_ms,
                  samplerWithJsonMs=sample_ms)
    return plans, heights, timing


def replay(executable, data, study, batch=False):
    weights = np.array(study["coefficients"])
    ranker = study["logistic"]
    deadline = time.monotonic() + 180
    methods = ["uniform", "cancellation", "logistic", "full"]
    records = {key: [] for key in methods}
    count = 16 if batch else 1
    for first in range(64, 80, count):
        centres = data["coords"][first:first+count]
        reference = data["height"][first:first+count]
        for method in methods:
            plans, heights, timing = survey(executable, centres, method, weights, ranker, deadline)
            for i, (indices, values, truth) in enumerate(zip(plans, heights, reference, strict=True), first):
                if method != "full":
                    assert len(set(indices)) == 256 + BUDGET
                    assert indices[256:] == study["holdout"][method]["charts"][str(i)]["probeIndices"]
                np.testing.assert_allclose(values, truth.ravel()[indices], atol=1e-9, rtol=0)
            if batch:
                expected = [1024]*15 + [16] if method == "full" else [1024]*5
                assert timing["batchSizes"] == expected
            records[method].append(timing)
        # Rotate execution order between individual chart surveys.
        methods = methods[1:] + methods[:1]
    if batch:
        return {method: rows[0] for method, rows in records.items()}
    result = {}
    for method, rows in records.items():
        times = [row["groupMs"] for row in rows]
        result[method] = dict(batches=rows[0]["batches"], sites=rows[0]["sites"],
                              medianMs=float(np.median(times)), perChartMs=times)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('sampler', type=Path, help='Ray wind_fetch')
    cli.add_argument('archive', type=Path, help='16 m archive from objectives.py')
    cli.add_argument('plans', type=Path, help='Report from probes.py')
    cli.add_argument('output', type=Path)
    cli.add_argument('--batch', action='store_true', help='Time all 16 charts together in 1024-site chunks')
    args = cli.parse_args()
    with np.load(args.archive) as data:
        result = replay(args.sampler.resolve(), data, json.loads(args.plans.read_text()), args.batch)
    with args.output.open('x') as out:
        json.dump(result, out, allow_nan=False, indent=2)
        out.write('\n')
    for key, value in result.items():
        print(key, value['batches'], value['sites'], round(value['groupMs' if args.batch else 'medianMs'], 2), 'ms')
