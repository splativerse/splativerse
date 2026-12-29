"""Exercise generated terrain, session time and the report through the ordinary launcher."""
import json
import os
from pathlib import Path
import subprocess
import tempfile


app = Path(__file__).resolve().parents[1]
hollow = 'site p3 22.6988859 -151.99261091238202 within 960 filter 2 landscape'
shore = 'site p3 22.6957669 -151.4135428 within 960 filter 2 landscape'
epochs = [0, 33100, 36000, 43200, 0]


def check(root):
    commands = []
    for seconds in epochs:
        commands.extend([f'clock set {seconds}', hollow])
        if seconds == 33100:
            commands.append('tool site-report')
    commands.extend([shore, 'quit'])
    env = dict(os.environ, SPLATIVERSE_SETTINGS=str(root/'settings'), SPLATIVERSE_OUTPUT=str(root))
    run = subprocess.run([app/'splat', '5158', '--terminal', '--no-session', '--json',
                          '--socket', root/'session'], input='\n'.join(commands)+'\n',
                         text=True, stdout=subprocess.PIPE, env=env, check=True, timeout=90)
    entries = [json.loads(line).get('entry', {}) for line in run.stdout.splitlines()]
    sites = [entry['details']['site'] for entry in entries
             if entry.get('done') and entry.get('command') in (hollow, shore)]
    assert len(sites) == len(epochs)+1
    samples = [site['sample'] for site in sites]
    assert [s['seconds'] for s in samples[:-1]] == epochs
    assert samples[0] == samples[-2], 'Rewind must recover the same observation'
    inland = [s['targets'][0] for s in samples[:-1]]
    for key in ('landscape-spacing', 'catchment-area', 'sky-view', 'horizon', 'drain-outlet',
                'spill-depth', 'drain-length', 'depression-volume'):
        field = 'bodies.' + key
        assert inland[0][field]['status'] == 'available', inland[0][field]
        assert all(row[field] == inland[0][field] for row in inland), key
    assert inland[0]['bodies.depression-volume']['value'] > 0
    assert inland[0]['bodies.catchment-edge']['value'] == 1
    light = [row['bodies.slope-incidence'] for row in inland]
    assert [f['primary']['visibility'] for f in light] == [
        'below-horizontal', 'terrain', 'lit', 'lit', 'below-horizontal']
    assert light[0]['value'] == light[1]['value'] == 0 < light[2]['value'] < light[3]['value']
    coast = samples[-1]['targets'][0]
    assert coast['bodies.interface-material']['value'] == 'mineral'
    assert coast['bodies.interface-phase']['value'] == 'solid'
    assert coast['bodies.substrate-material']['status'] == 'unknown'
    assert coast['bodies.drain-outlet']['value'] == 'sea'
    assert coast['bodies.depression-volume']['value'] == coast['bodies.drain-fill']['value'] == 0
    report, = [e['details'] for e in entries if e.get('done') and e.get('command') == 'tool site-report']
    assert json.loads(Path(report['data']).read_text()) == sites[1]
    html = Path(report['reports'][0]).read_text()
    assert 'Terrain blocks the primary' in html and 'volume below spill' in html
    assert 'Estimated surface at the centre · solid mineral' in html
    print('5158/p3 · night, terrain shadow, direct light, rewind, coastal outlet and saved report passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        check(Path(folder))
