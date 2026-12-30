"""Compare seven registered camera holds from a completed carrier journey."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from deck_columns import frames_from_movie
from deck_contrast import held_cameras, ROWS


def sample(folder):
    indices = {}
    cameras = held_cameras(folder, 'p1', indices)
    frames = frames_from_movie(folder, 'p1', indices.values())
    return cameras, {view: frames[index] for view, index in indices.items()}


def compare(folder):
    with (folder/'checks.jsonl').open() as stream:
        checks = list(map(json.loads, stream))
    if ([c['origin'] for c in checks if 'origin' in c] != ['follows', 'stated']
            or checks[-1]['step'] != 'Reproduce ascent, retained ice, optical maps and local depth'
            or not all(c['passed'] for c in checks)):
        raise ValueError('Complete both descents before comparing their pictures')
    a, b = folder/'follows', folder/'stated'
    cameras, derived = sample(a)
    repeated, stated = sample(b)
    if cameras != repeated:
        raise ValueError('The two descents used different cameras')
    for view in (*ROWS, 'clear'):
        label = f'p1-{view}.png'
        with Image.open(a/label) as left, Image.open(b/label) as right:
            delta = np.abs(np.asarray(left.convert('RGB'), float) - np.asarray(right.convert('RGB')))
        if view in ROWS:
            decoded = np.abs(derived[view].astype(float) - stated[view]).mean()
            print(f'{view:10} mean absolute RGB change in 8-bit levels, capture {delta.mean():.4f}, movie {decoded:.4f}')
        else:
            print(f'{view:10} mean absolute RGB change in 8-bit levels, capture {delta.mean():.4f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    compare(parser.parse_args().folder)
