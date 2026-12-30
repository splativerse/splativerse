"""Predict three fixed woodland samples, optionally check their saved surveys."""
import argparse
import json
import math
from pathlib import Path

from compare import require
import explain
import stand


def verify(report, pages, records, centre, origin):
    stream = report['terrain']['surfaceStream']
    home = tuple(stream['home'])
    page = pages[home]
    for key in ('digest', 'supplied', 'secondarySupplied', 'limited', 'omitted'):
        require(stream[key] == page[key], f'{home} differs on {key}')
    near = stream['nearby']
    local = [p + 128 * (i - j) for p, i, j in zip(near['nominalXZ'], home[1:], origin[1:], strict=True)]
    require(home[0] == origin[0] and math.dist(local, centre) < .02, 'wrong camera position')
    require(near['complete'] and not near['groupsOmitted'] and near['radiusNominalM'] == 16,
            'incomplete nearest-group survey')
    for row in [near['nearest'], *near['groups']]:
        source = records[row['id']]
        require(all(row.get(k) == v for k, v in source.items()), f"{row['id']} differs from worker")
    return near['nearest']['id']


def transect(binaries, reports):
    seed = '5158'
    body, sea, origin, _, _ = stand.SITES[seed]
    manifest = stand.measure.manifest(seed, body, binaries)
    pool = json.loads(manifest)['pool']
    requests = list(stand.requests(origin, stand.measure.landscape(sea, *origin), True))
    pages, records = {}, {}
    for reply in explain.worker(binaries / 'looks', manifest, requests):
        home = tuple(reply['home'])
        pages[home], items = stand.decode(reply, pool)
        require(not pages[home]['limited'] and not pages[home]['omitted'], f'incomplete page {home}')
        for item in items:
            require(item['id'] not in records, 'duplicate identity')
            records[item['id']] = item

    result = {}
    for label, x in [('open', 20), ('edge', 4), ('wood', -12)]:
        centre = (x, 20)
        nearby = []
        for item in records.values():
            _, i, j = item['home']
            u, v = item['nominalXZ']
            if math.dist((u + 128 * (i - origin[1]), v + 128 * (j - origin[2])), centre) < 16:
                nearby.append(item['properties'])
        result[label] = dict(latlon=stand.latitude_longitude(origin, centre),
                             tall=sum(p.get('stratum') == 'canopy' and p['heightM'] >= 8 for p in nearby),
                             flowers=sum(p.get('morphology') == 'flowering-herb' for p in nearby))
        if reports:
            def check(name):
                report = json.loads((reports / f'{name}.json').read_text())
                return verify(report, pages, records, centre, origin)
            nearest = check(label)
            result[label]['acceptedNearest'] = nearest
            if label == 'open':
                require(nearest == check('return'), 'different nearest identity on return')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binaries', type=Path, help='Bodies build/bin with Life')
    parser.add_argument('--reports', type=Path, help='open, edge, wood and return survey JSON directory')
    args = parser.parse_args()
    print(json.dumps(transect(args.binaries.resolve(), args.reports), indent=2))
