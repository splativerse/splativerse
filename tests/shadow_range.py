"""Measure a stand from above and a natural ridge under two sun angles."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
import time

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.exploration import Trip
from runtime.layers import timings
from runtime.program_capture import recording_display
from runtime.recovery import rendered


def hold(trip, label, address, *, fly=False):
    if fly:
        trip.fly('ray fly-to ' + address)
    else:
        trip.send('ray goto ' + address)
    time.sleep(4)
    v = rendered(trip)
    datum, pose = address.split('@')
    keys = ('latitudeDeg', 'longitudeDeg', 'heightM', 'headingDeg', 'pitchDeg')
    errors = [abs(v[k]-float(value)) for k, value in zip(keys, pose.split(','), strict=True)]
    trip.check(label, v['address'].split('@')[0] == datum and v['exposureMode'] == 'fixed'
               and all(e < limit for e, limit in zip(errors, (1e-5, 1e-5, 1, .1, .1)))
               and trip.capture(label) > 8, camera=v)
    return v


def stand(trip, env, log):
    with trip.session(env, log, 'stand', '--no-session', gui=True, seed='190'):
        trip.ready()
        trip.send('set exposure fixed 0.5\nray lens 24 6 0\nray hud off')
        site = '1-plates-sea0.11@28.5144256,-57.6773183,'
        start = site + '844.52,162.18,-38.93'
        with trip.film('shade-stand'):
            hold(trip, 'start', start)
            hold(trip, 'out', site + '2950,140,-17', fly=True)
            hold(trip, 'horizon', site + '5200,140,-19', fly=True)
            hold(trip, 'back', start, fly=True)
    maps, decisions, inner = [], [], []
    # The event stream retains allocation messages emitted before Ray
    # announces the first frame. The terminal only prints later updates.
    with (trip.folder / 'stand.jsonl').open() as output:
        for event in output:
            line = json.loads(event).get('ray', '')
            if not isinstance(line, str):
                continue
            if m := re.match(r'land maps .*horizon (\d+) ms, (\d+) m, (\d+) pages', line):
                maps.append(m.groups())
            if m := re.search(r'shadow radius (\d+) m, (\d+) pages', line):
                inner.append(tuple(map(int, m.groups())))
            if line.startswith('land shadow budget '):
                decisions.append(line.strip())
    used = [(int(ms), int(radius), int(pages)) for ms, radius, pages in maps if int(radius)]
    local = 'RAY_LOCAL_SHADE_ONLY' in env
    if env.get('RAY_SHADE_BUDGET_MIB') == '1024' and not local:
        trip.check('Reserve memory before allocating the outer map',
                   bool(decisions) and all(d.endswith('local only') for d in decisions),
                   decisions=decisions)
        local = True
    trip.check('Check the selected light grids and their page support',
               bool(maps) and any(r > 1000 and n for r, n in inner)
               and (not used if local else any(r > 6000 and n for _, r, n in used)),
               localOnly=local, workerMsRadiusMPages=used, admission=decisions,
               innerRadiusMPages=max(inner, default=None))


def terrain(trip):
    points = ('-20.72334675768425 -117.75005633152689', '-20.721619735396462 -117.72974890489854')
    for epoch, expected in ((64000, 'lit'), (78000, 'terrain')):
        trip.send(f'clock set {epoch}')
        rows = []
        for p in points:
            command = f'site p3 {p} within 2880 filter 2 landscape'
            trip.send(command)
            event = trip.wait(lambda e: e.get('entry', {}).get('command') == command and e['entry'].get('done'))
            sample = event['entry']['details']['site']['sample']
            assert sample['seconds'] == epoch
            rows.append(sample['targets'][0])
        crest, basin = [r['bodies.slope-incidence']['primary'] for r in rows]
        top, bottom = [r['bodies.site-elevation']['value'] for r in rows]
        trip.check(f'Check the ridge and basin at {epoch} s', crest['visibility'] == 'lit'
                   and basin['visibility'] == expected and abs(top - bottom - 1486.89) < 1,
                   crest=crest, basin=basin, reliefM=top-bottom)


def ridge(trip, env, log):
    with trip.session(env, log, 'ridge', '--no-session', '--browse', '--with', 'biosphere', gui=True, seed='5158'):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        terrain(trip)
        trip.send('at p3\ngo p3 orbit')
        trip.ready()
        trip.send('set exposure fixed 0\nray lens 24 25 0\nray hud off')
        site = '1-plates-sea0.5@-20.7354319,-117.7168237,'
        start = site + '4000,305,-11'
        with trip.film('shade-ridge'):
            low = hold(trip, 'low', start)
            hold(trip, 'climb', site + '8500,305,-47', fly=True)
            back = hold(trip, 'return', start, fly=True)
        trip.send('clock set 64000')
        trip.ready()
        trip.send('ray lens 24 25 0\nray hud off')
        lit = hold(trip, 'lit', start)
        # The surveyed basin projects to this patch in the fixed capture.
        values = []
        for label in ('low', 'return', 'lit'):
            with Image.open(trip.folder / (label+'.png')) as frame:
                assert frame.size == (800, 600)
                values.append(ImageStat.Stat(frame.convert('L').crop((531, 504, 540, 513))).mean[0])
        trip.check('Revisit the shaded basin and then illuminate it', low['epochSeconds'] == back['epochSeconds'] == 78000
                   and lit['epochSeconds'] == 64000 and abs(values[0]-values[1]) < 5 and values[2]-values[0] > 60,
                   meanBrightness=values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--leg', choices=('stand', 'ridge', 'both'), default='both')
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(mode=0o700, parents=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', RAY_LOG_LAND='1', PYTHONDONTWRITEBYTECODE='1')
        for name, run in [('stand', stand), ('ridge', ridge)]:
            if args.leg in ('both', name):
                trip = Trip(args.launcher.absolute(), folder, tmp, checks)
                run(trip, env, log)
                timings(trip, name, prefix='shade-')


if __name__ == '__main__':
    main()
