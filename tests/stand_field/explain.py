"""Inspect bounded plant decisions on the same terrain as a stand survey."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile


def owners(home, at, radius):
    """Closed disk intersecting half-open pages on one cube face."""
    face, x, z = home
    u, v = at
    if not (0 <= face < 6 and 0 <= u < 128 and 0 <= v < 128 and 0 < radius <= 16):
        raise ValueError('Expected a valid face, page-local centre and radius in (0,16]')
    for j in range(math.floor((v-radius)/128), math.floor((v+radius)/128)+1):
        for i in range(math.floor((u-radius)/128), math.floor((u+radius)/128)+1):
            if math.hypot(max(0, abs(u-128*i-64)-64), max(0, abs(v-128*j-64)-64)) > radius:
                continue
            if not (1 <= x+i < 65535 and 1 <= z+j < 65535):
                raise ValueError('This terrain probe needs a halo inside one cube face')
            yield (face, x+i, z+j), (u-128*i, v-128*j)


def terrain_requests(terrain, sea, living, pages):
    # Fetch only the owner pages and the neighbours needed for the 10x10 grids.
    needed = sorted({(f, x+i, z+j) for (f, x, z), _ in pages
                     for i in (-1, 0, 1) for j in (-1, 0, 1)})
    stream = ''.join(f'{f} {x} {z}\n' for f, x, z in needed)
    samples = subprocess.check_output([terrain, str(sea)], text=True, input=stream, timeout=60)
    cells = iter(samples.splitlines())
    grid = {home: [list(map(float, next(cells).split())) for _ in range(64)] for home in needed}
    if next(cells, None) is not None:
        raise ValueError('Extra terrain samples')
    for (f, x, z), centre in pages:
        inner = grid[f, x, z]
        q = dict(home=[f, x, z], radiusM=6371000, facts=True, cells=[c[:7] for c in inner],
                 reliefM=[c[7:11] for c in inner], profileM=[c[11:23] for c in inner])
        if living:
            q['halo'] = [grid[f, x+i//8, z+j//8][8*(j%8)+i%8][:7]
                         for j in range(-1, 9) for i in range(-1, 9)
                         if i not in range(8) or j not in range(8)]
        yield q, centre


def worker(looks, manifest, requests):
    with tempfile.TemporaryDirectory() as tmp:
        resource = Path(tmp)/'surface.json'
        resource.write_text(manifest)
        result = subprocess.check_output([looks, '--surface-worker', resource], text=True,
                                         input=''.join(json.dumps(q)+'\n' for q in requests), timeout=90)
    replies = [json.loads(line) for line in result.splitlines()]
    for q, reply in zip(requests, replies, strict=True):
        if reply.get('home') != q['home']:
            raise ValueError(reply.get('error', 'Wrong surface page'))
    return replies


def prepare(stand, seed, body, home, at, radius, limit, page_limit, binaries=None):
    data = stand.measure.manifest(seed, body, binaries)
    manifest = json.loads(data)
    prefix = '1-plates-sea'
    terrain = manifest.get('terrainRevision', '')
    if not terrain.startswith(prefix) or manifest['seconds'] != 0 or manifest.get('vertexHalo', 1) != 1:
        raise ValueError('Expected plate terrain at epoch zero')
    sea = float(terrain[len(prefix):])
    if seed in stand.SITES and body == stand.SITES[seed][0] and sea != stand.SITES[seed][1]:
        raise ValueError('Survey sea fraction changed')
    pages = list(owners(home, at, radius))
    requests = []
    for q, (u, v) in terrain_requests(stand.measure.HERE/'terrain', sea,
                                       manifest.get('pool'), pages[:page_limit]):
        q['explain'] = dict(x=u, z=v, radius=radius, limit=limit)
        requests.append(q)
    return data, requests, [h for h, _ in pages]


def compact(requests):
    return [dict(q, explain=dict(q['explain'], only=True)) for q in requests]


def report(requests, required, replies):
    visited = []
    decisions = []
    statuses = set()
    considered = 0
    scope = None
    for q, reply in zip(requests, replies, strict=True):
        trace = reply.get('explanation')
        if not trace or trace.get('version') != 1:
            raise ValueError('This worker does not support decision traces')
        if trace['status']=='complete' and (trace.get('provider')!='life.population'
                or trace.get('considered') != len(trace['decisions'])):
            raise ValueError('Incomplete census marked complete')
        statuses.add(trace['status'])
        if 'provider' in trace:
            current = {k: v for k, v in trace.items() if k not in ('considered', 'decisions', 'status')}
            if scope is not None and current != scope:
                raise ValueError('Inconsistent population revisions')
            scope = current
        considered += trace.get('considered', 0)
        visited.append(q['home'])
        for d in trace.get('decisions', []):
            decisions.append(dict(d, home=q['home']))
    decisions.sort(key=lambda d: d['id'])
    if len({d['id'] for d in decisions}) != len(decisions):
        raise ValueError('Duplicate owner')
    if set(map(tuple, visited)) != set(required) or 'truncated' in statuses:
        status = 'truncated'
    elif len(statuses) != 1:
        raise ValueError('Inconsistent page statuses')
    else:
        status, = statuses
    outcomes = Counter(d['outcome'] for d in decisions)
    cells = []
    for q in requests:
        u, v, radius = (q['explain'][k] for k in ('x', 'z', 'radius'))
        touched = [8*j+i for j in range(8) for i in range(8)
                   if math.hypot(max(0, abs(u-16*i-8)-8), max(0, abs(v-16*j-8)-8)) <= radius]
        cells.append(dict(home=q['home'], intersecting=touched,
                          sampled=len(q['cells']), halo=len(q.get('halo', []))))
    return dict(status=status, scope=scope, required=sorted(required), visited=sorted(visited),
                cells=sorted(cells, key=lambda c: c['home']),
                considered=considered, outcomes=dict(outcomes),
                empty=outcomes['established'] == 0 if status == 'complete' else None,
                decisions=decisions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path, help='stand survey directory with stand.json and terrain')
    parser.add_argument('--seed', default='5158')
    parser.add_argument('--body', help='another generated mixed plate host, requires --home and --at')
    parser.add_argument('--bin-dir', type=Path, help='alternate Bodies build/bin')
    parser.add_argument('--site', choices=['flower', 'gap', 'sterile'], default='flower')
    parser.add_argument('--home', type=int, nargs=3, metavar=('FACE', 'X', 'Z'))
    parser.add_argument('--at', type=float, nargs=2, metavar=('X', 'Z'))
    parser.add_argument('--radius', type=float, default=2.5)
    parser.add_argument('--limit', type=int, default=128, help='decisions per owner page (1..256)')
    parser.add_argument('--pages', type=int, default=4, help='maximum owner pages (1..4)')
    parser.add_argument('--details', action='store_true', help='show all returned decisions')
    args = parser.parse_args()
    if not args.seed.isascii() or not args.seed.isdecimal() or int(args.seed) >= 2**64:
        parser.error('Expected an unsigned 64-bit seed')
    args.seed = str(int(args.seed))
    if args.body and (not args.body.startswith('p') or not args.body[1:].isdecimal()):
        parser.error('Expected a planet ID')
    if not (1 <= args.pages <= 4 and 1 <= args.limit <= 256):
        parser.error('Expected 1..4 pages and 1..256 decisions per page')
    os.environ['BLOCK_FIELD_OUTPUT'] = str(args.survey.resolve())
    import stand
    if not args.body:
        if args.seed not in stand.SITES:
            parser.error('Supply --body, --home and --at for another seed')
        args.body = stand.SITES[args.seed][0]
        if args.home is None and args.at is None:
            host = json.loads((args.survey/'stand.json').read_text())[args.seed]
            if args.site not in host or host['body'] != args.body:
                parser.error('Site absent from this host')
            args.home, args.at = (host[args.site][k] for k in ('home', 'nominalXZ'))
    if args.home is None or args.at is None:
        parser.error('Supply both --home and --at')
    binaries = args.bin_dir or stand.measure.BODIES/'build/bin'
    schema = subprocess.run([binaries/'system', '--with', 'biosphere', '--schema'],
                            text=True, capture_output=True, timeout=10)
    if schema.returncode and 'there is no part biosphere' in schema.stderr:
        print(json.dumps(dict(status='missing-provider', provider='biosphere', empty=None)))
        return
    schema.check_returncode()
    try:
        data, requests, required = prepare(stand, args.seed, args.body, args.home, args.at,
                                           args.radius, args.limit, args.pages, binaries)
        requests = compact(requests)
        result = report(requests, required, worker(binaries/'looks', data, requests))
    except (ValueError, KeyError, subprocess.CalledProcessError) as e:
        parser.error(str(e))
    manifest = json.loads(data)
    result.update(terrainRevision=manifest['terrainRevision'],
                  rootContactRevision=manifest.get('rootContactRevision'),
                  seed=args.seed, body=args.body, home=args.home, nominalXZ=args.at,
                  radius=args.radius, epochSeconds=0, decisionLimitPerPage=args.limit)
    if not args.details:
        rows = result.pop('decisions')
        for key, accepted in [('example', True), ('rejection', False)]:
            candidates = [d for d in rows if (d['outcome']=='established') == accepted]
            if candidates:
                def distance(d):
                    return math.dist(args.at, [v + 128*(d['home'][i]-args.home[i])
                                                for i, v in enumerate(d['nominalXZ'], 1)])
                result[key] = min(candidates, key=distance)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
