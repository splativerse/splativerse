"""Offline check of diffusion residuals against native drainage and split charts."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np
from scipy.ndimage import binary_dilation, minimum_filter

from denoiser import condition, generate


def limit(z, delta):
    """Reserve headroom between the steepest native descent and its nearest rival."""
    pad = np.pad(z, 1, constant_values=np.inf)
    drops = [(z - pad[1+y:1+y+len(z), 1+x:1+x+z.shape[1]]) / np.hypot(x, y)
             for y in (-1, 0, 1) for x in (-1, 0, 1) if x or y]
    drops.append(np.zeros_like(z))
    first = np.partition(drops, -2, axis=0)[-2:]
    # Each of two competing drops can change by up to twice the local cap.
    # Leave flats untouched. Filled depressions still need a full flood check.
    gap = np.where(first[1] > 0, first[1] - first[0], 0.)
    cap = minimum_filter(.24 * gap, size=3)
    return np.clip(delta, -cap, cap)


def receivers(route, grids):
    data = '\n'.join(' '.join(map(str, grid.ravel())) for grid in grids)
    out = subprocess.check_output([route], input=data, text=True)
    return np.fromstring(out, sep=' ', dtype=int).reshape(len(grids), 961)


def measure(model, z, route, seed):
    base, scale, _ = condition(z[None])
    field = np.random.default_rng(seed).normal(size=z.shape)
    start = perf_counter()
    proposed = generate(model, z, seed, field=field)
    inference = (perf_counter() - start) * 1000
    assert np.array_equal(proposed, generate(model, base[0], seed))
    keep = binary_dilation(z <= 0, structure=np.ones((3, 3)))
    keep[::2, ::2] = True
    # Two independent requests sharing one parent column and noise coordinates.
    split = 14
    left = generate(model, z[:, :split+1], seed, field[:, :split+1], scale.item())
    right = generate(model, z[:, split:], seed, field[:, split:], scale.item())
    seam = np.max(abs(left[:, -1] - right[:, 0]))
    # Lock the seam and first differences on a fixed partition. Also test
    # the residual rule on an unsplit chart without relying on those locks.
    start = perf_counter()
    change = np.where(keep, 0., np.maximum(.001, proposed) - z)
    limited = z + limit(z, change)
    guard = (perf_counter() - start) * 1000
    split_grid = z.copy()
    parts = []
    for sl, draw in ((slice(None, split+1), left), (slice(split, None), right)):
        patch = z[:, sl]
        delta = np.where(keep[:, sl], 0., np.maximum(.001, draw) - patch)
        part = patch + limit(patch, delta)
        part[:, :2] = patch[:, :2]
        part[:, -2:] = patch[:, -2:]
        split_grid[:, sl] = part
        parts.append(part)
    assert np.array_equal(parts[0][:, -1], parts[1][:, 0])
    assert np.array_equal(split_grid[:, split-1:split+2], z[:, split-1:split+2])
    # Keep the coarse interpolation and draw energy identical before shoreline locks.
    residual = (proposed - base[0])[~keep]
    noise = field * (np.linalg.norm(residual) / np.linalg.norm(field[~keep]))
    plain = np.where(keep, 0., np.maximum(.001, base[0] + noise) - z)
    baseline = np.where(keep, 0., np.maximum(.001, base[0]) - z)
    variants = dict(native=z, linear=z+baseline, noise=z+plain, limitedNoise=z+limit(z, plain),
                    raw=z+change, capped=z+np.clip(change, -.25, .25),
                    limited=limited, split=split_grid)
    labels = list(variants)
    paths = receivers(route, list(variants.values()))
    result = dict(seed=seed, seamM=float(seam), inferenceMs=inference, limitMs=guard,
                  splitVsWholeM=float(np.max(abs(split_grid - limited))))
    for i, key in enumerate(labels):
        candidate = variants[key]
        assert np.array_equal(candidate[keep], z[keep]) and np.array_equal(z <= 0, candidate <= 0)
        result[key] = dict(changedLinks=int(np.count_nonzero(paths[i] != paths[0])),
                           rmsM=float(np.sqrt(np.mean((candidate[~keep] - z[~keep])**2))))
    return result, variants


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', type=Path, help='Saved output of run.py')
    parser.add_argument('out', type=Path, help='New directory')
    parser.add_argument('--bodies', type=Path, default=Path(__file__).resolve().parents[3] / 'bodies')
    args = parser.parse_args()
    args.out.mkdir()
    route = (args.out / 'route').resolve()
    subprocess.run(['c++', '-O2', '-std=c++17', '-I', args.bodies,
                    Path(__file__).with_name('route.cpp'), '-o', route], check=True)
    with np.load(args.study / 'learned.npz') as weights:
        model = [weights[f'arr_{i}'] for i in range(6)], weights['factor'].item()
    report = {}
    for site in ('5158', '17305', 'seam'):
        with np.load(args.study / (site + '.npz')) as data:
            z = data['Original']
            report[site] = []
            for seed in (0, 7):
                row, grids = measure(model, z, route, seed)
                if seed == 0:
                    assert np.array_equal(grids['raw'], data['Learned'])
                report[site].append(row)
                np.savez(args.out / f'{site}-{seed}.npz', **grids)
    (args.out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
