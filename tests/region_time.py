"""Compare a shore during playback, direct jumps and a fresh terminal session."""
import json
import os
from pathlib import Path
import sys
import tempfile

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from runtime.exploration import Trip

SITE = 'site p3 22.6957669 -151.4135428 within 960 filter 2 landscape'
DAY = 86400
FIXED = ('bodies.site-relief', 'bodies.catchment-area', 'bodies.drain-length',
         'bodies.regolith-depth', 'life.pool')


def review(folder):
    folder.mkdir()
    with tempfile.TemporaryDirectory() as tmp, (folder / 'checks.jsonl').open('x') as checks, (
            folder / 'stderr').open('x') as log:
        env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=str(folder),
                   QT_QPA_PLATFORM='offscreen')
        trip = Trip(APP / 'splat', folder, tmp, checks)
        samples = {}

        def observe(label, command):
            trip.send(command + '\n' + SITE)
            event = trip.wait(lambda e: e.get('entry', {}).get('command') == SITE
                              and e['entry'].get('done'), 30)
            sample = event['entry']['details']['site']['sample']
            target = sample['targets'][0]
            light = target['bodies.slope-incidence']['primary']
            trip.check(label, light is not None, epoch=sample['seconds'], elevationDeg=light['elevationDeg'],
                       wetShare=target['ray.terrain.wet-share']['value'], revision=sample['revision'])
            samples[label] = sample
            return sample['seconds']

        def run(name):
            return trip.session(env, log, name, '--no-session', '--json', '--with', 'biosphere', seed='5158')

        stops = {}
        with run('play'):
            observe('start', 'clock pause\nclock set 0')
            for days, speed in [(1, 86400), (7, 604800), (365, 1000000), (364, -86400)]:
                trip.send(f'clock speed {speed}\nclock play')
                trip.wait(lambda e: e.get('changed') == 'motion' and e['to']['clock']['speed'] == speed
                          and (e['to']['clock']['seconds'] - days * DAY) * speed >= 0, 60)
                stops[days] = observe(f'play-{days}', 'clock pause')
            observe('rewind', 'clock set 0')
        with run('reload'):
            for days, seconds in stops.items():
                observe(f'jump-{days}', f'clock pause\nclock set {seconds}')
                observe(f'exact-{days}', f'clock set {days * DAY}')
            observe('millennium', f'clock set {365000 * DAY}')
            observe('return', 'clock set 0')

        start = samples['start']
        assert start['seconds'] == 0 and 0 < start['targets'][0]['ray.terrain.wet-share']['value'] < 1
        assert samples['rewind'] == samples['return'] == start
        assert stops[364] < 365 * DAY <= stops[365]
        for days in stops:
            assert samples[f'exact-{days}']['seconds'] == days * DAY
            assert samples[f'play-{days}'] == samples[f'jump-{days}'], days
        assert samples['millennium']['seconds'] == 365000 * DAY
        for field in FIXED:
            expected = start['targets'][0][field]
            assert expected['status'] == 'available' and expected['value'] is not None, field
            for label, sample in samples.items():
                assert sample['targets'][0][field] == expected, (label, field)
        assert len({s['targets'][0]['bodies.slope-incidence']['primary']['elevationDeg']
                    for s in samples.values()}) > 1
        changed = sorted(k for k, value in start['targets'][0].items()
                         if any(s['targets'][0].get(k) != value for s in samples.values()))
        print('Changed observations:', ', '.join(changed))
        print('Regional time check passed')


if __name__ == '__main__':
    review(Path(sys.argv[1]).resolve())
