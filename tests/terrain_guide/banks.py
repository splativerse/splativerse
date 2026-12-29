"""Do preserved outlets also preserve local banks and block proposals?"""
import argparse
from pathlib import Path
import subprocess

import numpy as np


def sample(probe, series, indices, keys):
    # Equal-area, overlapping probes at original dry contributors. Exclude
    # wet neighbours even if the centre itself would support a fragment.
    h = series.reshape(len(series), -1)[:, indices[:, None] + [0, -1, 1, -31, 31]]
    if not np.all(np.isfinite(h) & (h > 0)):
        raise ValueError('expected the same dry stencils')
    rises = h[:, :, 1:] - h[:, :, :1]
    inputs = ''.join(f"{key} " + ' '.join(map(str, heights)) + '\n'
                     for draw in h for key, heights in zip(keys, draw))
    lines = subprocess.check_output([probe], input=inputs, text=True).splitlines()
    if len(lines) != len(keys)*len(series):
        raise ValueError('incomplete probe')
    ids = np.array([frozenset(line.split()) for line in lines], dtype=object).reshape(h.shape[:2])
    return dict(banks=rises > 0, hollow=rises.sum(axis=2) > 0, ids=ids, empty=ids == frozenset())


def differences(a, b):
    return {k: ((v != b[k]).any(axis=2) if k == 'banks' else v != b[k]) for k, v in a.items()}


def compare(folder, probe, name, device):
    with np.load(folder / (name+'.npz')) as data:
        z, cells = data['height'], data['cells']
    y, x = np.unravel_index(cells, z.shape)
    if z.shape != (31, 31) or not np.all((x > 0) & (x < 30) & (y > 0) & (y < 30)):
        raise ValueError('expected interior contributors in the crossing charts')
    indices = cells[(z.ravel()[cells[:, None]+[0,-1,1,-31,31]] > 0).all(axis=1)]
    # Recentered east origin has the same contributors one row down, one
    # column left. The same probe ID must see the same random proposals.
    keys = indices - (30 if name == 'east' else 0)
    results = {}
    with np.load(folder / (name+'-views.npz')) as views:
        np.testing.assert_array_equal(views['native'][0], z)
        for key in ('native', 'linear', device, device+'Detail'):
            results[key] = sample(probe, views[key], indices, keys)
    for key, data in results.items():
        delta = differences(data, results['native'])
        counts = [int(m.sum()) for m in delta.values()]
        print(name, key, *delta['ids'].shape, *counts)
    return keys, results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('probe', type=Path)
    parser.add_argument('devices', nargs=2)
    args = parser.parse_args()
    print('origin method draws stencils banks hollow ids empty')
    first, second = args.devices
    if first == second:
        parser.error("supply two distinct device names")
    charts = {}
    for device in args.devices:
        charts[device] = [compare(args.folder, args.probe.resolve(), name, device)
                          for name in ('west', 'east', 'control')]
        (keys, west), (other, east) = charts[device][:2]
        np.testing.assert_array_equal(keys, other)
        for key in west:
            delta = differences(west[key], east[key])
            print('overlap', key, *delta['ids'].shape, *(int(m.sum()) for m in delta.values()))
    for (keys, a), (other, b) in zip(charts[first], charts[second]):
        np.testing.assert_array_equal(keys, other)
        for suffix in ('', 'Detail'):
            delta = differences(a[first+suffix], b[second+suffix])
            if any(v.any() for v in delta.values()):
                raise ValueError(f'Device disagreement at {suffix or "replacement"}')
