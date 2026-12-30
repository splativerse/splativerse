"""Compare mixed placement across page cuts, restarts and a visual-only perturbation."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path

from check_explanation import benchmark
import explain


def census(stand, replies, pool):
    rows = {}
    for reply in replies:
        summary, items = stand.decode(reply, pool)
        assert not summary['limited'] and not summary['omitted']
        for item in items:
            assert item['id'] not in rows
            rows[item['id']] = item
    return rows


def perturb(stand, args, seed):
    body, sea, home, _, flower = stand.SITES[seed]
    data = stand.measure.manifest(seed, body, args.bin)
    manifest = json.loads(data)
    pool = manifest['pool']
    # Hold chip sizing at the original milestone 2 revision for the
    # historical loss counts. Also compare the current size distribution.
    varied = manifest.pop('chipSizeRevision', None)
    assert varied in (None, 1)
    fixed = json.dumps(manifest)
    assert manifest.pop('basalContactRevision') == 1
    legacy = json.dumps(manifest)
    requests = list(stand.requests(home, stand.measure.landscape(sea, *home), pool))
    looks = args.bin/'looks'
    baseline = explain.worker(looks, fixed, requests)
    assert baseline == explain.worker(looks, legacy, requests)
    if args.previous:
        assert baseline == explain.worker(args.previous, legacy, requests)
    assert baseline == explain.worker(args.variant, fixed, requests[::-1])[::-1]
    if varied:
        revised = explain.worker(looks, data, requests)
        assert revised == explain.worker(args.variant, data, requests[::-1])[::-1]

        def retained(reply):
            return [item for item in stand.decode(reply, pool)[1]
                    if item['properties'].get('layer') != 'chip']

        for old, new in zip(baseline, revised, strict=True):
            assert retained(old) == retained(new)
    # Positive control. The same perturbation must affect historical clearance.
    current = census(stand, baseline, pool)
    wide = census(stand, explain.worker(args.variant, legacy, requests), pool)
    assert wide.keys() < current.keys()
    assert all(current[k] == v for k, v in wide.items())
    removed = sorted(current.keys() - wide.keys())
    assert len(removed) == {'17305': 56, '5158': 102}[seed]
    assert all(current[k]['properties'].get('layer') == 'chip' for k in removed)
    print(seed, 'pages', len(requests), 'records', len(current), 'minerals',
          sum('material' in v['properties'] for v in current.values()),
          'legacy losses', len(removed), 'example', removed[0], 'revised losses 0')
    return current[flower]


def clips(query):
    # The plant trace supports half-open clips. A narrow sliver in the
    # next page lies entirely on one side of the split.
    x, z = (query['explain'][k] for k in ('x', 'z'))

    # A 16 m quadrant can exceed the 256-decision limit. Split each
    # quadrant once more along X, leaving the sliver intact.
    def cuts(t, offsets):
        edges = [0] + [t+d for d in offsets if 0 < t+d < 128] + [128]
        return zip(edges, edges[1:])

    for left, right in cuts(x, [-8, 0, 8] if query['explain']['radius'] == 16 else [0]):
        for top, bottom in cuts(z, [0]):
            yield dict(query, explain=dict(query['explain'], clip=[left, top, right, bottom]))


def disk(stand, args, flower, radius):
    home, at = flower['home'], flower['nominalXZ']
    data, queries, owners = explain.prepare(stand, '17305', 'p2', home, at, radius, 256, 4, args.bin)
    looks, pool = args.bin/'looks', json.loads(data)['pool']
    replies = explain.worker(looks, data, queries)
    whole = explain.report(queries, owners, replies)
    assert whole['status'] == ('complete' if radius == 2.5 else 'truncated')

    def distance(row):
        x, z = row['nominalXZ']
        _, i, j = row['home']
        return math.dist(at, (x+128*(i-home[1]), z+128*(j-home[2])))

    rows = {k: v for k, v in census(stand, replies, pool).items() if distance(v) <= radius}
    children = [child for q in queries for child in clips(q)][::-1]
    divided, decisions = {}, {}
    for q, reply in zip(children, explain.worker(looks, data, children), strict=True):
        trace = reply['explanation']
        assert trace['status'] == 'complete' and trace['considered'] == len(trace['decisions'])
        for d in trace['decisions']:
            assert d['id'] not in decisions
            decisions[d['id']] = d
        # Mixed records have page scope. Clip them explicitly by centre.
        left, top, right, bottom = q['explain']['clip']
        for k, v in census(stand, [reply], pool).items():
            x, z = v['nominalXZ']
            if left <= x < right and top <= z < bottom and distance(v) <= radius:
                assert k not in divided
                divided[k] = v
    assert divided == rows and len(decisions) == whole['considered']
    plants = {k for k, v in rows.items() if 'lineageId' in v['properties']}
    assert plants == {k for k, d in decisions.items() if d['outcome'] == 'established'}
    stones = rows.keys() - plants
    nearest = min(stones, key=lambda k: distance(rows[k]))
    assert nearest == 'fragment-1-7011203388959755619'
    shoots = sum('parentId' in rows[k] for k in plants)
    flowers = sum(rows[k]['properties'].get('morphology') == 'flowering-herb' for k in plants)
    fragments = 24 if json.loads(data).get('chipSizeRevision') == 1 else 25
    expected = (10, 20, 2, 2, 37) if radius == 2.5 else (283, 450, 21, fragments, 977)
    assert (len(plants)-shoots, shoots, flowers, len(stones), len(decisions)) == expected
    print(radius, 'owners', len(owners), 'clips', len(children), 'roots', len(plants)-shoots,
          'shoots', shoots, 'flowers', flowers, 'stones', len(stones), 'nearest', nearest,
          distance(rows[nearest]), 'plant decisions', Counter(d['outcome'] for d in decisions.values()))
    if args.repeats:
        print('pages', benchmark(looks, data, queries, args.repeats))
        print('clips', benchmark(looks, data, children, args.repeats))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path, help='stand survey directory containing terrain')
    parser.add_argument('--bin', required=True, type=Path, help='Bodies bin directory with Life')
    parser.add_argument('--variant', required=True, type=Path, help='looks with a wider visual trunk')
    parser.add_argument('--previous', type=Path, help='optional pre-change stock looks')
    parser.add_argument('--repeats', type=int, default=0, help='warm samples per mode on Linux')
    args = parser.parse_args()
    os.environ['BLOCK_FIELD_OUTPUT'] = str(args.survey.resolve())
    import stand
    flower = perturb(stand, args, '17305')
    perturb(stand, args, '5158')
    small = disk(stand, args, flower, 2.5)
    large = disk(stand, args, flower, 16)
    assert small.keys() < large.keys() and all(v == large[k] for k, v in small.items())


if __name__ == '__main__':
    main()
