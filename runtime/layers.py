"""Check two stated ice scenarios through the session, renderer and live clock."""
import json
import math
import time
from collections import defaultdict

from .attachment import frame_mode
from .clock_metrics import _frame, _stats
from .exploration import Trip
from .program_capture import recording_display
from .recovery import rendered


def column(trip, name, direction=None):
    suffix = '' if direction is None else ' %.10f %.10f' % direction
    trip.send(f'site {name} column' + suffix)
    event = trip.wait(lambda e: 'column' in e.get('entry', {}).get('details', {}))
    return event['entry']['details']['column']


def sphere(view, name):
    return next(item for item in view['distant']['spheres'] if item['id'] == name)


def matches_span(layer, fact):
    # Older engines load the provider's uniform fallback. A profiled
    # layer must match both the new boundaries and all four shares.
    expected = fact
    if 'fractions' in layer:
        expected = fact.get('profile')
        if not expected or len(layer['fractions']) != 4 or len(expected['fractions']) != 4:
            return False
        if not all(math.isclose(a, b, abs_tol=1e-12) for a, b in
                   zip(layer['fractions'], expected['fractions'], strict=True)):
            return False
    return (layer.get('thicknessRatio') == expected.get('thicknessRatio')
            and math.isclose(layer['radiusRatio'], expected['radiusRatio']))


def compare(trip, name, label):
    point = column(trip, name)
    fact = point['fields']['bodies.column-ice-sheet']
    time.sleep(.6)
    camera = rendered(trip)
    loaded = sphere(camera, name).get('sheet', {})
    fine = loaded.get('detail', {})
    trip.check('Match the provider field to the renderer at ' + label,
               point['frame'] == name and point['seconds'] == camera['epochSeconds']
               and fact['status'] == 'available' and loaded.get('status') == 'loaded'
               and loaded['rgbaSha256'] == fact['rgbaSha256']
               and matches_span(loaded, fact)
               and fine == (dict(fact['detail'], status='loaded') if 'detail' in fact else {})
               and math.isclose(loaded['depth'], fact['value'], rel_tol=1e-6)
               and all(math.isclose(loaded[k], fact[k], rel_tol=1e-6, abs_tol=1e-12)
                       for k in ('driftRadPerSec', 'phaseRad')),
               column=point, camera=camera)
    trip.capture(label)
    return camera, fact


def open_control(trip, name, place, carrier, amount, *, particles=False, exposure=-1):
    trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
    trip.send(f'set exposure fixed {exposure}\nclock set 0')
    unsupported = column(trip, name)['fields']['bodies.column-ice-sheet']
    trip.check(name + ' starts without a supplied column', unsupported['status'] == 'unknown', field=unsupported)
    settings = [*carrier, 'temperature-min 240 K', 'temperature-max 250 K', 'dry-exponent 0.28',
                f'water-fraction-min {amount}', f'water-fraction-max {2*amount}',
                'east-wind 150 m/s', 'ice-retained 0' if particles else 'ice-extinction 0 m2/kg']
    trip.send('\n'.join(f'state {name}.level-{v}' for v in settings))
    trip.send(f'at {name}\ngo {name} {place}')
    trip.ready()


def exercise(trip, name, place, carrier, amount, opacity, subdivide=None):
    open_control(trip, name, place, carrier, amount, particles=subdivide is not None)
    # Use the same optical framing and fixed exposure for both images.
    # The ringed body's default scene leaves room for the entire ring.
    lens = 54 if place == 'orbit' else 23
    trip.send(f'ray lens {lens} 25 0')
    time.sleep(.6)
    control = rendered(trip)
    clear = column(trip, name)['fields']['bodies.column-ice-sheet']
    trip.check(name + ' omits a transparent layer', clear['value'] == 0 and 'sheet' not in sphere(control,name),
               camera=control, field=clear)
    trip.capture(name+'-clear')
    if subdivide is not None:
        first, field = subdivide(trip, name, lens)
    else:
        trip.send(f'state {name}.level-ice-extinction {opacity} m2/kg')
        trip.ready()
        trip.send(f'ray lens {lens} 25 0')
        first, field = compare(trip, name, name+'-before')
    frame_mode(trip, name, 'focus')
    trip.check(name + ' preserves the camera and base picture',
               control['exposureMode'] == first['exposureMode'] == 'fixed'
               and control['exposureStops'] == first['exposureStops']
               and control['focalLengthMm'] == first['focalLengthMm']
               and math.dist(control['position'],first['position']) < .01
               and math.dist(control['forward'],first['forward']) < 1e-6
               and sphere(first,name)['picture'] == sphere(control,name)['picture'])
    steps = []
    with trip.film('ice-' + name):
        trip.send('clock speed 3600\nclock play')
        for _ in range(12):
            motion = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])['to']
            view = motion['applied']
            sheet = sphere(view, name)['sheet']
            steps.append((view['epochSeconds'], view['sceneSerial'], sheet['phaseRad'], sheet['rgbaSha256']))
    trip.send('clock pause')
    trip.ready()
    trip.check(name + ' advects the same sheet during live playback',
               all(math.isclose(phase, math.remainder(t*field['driftRadPerSec'], math.tau), rel_tol=1e-6)
                   and digest == field['rgbaSha256'] and serial == steps[0][1] for t,serial,phase,digest in steps)
               and all(a[0] < b[0] for a,b in zip(steps, steps[1:])), samples=steps)
    trip.send('clock set 86400')
    trip.ready()
    _, later = compare(trip, name, name+'-day')
    trip.send('clock set 0')
    trip.ready()
    back, restored = compare(trip, name, name+'-rewound')
    from PIL import Image, ImageChops, ImageStat

    def image(suffix):
        with Image.open(trip.folder / (name+'-'+suffix+'.png')) as src:
            w, h = src.size
            return src.crop((w//2-h//4, h//4, w//2+h//4, 3*h//4)).convert('RGB')

    def delta(suffix):
        return sum(ImageStat.Stat(ImageChops.difference(image(suffix), image('before'))).mean)/3

    if subdivide is not None:
        difference = delta('coarse')
        trip.check(name + ' shows a visible change from smaller particles', difference > 1,
                   meanAbsoluteDifference=difference)
    changed, residual = delta('clear'), delta('rewound')
    trip.check(name + ' has visible contrast and returns to the same image',
               changed > 2 and residual < 1, meanAbsoluteDifference=changed, afterRewind=residual)
    trip.check(name + ' restores the original optical field after reversal',
               later['rgbaSha256'] == field['rgbaSha256'] and later['probe'] != field['probe']
               and restored == field and sphere(first, name)['picture'] == sphere(back, name)['picture'],
               before=field['probe'], later=later['probe'], restored=restored['probe'])


def timings(trip, name, *, prefix="ice-"):
    frames = defaultdict(lambda: defaultdict(dict))
    # Playback suppresses high-frequency text in the terminal. The structured
    # session log retains each handoff, including delayed GPU measurements.
    with (trip.folder / (name+'.jsonl')).open() as log:
        for event in map(json.loads, log):
            line = event.get('ray')
            if isinstance(line, str) and line.startswith('frame '):
                _frame(frames, line)
    path, = trip.folder.glob(prefix+name+'-*.jsonl')
    seen = set()
    views = []
    with path.open() as clip:
        for view in map(json.loads, clip):
            views.append(view)
            seen.add((view['sceneSerial'],view['lastRecordedFrame']))
    records = [frames[s][f] for s,f in seen]
    trip.check(name + ' pairs each distinct recorded frame with GPU timing',
               len(views) > 10 and all('gpuMs' in r and 'intervalMs' in r for r in records),
               rows=len(views), distinct=len(seen),
               intervalMs=_stats([r['intervalMs'] for r in records if 'intervalMs' in r]),
               gpuMs=_stats([r['gpuMs'] for r in records if 'gpuMs' in r]))
    return views


GIANT = (5775, 'p5', 'orbit', ['pressure 100000 Pa', 'radius 65650000 m', 'molar-mass 2.3 g/mol'], .0001, 6)


def layers(app, folder, tmp):
    cases = [GIANT, (276, 'p1', 'globe', ['molar-mass 28 g/mol'], .001, 200)]
    run_layers(app, folder, tmp, cases)


def run_layers(app, folder, tmp, cases, subdivide=None):
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        trip = Trip(app, folder, tmp, checks)
        for seed, name, *settings in cases:
            with trip.session(env, log, name, '--browse', '--no-session', gui=True, seed=seed):
                exercise(trip, name, *settings, subdivide=subdivide)
            timings(trip, name)
