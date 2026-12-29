"""Replay projected fragment areas on dry bodies, ice and two generated coasts."""
import argparse
import json
import math
import subprocess
from pathlib import Path

from catchments import query
from regolith import PAIRS


# At the equator on the prime meridian. A null material must stay unresolved.
CONTROLS = (
    (10, 'p9', 'airless', 'mineral', 'available'),
    (1, 'p5.m1', 'icy moon', 'ice', 'available'),
    (10, 'p13', 'frozen sea', 'water', 'available'),
    (10, 'p3', 'cold', None, 'unknown'),
    (5158, 'p6', 'hot', None, 'unknown'),
    (685713, 'p2', 'uncertain volatile', None, 'unknown'),
)
AREA = 'bodies.fragment-area'
SHORE = 'bodies.shore-fragment-area'


def groundless():
    # The ordinary terminal declines the anchor before asking for ground.
    for life in (True, False):
        try:
            query(278, 'p7', [(0, 0, 8)], life=life)
        except subprocess.CalledProcessError as error:
            events = map(json.loads, error.stdout.splitlines())
            assert error.returncode == 1 and any('site p7 column' in e.get('refused', '') for e in events)
        else:
            raise AssertionError('Unexpected ground on 278/p7')


def replay(seed, body, points):
    forward = query(seed, body, points)
    backward = query(seed, body, points[::-1], life=False)
    for (lat, lon, radius), a, b in zip(points, forward, reversed(backward), strict=True):
        for sample in (a, b):
            assert sample['radius'] == radius
            assert math.isclose(sample['anchor']['latitudeDeg'], lat, abs_tol=1e-10)
            assert math.isclose(sample['anchor']['longitudeDeg'], lon, abs_tol=1e-10)
        first, second = a['targets'][0], b['targets'][0]
        for key in (AREA, SHORE, 'bodies.substrate-cover', 'bodies.substrate-slope',
                    'bodies.interface-material', 'bodies.interface-phase', 'bodies.site-grade'):
            assert first[key] == second[key], (seed, body, lat, lon, key)
        # A positive projected area does not supply thickness or strength.
        for key in ('loose-depth', 'loose-friction', 'loose-resistance', 'loose-active'):
            assert first['bodies.' + key]['value'] is None
        yield first


def record(seed, body, label, point, target, field, expected):
    lat, lon, radius = point
    obs = target[field]
    assert obs['unit'] == 'm2' and obs['status'] == expected, (seed, body, label, obs)
    values = obs['value']
    if expected == 'available':
        assert len(values) == 3 and all(math.isfinite(a) and a >= 0 for a in values)
        assert 0 < sum(values) <= math.pi * radius**2 and obs['resolutionM'] == 2
        assert obs['validity']
    else:
        assert values is None and obs['none']
    slope = target['bodies.site-grade' if field == SHORE else 'bodies.substrate-slope']
    return dict(seed=seed, body=body, label=label, latitudeDeg=lat, longitudeDeg=lon,
                radiusM=radius, filterM=2, seconds=36000, field=field, areaM2=values,
                status=expected, evidence=obs.get('validity') or obs.get('none'),
                material=target['bodies.interface-material']['value'],
                phase=target['bodies.interface-phase']['value'],
                grade=slope['value'], gradeSupportM=slope.get('resolutionM'))


def controls():
    for seed, body, label, material, status in CONTROLS:
        points = [(0, 0, 8)]
        if material:
            points.extend([(0, 90, 8), (0, 0, 129)])
        for i, (point, target) in enumerate(zip(points, replay(seed, body, points), strict=True)):
            expected = 'unsupported' if point[2] > 128 else status
            row = record(seed, body, label, point, target, AREA, expected)
            assert target['bodies.substrate-material']['value'] == material
            assert target[SHORE]['value'] is None
            cover = target['bodies.substrate-cover']
            assert cover['status'] == expected
            if expected == 'available':
                assert row['phase'] == 'solid' and row['material'] == material
                assert math.isclose(sum(cover['value']), 1)
                for share, area in zip(cover['value'][2:], row['areaM2'], strict=True):
                    assert math.isclose(share * math.pi * point[2]**2, area)
                if i == 0:
                    prime = row['areaM2']
                else:
                    assert row['areaM2'] != prime
                if material == 'water':
                    assert row['grade'] is None
                else:
                    assert row['gradeSupportM'] > 2 * point[2]
            yield row


def coast(seed, body, sites):
    stops = [('hollow', *sites[0], 32, 'available'), ('crest', *sites[1], 32, 'available'),
             ('sea', *sites[2], 32, 'inapplicable'), ('wide', *sites[1], 129, 'unsupported')]
    if seed == 5158:
        # Consecutive dry steps on the 980 m catchment crossing 135° W.
        stops.extend([('west', 2.156873156033, -135.000287987272, 32, 'available'),
                      ('east', 2.157448721751, -134.999712013165, 32, 'available'),
                      ('outlet', 2.158599853407, -134.999712012729, 32, 'inapplicable')])
    else:
        stops.append(('mixed', 39.273375968344, -70.9218431, 32, 'unknown'))
    points = [s[1:4] for s in stops]
    for stop, target in zip(stops, replay(seed, body, points), strict=True):
        label, lat, lon, radius, status = stop
        row = record(seed, body, label, (lat, lon, radius), target, SHORE, status)
        # Without local contact the partial sea remains unresolved.
        assert target[AREA]['status'] == 'unknown' and target[AREA]['value'] is None
        grid = target['bodies.landscape-spacing']['grid']
        h, n = grid['groundM'], grid['side']
        centre, arm = len(h)//2, n//2
        tips = [h[centre+j] for j in (-arm, arm, -n*arm, n*arm)]
        wet = sum(z <= grid['seaLevelM'] for z in [h[centre], *tips]) / 5
        if 'ray.terrain.wet-share' in target:
            assert target['ray.terrain.wet-share']['value'] == wet
        if label in ('sea', 'outlet'):
            assert row['phase'] == 'liquid' and h[centre] <= grid['seaLevelM']
        elif label == 'mixed':
            assert row['phase'] == 'solid' and 0 < wet < 1
        elif status == 'available':
            assert row['material'] == 'mineral' and row['phase'] == 'solid' and wet == 0
            assert row['gradeSupportM'] == 2 * radius
            if label == 'hollow':
                assert min(tips) > h[centre]
                hollow = row
            elif label == 'crest':
                assert max(tips) < h[centre] and abs(hollow['grade'] - row['grade']) < .00005
                assert hollow['areaM2'] != row['areaM2']
        yield dict(row, wetShare=wet, elevationAboveSeaM=h[centre] - grid['seaLevelM'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='New JSON file with areas in block, chip, fines order')
    args = parser.parse_args()
    groundless()
    rows = list(controls())
    for world in PAIRS:
        rows.extend(coast(*world))
    if args.output:
        with args.output.open('x') as f:
            json.dump(rows, f, indent=2, allow_nan=False)
            f.write('\n')
    print(len(rows), 'sites matched in reverse without Life, including both sides of 135° W')
