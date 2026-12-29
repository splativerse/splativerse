"""Check the long shadow in a recorded shadow_range.py --leg valley flight."""

import argparse
import json
import math
from pathlib import Path
import time

import numpy as np

from train_sites import RADIUS, SPACING, TERRAIN, position, sample


def profile(probe, point, primary):
    """Sample the terrain along the azimuth of the primary in the local tangent frame."""
    if point['referenceRadiusM'] != RADIUS or point['terrain'] != TERRAIN:
        raise ValueError('Unexpected terrain or reference sphere')
    origin = point['latitudeDeg'], point['longitudeDeg']
    azimuth = math.radians(primary['azimuthDeg'])
    distances = np.r_[np.arange(1, 256, 2), np.arange(256, 40001, 10), 40000]
    sites = [position(origin, d * math.sin(azimuth) / SPACING, d * math.cos(azimuth) / SPACING)
             for d in distances]
    deadline = time.monotonic() + 90
    heights = np.concatenate([sample(probe, sites[i:i+1024], deadline)
                              for i in range(0, len(sites), 1024)]) + point['seaLevelM']
    arc = distances / RADIUS
    x = (RADIUS + heights) * np.sin(arc)
    y = (RADIUS + heights) * np.cos(arc) - (RADIUS + point['groundM'])
    angles = np.degrees(np.arctan2(y, x))
    peak = int(angles.argmax())
    blocked = np.flatnonzero(angles > primary['elevationDeg'])
    return dict(firstBlockedM=int(distances[blocked[0]]) if len(blocked) else None,
                horizonDeg=float(angles[peak]), horizonDistanceM=int(distances[peak]),
                crestM=float(heights[peak]), reliefM=float(np.ptp(heights[:peak+1])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--probe', type=Path, required=True, help='Ray wind_fetch executable')
    args = parser.parse_args()
    reports = {}
    with (args.folder / 'valley.jsonl').open() as stream:
        for event in map(json.loads, stream):
            site = event.get('entry', {}).get('details', {}).get('site')
            if site:
                data = site['sample']
                point = data['shoreline']['points'][0]
                primary = data['targets'][0]['bodies.slope-incidence']['primary']
                reports[data['seconds']] = profile(args.probe, point, primary)
    print(json.dumps(reports))
    low, high = reports[20000], reports[24000]
    assert low['firstBlockedM'] and abs(low['firstBlockedM'] - 13466) < 50
    assert abs(low['horizonDistanceM'] - 18666) < 50 and abs(low['horizonDeg'] - 5.822) < .05
    assert abs(low['reliefM'] - 2480) < 5
    assert high['firstBlockedM'] is None and abs(high['horizonDeg'] - 5.708) < .05


if __name__ == '__main__':
    main()
