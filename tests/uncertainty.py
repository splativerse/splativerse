"""Compare measured support, the supplied scenario bound and the saved report."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

APP = Path(__file__).resolve().parents[1]
PARTS = Path(os.environ.get("SPLATIVERSE_PARTS", APP.parent))
SAMPLE = PARTS / "bodies/build/bin/sample"
DEPTH = "bodies.regolith-depth"
PEAK = "site p3 2.151630100181 -134.994618263594"
COMMANDS = [f"{PEAK} within {r} filter 2 landscape" for r in (8, 32)]
COMMANDS.append("site p3 -45 180 within 960 filter 2 landscape")
COMMANDS.append("site p3 2.156873156033 -135.000287987272 within 8 filter 2 landscape")


# Capture the sampler's reply before Navigator or the report sees it.
# For the substitute, omit the optional bound but preserve the estimate.
ADAPTER = """#!/usr/bin/env python3
import json, os, subprocess, sys
from pathlib import Path
root = Path(__file__).parent
raw = subprocess.check_output([os.environ['DIRECT_SAMPLE'], *sys.argv[1:]])
if '--with=landscape' in sys.argv and '--schema' not in sys.argv:
    report = json.loads(raw)
    row = report['targets'][0]['bodies.regolith-depth']
    if os.environ['WITHOUT_BOUND'] == '1':
        row['uncertainty'] = None
        row['method'] = 'Replacement without a sensitivity estimate'
        raw = json.dumps(report).encode()
    with (root / 'direct.jsonl').open('ab') as out:
        out.write(raw.strip() + b'\\n')
sys.stdout.buffer.write(raw)
"""


def inspect(folder, schema, substitute):
    folder.mkdir()
    probe = folder / 'capture'
    probe.write_text(ADAPTER)
    probe.chmod(0o700)
    commands = COMMANDS[:1] if substitute else COMMANDS
    sequence = ['clock set 36000']
    for command in commands:
        sequence += [command, 'tool site-report']
    env = dict(os.environ, SPLATIVERSE_SETTINGS=str(folder/'settings'), SPLATIVERSE_OUTPUT=str(folder),
               SPLATIVERSE_PLATES=str(folder/'plates'), QT_QPA_PLATFORM='offscreen',
               DIRECT_SAMPLE=str(SAMPLE.resolve()), WITHOUT_BOUND=str(int(substitute)))
    with tempfile.TemporaryDirectory() as tmp:
        raw = subprocess.check_output([APP/'splat', '5158', '--terminal', '--json', '--no-session',
                                       '--no-prefetch', '--sampler', probe, '--socket', tmp+'/socket'],
                                      text=True, input='\n'.join(sequence+['quit', '']), env=env, timeout=120)
    (folder/'session.jsonl').write_text(raw)
    entries = [event.get('entry', {}) for event in map(json.loads, raw.splitlines())]
    details = [e['details'] for e in entries if e.get('done') and e.get('command') in commands]
    reports = [e['details'] for e in entries if e.get('done') and e.get('command') == 'tool site-report']
    originals = list(map(json.loads, (folder/'direct.jsonl').read_text().splitlines()))
    assert len(commands) == len(details) == len(reports) == len(originals)
    for index, (source, entry, report) in enumerate(zip(originals, details, reports, strict=True)):
        site = entry['site']
        assert source == site['sample'] and site == json.loads(Path(report['data']).read_text())
        html = Path(report['reports'][0]).read_text()
        assert source['frame'] == 'site.point' and source['parent'] == 'p3' and source['seconds'] == 36000
        assert source['resolutionM'] == 2
        row = source['targets'][0]
        depth = row[DEPTH]
        assert depth['unit'] == schema['unit'] == 'm' and depth['status'] == 'available', depth
        assert depth['resolutionM'] == 2*source['radius']
        assert all(row['bodies.regolith-'+f]['uncertainty'] is None for f in ('in', 'out', 'rooting'))
        bound = depth['uncertainty']
        if substitute:
            assert bound is None and 'uncertainty unknown' in entry['text']
            assert 'Absolute uncertainty unknown' in html
            return depth
        assert depth['method'] == schema['method'] and depth['revision'] == schema['revision']
        assert 'Loose layer depth' in entry['text'] and f'uncertainty {bound:.6g} m' in entry['text']
        assert f'Absolute uncertainty {bound*1000:.6g} mm' in html and depth['method'] in html
        if index == 2:
            assert bound == 0 and depth['value'] == 0
            assert row['bodies.regolith-rooting']['status'] == 'inapplicable'
        else:
            assert bound > 0
            if index == 1:
                assert source['anchor'] == originals[0]['anchor']
            if index == 3:
                # Opposing flows cancel at both endpoints.
                assert math.isclose(depth['value'], .5)
            # Independently sweep the four measured rises. Include mobility
            # zero and nominal, and allow for a maximum between samples.
            grid = row['bodies.landscape-spacing']['grid']
            heights, n = grid['groundM'], grid['side']
            j, k = len(heights)//2, n//2
            rises = [heights[i]-heights[j] for i in (j-k, j+k, j-n*k, j+n*k)]
            assert heights[j]+min(rises) > grid['seaLevelM']
            slopes = [rise/source['radius']**2 for rise in rises]
            step = 8/1024
            curve = [.5 + sum(max(-.125, min(.125, i*step*s)) for s in slopes)
                     for i in range(1025)]
            assert math.isclose(curve[-1], depth['value'])
            peak = max(abs(d-curve[-1]) for d in curve)
            assert peak-1e-14 <= bound <= peak+step/2*sum(map(abs, slopes))+1e-14
        print(source['radius'], depth['value'], bound)
    first, second = [s['targets'][0][DEPTH] for s in originals[:2]]
    assert first['uncertainty'] != second['uncertainty']
    return first


def check(folder):
    schema = json.loads(subprocess.check_output([SAMPLE, '--with=landscape', '--schema']))
    assert schema['sample']['uncertainty'] == 'provider unit'
    field, = [f for f in schema['providers'] if f['name'] == DEPTH]
    assert field['footprints'] and field['revision'] == '2'
    regular = inspect(folder/'source', field, False)
    substitute = inspect(folder/'replacement', field, True)
    assert regular['value'] == substitute['value']
    print('Passed direct, site, saved JSON and HTML with and without a bound.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir()
        check(args.output.resolve())
    else:
        with tempfile.TemporaryDirectory() as tmp:
            check(Path(tmp))
