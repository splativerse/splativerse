"""Measure shadows across forests, ridges and frozen ground as the view or light changes."""
import argparse
import json
import math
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


def hold(trip, label, address, *, fly=False, delay=4):
    if fly:
        trip.fly('ray fly-to ' + address)
    else:
        trip.send('ray goto ' + address)
    time.sleep(delay)
    v = rendered(trip)
    datum, pose = address.split('@')
    keys = ('latitudeDeg', 'longitudeDeg', 'heightM', 'headingDeg', 'pitchDeg')
    errors = [abs(v[k]-float(value)) for k, value in zip(keys, pose.split(','), strict=True)]
    trip.check(label, v['address'].split('@')[0] == datum and v['exposureMode'] == 'fixed'
               and all(e < limit for e, limit in zip(errors, (1e-5, 1e-5, 1, .1, .1)))
               and trip.capture(label) > 8, camera=v)
    return v


def ice(trip, env, log):
    """Compare a fixed patch before and after the last individual fragments retire."""
    with trip.session(env, log, 'ice', '--no-session', '--browse', gui=True, seed='10'):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send('set exposure fixed 2\nat p13')
        trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == 'p13')
        trip.send('go p13 0 0')
        trip.ready()
        trip.settle()
        datum = rendered(trip)['address'].split('@')[0]
        trip.send('ray hud off')
        patches = {}
        source = None
        with trip.film('shade-ice'):
            for height, lens in ((100, 30), (240, 30), (400, 120), (600, 120)):
                label = f'ice-{lens}-{height}'
                trip.send(f'ray lens {lens} 6 0')
                v = hold(trip, label, f'{datum}@0,0,{height},85.36,-89', delay=2)
                t = v['terrain']
                scatter = t['scatter']
                if source is None:
                    source = scatter['id']
                trip.check(f'Check the frozen surface at {height} m',
                           t['frozenSea'] and t['referenceRadiusM'] == 2949805
                           and scatter['id'] == source and not t['surfaceStream']['failures']
                           and abs(v['focalLengthMm'] - lens) < .01 and v['exposureStops'] == 2
                           and abs(v['heightM'] - height) < .05)
                # The camera looks one degree off vertical. Follow nadir down
                # the image as the lens narrows. Compare equal ground scales.
                if height in (100, 400):
                    w, h = v['pixels']
                    f = h / (2 * math.tan(math.radians(v['verticalFovDeg']) / 2))
                    y = round(h/2 + f * math.tan(math.radians(90 + v['pitchDeg'])))
                    with Image.open(trip.folder / (label + '.png')) as image:
                        patches[height] = image.convert('L').crop((w//4, y-h//4, 3*w//4, y+h//4))

        # Contrast gain on the original pattern. Unrelated noise earns no gain.
        a, b = patches[100], patches[400]
        near, far = ImageStat.Stat(a), ImageStat.Stat(b)
        ma, mb = near.mean[0], far.mean[0]
        covariance = sum((x-ma)*(y-mb) for x, y in zip(a.tobytes(), b.tobytes(), strict=True)) / near.count[0]
        gain = covariance / near.var[0] if near.var[0] else 0
        trip.check('Retain the ice pattern after changing lens and altitude',
                   gain > .35, gain=gain, nearDeviation=near.stddev[0], farDeviation=far.stddev[0])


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


def crowns(trip, env, log):
    """Cross the same stand boundaries twice without changing the lens or look direction."""
    with trip.session(env, log, 'crowns', '--no-session', gui=True, seed='190'):
        trip.ready()
        trip.send('set exposure fixed 0.5\nray lens 24 6 0\nray hud off')
        site = '1-plates-sea0.11@28.5144256,-57.6773183,'
        start = site + '3800,140,-18.5'
        # Retained detail depends on the direction of approach.
        trip.send('ray goto ' + start)
        time.sleep(6)
        with trip.film('shade-crowns'):
            first = rendered(trip)
            trip.check('Start over the bend', abs(first['heightM'] - 3800) < 1 and
                       trip.capture('start') > 8, camera=first)
            high = hold(trip, 'high', site + '4900,140,-18.5', fly=True, delay=2)
            back = hold(trip, 'return', start, fly=True, delay=2)
            trip.check('Keep the same light, lens and framing on return',
                       first['address'] == back['address'] and all(
                           view['exposureMode'] == 'fixed' and abs(view['exposureStops'] - .5) < 1e-5
                           and abs(view['verticalFovDeg'] - first['verticalFovDeg']) < 1e-5
                           and max(abs(a-b) for a, b in zip(view['terrain']['primaryTowardWorld'],
                                                            first['terrain']['primaryTowardWorld'], strict=True)) < 1e-6
                           for view in (first, high, back)))


def primary(site):
    incidence = site['bodies.slope-incidence']
    if not incidence.get('primary'):
        reason = incidence.get('none') or incidence.get('status', 'unknown')
        raise RuntimeError(f"Missing terrain illumination ({reason}). Check that Ray's wind_fetch "
                           "target is built beside the renderer and the terrain provider is available.")
    return incidence['primary']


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
        crest, basin = [primary(r) for r in rows]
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


def valley(trip, env, log):
    # This ridge lies beyond the 2,880 m site survey. The local horizon
    # stays open at both epochs. See the two 40 km terrain profiles.
    with trip.session(env, log, 'valley', '--no-session', '--browse', '--with', 'biosphere', gui=True, seed='5158'):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send('state p3.cloud 0')
        trip.wait(lambda e: e.get('changed') == 'stated' and e['to'].get('p3.cloud') == '0')
        wide = '1-plates-sea0.5@0.8393631,-138.4440155,11769.51,42.845,-17.944'
        # A direct goto within 30 m of the ground starts in walking mode.
        near = '1-plates-sea0.5@1.0472127,-138.3657052,2880.80,132.847,2.5'

        def survey(seconds, elevation):
            command = 'site p3 1.0472127399 -138.3657052496 within 2880 filter 2 landscape'
            trip.send(command)
            event = trip.wait(lambda e: e.get('entry', {}).get('command') == command and e['entry'].get('done'))
            sample = event['entry']['details']['site']['sample']
            site = sample['targets'][0]
            sun = primary(site)
            trip.check(f'Check the local horizon at {seconds} s',
                       sample['seconds'] == seconds and sun['visibility'] == 'lit'
                       and abs(sun['elevationDeg'] - elevation) < .05
                       and abs(site['bodies.site-elevation']['value'] - 2837.8) < 1, primary=sun)

        trip.send('clock set 20000')
        survey(20000, 1.7)
        trip.send('at p3\ngo p3 orbit')
        trip.ready()
        trip.send('set exposure fixed 0\nray lens 24 25 0\nray hud off')
        with trip.film('shade-valley'):
            low = hold(trip, 'wide', wide)
            floor = hold(trip, 'floor', near, fly=True)
        trip.send('clock set 24000')
        trip.ready()
        survey(24000, 9.22)
        trip.send('ray lens 24 25 0\nray hud off')
        # Each epoch loads its own scene. Start a new clip after the
        # handoff so timing records can use that scene's frame numbers.
        with trip.film('sunlit-valley'):
            higher = hold(trip, 'higher', near)
            lit = hold(trip, 'lit', wide, fly=True)

        def patch(name, x, y, radius):
            with Image.open(trip.folder / (name + '.png')) as frame:
                assert frame.size == (800, 600)
                return frame.convert('L').crop((x-radius, y-radius, x+radius+1, y+radius+1))

        # Predicted disc centres in the two ground views and the same
        # receiving slope projected in both oblique views.
        peaks = [patch('floor', 400, 308, 6).getextrema()[1], patch('higher', 409, 229, 6).getextrema()[1]]
        slope = [ImageStat.Stat(patch(label, 172, 337, 4)).mean[0] for label in ('wide', 'lit')]
        trip.check('Watch the primary clear the distant ridge',
                   low['epochSeconds'] == floor['epochSeconds'] == 20000
                   and higher['epochSeconds'] == lit['epochSeconds'] == 24000
                   and floor["navigation"] == higher["navigation"] == "flight"
                   and abs(floor["heightM"] - higher["heightM"]) < .5
                   and peaks[0] < 150 and peaks[1] > 190 and slope[1] - slope[0] > 60,
                   discPeak=peaks, slopeMean=slope)


def installed_sources(folder, cameras):
    """Join the last published map to the recorded frame, never to a worker completion."""
    snapshots = {}
    installed = {}
    with (folder / 'revisit.jsonl').open() as log:
        for event in map(json.loads, log):
            line = event.get('ray')
            if not isinstance(line, str) or not line.startswith('frame ') or ' shade-visible ' not in line:
                continue
            words = line.split()
            def value(key):
                return int(words[words.index(key)+1])
            scene, frame = value('scene-serial'), value('recorded-frame')
            if value('mapped'):
                installed[scene] = dict(level=value('shade-level'), local=value('shade-local'),
                                        wide=value('shade-wide'), copied=frame, lag=value('shade-lag'))
            if scene in installed:
                snapshots[scene, frame] = dict(visible=value('shade-visible'), **installed[scene])
    results = []
    for camera in cameras:
        end = camera['lastRecordedFrame']
        window = [snapshots.get((camera['sceneSerial'], n)) for n in range(end-149, end+1)]
        if not all(window):
            raise ValueError('Need 150 contiguous frames with RAY_LOG_SHADE_TILE and RAY_LOG_FRAMES')
        last = window[-1]
        stable = sum(all(s[key] == last[key] for key in ('visible', 'level', 'local', 'wide')) for s in window)
        results.append(dict(last, matched=stable, frame=end))
    return results


def revisit(trip, env, log):
    """Follow a generated source tile across retirement and regeneration."""
    from runtime.surface_regions import regenerated
    env['RAY_LOG_SHADE_TILE'] = '5,53156,24544'
    with trip.session(env, log, 'revisit', '--no-session', '--browse', '--with', 'biosphere',
                      gui=True, seed='5158'):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send('at p3')
        trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == 'p3')
        trip.send('go p3 orbit')
        trip.ready()
        trip.send('set exposure fixed 0.5\nray lens 24 6 0\nray hud off')
        start = '1-plates-sea0.5@10,-152,250,90,-65'
        with trip.film('shade-revisit'):
            first = hold(trip, 'inland', start, delay=6)
            middle = hold(trip, 'west', '1-plates-sea0.5@10,-152.07,450,90,-4', fly=True, delay=6)
            high = hold(trip, 'aloft', '1-plates-sea0.5@10,-152.07,44000,90,-80', fly=True)
            last = hold(trip, 'inland-return', start, fly=True, delay=6)
    original, away, back = (v['terrain']['surfaceStream'] for v in (first, middle, last))
    trip.check('Recover the same generated woodland after eviction',
               original['home'] == [5, 53156, 24544] and away['home'] != original['home']
               and original['renderResident'] and back['renderResident'] and regenerated(original, back)
               and first['address'] == last['address']
               and all(v['terrain']['primaryTowardWorld'] == first['terrain']['primaryTowardWorld']
                       and v['exposureStops'] == first['exposureStops'] for v in (middle, high, last)))
    sources = installed_sources(trip.folder, (first, middle, high, last))
    home, west, above, returned = sources
    wide = home['wide']
    trip.check('Track the woodland from standing geometry to grouped shadows and back',
               all(s['matched'] == 150 for s in sources)
               and all(s['visible'] == s['level'] == 0 and s['local'] and s['wide'] == wide
                       for s in (home, returned))
               and west['visible'] > 0 and not west['local'] and west['wide'] == wide
               and (not wide or west['level'] == west['visible'])
               and not above['local'] and not above['wide']
               and (not wide or 'RAY_LOCAL_SHADE_ONLY' not in env)
               and returned['copied'] > above['frame'], sources=sources)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--leg', choices=('stand', 'crowns', 'ridge', 'valley', 'revisit', 'ice', 'both'), default='both')
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(mode=0o700, parents=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', RAY_LOG_LAND='1', PYTHONDONTWRITEBYTECODE='1')
        legs = {'stand': stand, 'crowns': crowns, 'ridge': ridge, 'valley': valley, 'revisit': revisit, 'ice': ice}
        for name in (('stand', 'ridge') if args.leg == 'both' else (args.leg,)):
            trip = Trip(args.launcher.absolute(), folder, tmp, checks)
            legs[name](trip, env, log)
            timings(trip, name, prefix='shade-')
            if name == 'valley':
                timings(trip, name, prefix='sunlit-')


if __name__ == '__main__':
    main()
