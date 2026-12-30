"""Check bounded traces against an independent nine-page stand census."""
import argparse
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

import explain


def without_trace(q):
    return {k: v for k, v in q.items() if k != 'explain'}


def verify(stand, seed, host, site):
    saved = host[site]
    disk = saved['disks']['2.5']
    data, queries, required = explain.prepare(stand, seed, host['body'], saved['home'],
                                               saved['nominalXZ'], 2.5, 256, 4)
    assert len(required) == saved['coverage']['2.5']['pages']
    looks = stand.measure.LOOKS
    plain = [without_trace(q) for q in queries]
    # Reuse the process, forcing release of the first page before revisiting it.
    batch = plain + queries + queries[::-1]
    replies = explain.worker(looks, data, batch)
    n = len(queries)
    first = replies[n:2*n]
    assert first == replies[2*n:][::-1]
    assert first == explain.worker(looks, data, queries)
    for reply, base in zip(first, replies[:n], strict=True):
        assert {k: v for k, v in reply.items() if k != 'explanation'} == base
        assert not reply.get('omitted')
        if reply['home'] == saved['home']:
            assert stand.decode(reply, host['pool'])[0]['digest'] == saved['page']['digest']
    compact = explain.worker(looks, data, explain.compact(queries))
    assert compact == [dict(home=r['home'], explanation=r['explanation']) for r in first]
    result = explain.report(queries, required, first)
    assert sum(len(c['intersecting']) for c in result['cells']) == saved['coverage']['2.5']['cells']
    if site == 'sterile':
        assert result['status'] == 'sterile' and result['empty'] is None and not result['decisions']
        return result
    assert result['status'] == 'complete' and result['empty'] == (site == 'gap')
    assert result == explain.report(queries[::-1], required, first[::-1])
    rows = result['decisions']
    assert len(rows) == result['considered']
    accepted = [d for d in rows if d['outcome']=='established']
    assert len(accepted) == disk['roots'] + disk['shoots']
    assert sum('parentId' in d for d in accepted) == disk['shoots']
    assert sum(d.get('floweringHabit', {}).get('passed', False) for d in accepted) == disk['flowers']
    if site == 'flower':
        nearest = saved['nearest']
        root, = (d for d in accepted if d['id']==nearest['id'])
        assert root['lineageId'] == nearest['properties']['lineageId']
        assert math.isclose(root['heightM'], nearest['properties']['heightM'], rel_tol=1e-6)
        assert root['floweringHabit']['passed'] and root['soil']['passed']
    else:
        assert rows and all(d['outcome']=='soil' for d in rows)
    for d in rows:
        if 'soil' in d:
            soil = d['soil']
            assert (soil['draw'] < soil['probability']) == soil['passed'] == (d['outcome'] != 'soil')
    halves = [dict(q, explain=dict(q['explain'], clip=clip))
              for q in queries for clip in ([0, 0, q['explain']['x'], 128], [q['explain']['x'], 0, 128, 128])]
    parts = explain.worker(looks, data, halves)
    split = [dict(d, home=r['home']) for r in parts for d in r['explanation']['decisions']]
    assert sorted(split, key=lambda d:d['id']) == rows
    short = [dict(q, explain=dict(q['explain'], limit=1)) for q in queries]
    limited = explain.report(short, required, explain.worker(looks, data, short))
    assert limited['status']=='truncated' and limited['empty'] is None
    if n>1:
        partial = explain.report(queries[:1], required, first[:1])
        assert partial['status']=='truncated' and partial['empty'] is None
    return result


def benchmark(looks, data, queries, repeats):
    """Each interval covers a complete disk including the records pipe, excluding JSON decoding."""
    report = {}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'surface.json'
        path.write_text(data)
        for mode, batch in [('ordinary', list(map(without_trace, queries))),
                            ('trace', queries), ('compact', explain.compact(queries))]:
            lines = [(json.dumps(q)+'\n').encode() for q in batch]
            durations = []
            with subprocess.Popen([looks, '--surface-worker', path], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE) as child:
                for i in range(repeats+2):
                    start = time.perf_counter_ns()
                    output = []
                    for line in lines:
                        child.stdin.write(line)
                        child.stdin.flush()
                        output.append(child.stdout.readline())
                    elapsed = (time.perf_counter_ns()-start)/1e6
                    for raw in output:
                        row = json.loads(raw)
                        assert 'error' not in row and ('explanation' in row)==(mode!='ordinary')
                    if i>=2:
                        durations.append(elapsed)
                # Sample after exec. wait4 also includes the forked Python image.
                status = Path(f'/proc/{child.pid}/status').read_text().splitlines()
                peak = next(int(s.split()[1]) for s in status if s.startswith('VmHWM:'))
                child.stdin.close()
                assert child.wait(timeout=10)==0
            report[mode] = dict(medianMs=statistics.median(durations),
                                p95Ms=sorted(durations)[math.ceil(.95*repeats)-1],
                                peakWorkerKiB=peak, responseBytes=sum(map(len, output)))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('--without-life', type=Path, help='Bodies build/bin compiled without Life')
    parser.add_argument('--repeats', type=int, default=20)
    args = parser.parse_args()
    os.environ['BLOCK_FIELD_OUTPUT'] = str(args.survey.resolve())
    import stand
    study = json.loads((args.survey/'stand.json').read_text())
    for seed in stand.SITES:
        host = study[seed]
        for site in (['flower','gap'] if host['pool'] else ['sterile']):
            result = verify(stand, seed, host, site)
            print(seed, site, result['status'], result['outcomes'], flush=True)
    if args.without_life:
        raw = subprocess.check_output([sys.executable, '-B', explain.__file__, args.survey,
                                       '--bin-dir', args.without_life])
        missing = json.loads(raw)
        assert missing['status']=='missing-provider' and missing['empty'] is None
        print('without Life', missing)
    if args.repeats:
        flower = study['5158']['flower']
        data, queries, _ = explain.prepare(stand, '5158', 'p3', flower['home'],
                                           flower['nominalXZ'], 2.5, 128, 4)
        print(json.dumps(benchmark(stand.measure.LOOKS, data, queries, args.repeats), indent=2))


if __name__ == '__main__':
    main()
