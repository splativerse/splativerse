#!/usr/bin/env python3
"""Independent terrain fixture. Only the east rim of the disk is exposed."""
import json
from math import asin, atan2, cos, degrees, radians, remainder, sin
import sys


def bank(action, terrain, lat, lon, *sizes):
    lat, lon = float(lat), float(lon)
    radius = float(sizes[0]) if action == '--footprint' else 0
    assert (action, sizes) in (('--point', ('2',)), ('--footprint', ('8', '1')))
    datum = 6371000
    sea = .71 if terrain == '1-plates' else float(terrain.removeprefix('1-plates-sea'))
    base = dict(provider='ray.terrain', revision=1, terrain=terrain, cellM=float(sizes[-1]),
                referenceRadiusM=datum, seaFraction=sea)

    def point(name, latitude, longitude):
        wet = name != 'east'
        return dict(base, name=name, latitudeDeg=latitude, longitudeDeg=longitude, radiusM=0,
                    groundM=-1 if wet else 1, seaLevelM=0, depthM=int(wet), seaCovered=wet)

    centre = point('center', lat, lon)
    if not radius:
        return centre
    points = [centre]
    # Follow each initial bearing over the reference sphere, including off the equator.
    a, arc = radians(lat), radius / datum
    for name, bearing in [('east', 90), ('west', -90), ('north', 0), ('south', 180)]:
        b = radians(bearing)
        end = asin(sin(a)*cos(arc) + cos(a)*sin(arc)*cos(b))
        turn = atan2(sin(b)*sin(arc)*cos(a), cos(arc)-sin(a)*sin(end))
        points.append(point(name, degrees(end), remainder(lon+degrees(turn), 360)))
    return dict(base, latitudeDeg=lat, longitudeDeg=lon, radiusM=radius, points=points)


if __name__ == '__main__':
    if sys.argv[1:] == ['--forms']:
        print(json.dumps({'ray.terrain': {'point': ['1'], 'footprint': ['1']}}))
    else:
        print(json.dumps(bank(*sys.argv[1:])))
