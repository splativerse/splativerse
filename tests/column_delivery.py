"""Check which graph observations survive a visit to a column through ./splat."""
import json
import os
from pathlib import Path
import subprocess

from column_session import columns, ROOT
from provider_survey import SITES


def check(seed, body, bodies):
    system = 'kept-278.jsonl' if seed == 278 else str(seed)
    source = ((bodies / 'system' / system).read_text() if seed == 278
              else json.dumps(dict(id='star', seed=seed)) + '\n')
    query = f'site {body} column 0 0'
    commands = ['clock set 0', query, 'clock set 36000', query]
    if seed == 278:
        commands += ['state p7.level-pressure 100000 Pa', 'state p7.level-radius 64000000 m', query]
    results = columns(seed, commands + ['quit'])
    assert len(results) == commands.count(query)
    for seconds, report in zip((0, 36000), results[:2], strict=True):
        col = report['column']
        assert col['system'] == system and col['frame'] == body and col['seconds'] == seconds
        assert col['metres'] == [0, 0, 1] and col['radius'] == 0 and 'anchor' not in col
        assert col['direction'] == dict(latitudeDeg=0, longitudeDeg=0)
        assert col['reality'] and col['revision']
        args = [bodies / 'build/bin/sample', body, '0', '0', '1', str(seconds), '0',
                '--reality='+col['reality'], '--revision='+col['revision'], body]
        direct, = json.loads(subprocess.check_output(args, text=True, input=source, timeout=15))['targets']
        for prefix, group in (('bodies.envelope-', 'envelope'), ('bodies.column-', 'fields')):
            facts = {k: v for k, v in direct.items() if k.startswith(prefix)}
            assert facts and col[group] == facts, (system, body, group, [
                k for k in facts.keys() | col[group].keys() if facts.get(k) != col[group].get(k)])
        assert len(col['envelope']) == 7 and 'bodies.column-ice-optics' in col['fields']
    if seed == 278:
        base, stated = (item['column'] for item in results[1:])
        assert base['revision'] != stated['revision'] and base['reality'] == stated['reality']
        assert base['seconds'] == stated['seconds']
        assert base['envelope'] == stated['envelope']
        assert base['envelope']['bodies.envelope-wind']['origin'] == 'drawn'
        assert base['fields']['bodies.column-pressure']['status'] == 'unknown'
        assert stated['fields']['bodies.column-pressure']['value'] == 100000
        assert stated['fields']['bodies.column-radius']['value'] == 64000000
        assert stated['envelope']['bodies.envelope-radius']['value'] != 64000000
    print(system, body, len(col['fields']), 'column and', len(col['envelope']), 'envelope readings at both epochs')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable delivery checks.')
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', ROOT.parent))
    for seed, body in SITES:
        check(seed, body, parts / 'bodies')
