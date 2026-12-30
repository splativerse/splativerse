"""Watch either twilight or a whole night from the discovered coast."""
import json
import math
from pathlib import Path
import time

from .installations import body_tools
from .epoch import vector
from .exploration import same_view, standing
from .home import placement, settled_surface
from .recovery import rendered


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _sunset(trip, env, report, *, sunrise_after=None):
    """Bracket a descending crossing, or the following sunrise, from the session graph."""
    with Path(trip.events.name).open() as events:
        rows = next(e['to'] for e in map(json.loads, events) if e.get('changed') == 'bodies')
    body = report['body']
    solar = next(row for row in rows if row['id'] == body)['sun-day']
    if solar['unit'] != 'hour' or not solar['value'] > 0:
        raise ValueError('A coast with a known solar day is required')
    day = 3600 * solar['value']
    _, tools = body_tools(Path(env.get('SPLATIVERSE_PARTS', trip.app.parent.parent)))
    data = b''.join(json.dumps(row).encode() + b'\n' for row in rows)
    camera = report['camera']
    position = camera['position']
    radius = math.hypot(*position)
    normal = [x / radius for x in position]

    def sample(seconds):
        offset = vector(tools, data, body, 'star', seconds)
        distance = math.hypot(*offset)
        sun = [x / distance for x in offset]
        return math.degrees(math.asin(min(1., max(-1., _dot(normal, sun))))), sun

    rising = sunrise_after is not None
    sign = -1 if rising else 1
    start = sunrise_after if rising else report['clock']['seconds']
    before = start
    height, _ = sample(before)
    for i in range(1, 25):
        after = start + day * i / 24
        following, _ = sample(after)
        if sign * height > 0 >= sign * following:
            break
        before, height = after, following
    else:
        event = 'sunrise' if rising else 'sunset'
        raise ValueError(f'No {event} over this coast during the next solar day')
    while after - before > 1:
        mid = (before + after) / 2
        if sign * sample(mid)[0] > 0:
            before = mid
        else:
            after = mid
    crossing = round(after)
    _, sun = sample(crossing)
    lat, lon = map(math.radians, (camera['latitudeDeg'], camera['longitudeDeg']))
    east = [math.cos(lon), 0, -math.sin(lon)]
    north = [-math.sin(lat) * math.sin(lon), math.cos(lat), -math.sin(lat) * math.cos(lon)]
    heading = math.degrees(math.atan2(_dot(sun, east), _dot(sun, north)))
    return normal, crossing, day, heading


def _sample(motion, initial, body, normal):
    stamp, view = motion['clock'], motion['applied']
    t = stamp['seconds']
    source, = motion['illumination'][body]
    light = view['terrain']
    sky, distant = view['farLights'], view['distant']
    spheres = source['previewSky']['spheres']
    patch = light['scatter']
    page = light.get('surfaceStream')
    original = initial['terrain'].get('surfaceStream')
    if original and not (page and page.get('renderResident') and not page['failures']
                         and all(page.get(k) == original[k] for k in ('home', 'digest', 'accepted', 'supplied'))):
        raise ValueError(f'Changed surface region at {t}')
    if not (not stamp['paused'] and stamp['scope'] == view['epochScope'] == 'primary-light-preview'
            and all(obj['epochSeconds'] == t for obj in (source, view, light, sky, distant))
            and view['sceneEpochSeconds'] == sky['sceneEpochSeconds'] == initial['epochSeconds']
            and view['sceneSerial'] == initial['sceneSerial'] and same_view(initial, view)
            and patch['id'] == initial['terrain']['scatter']['id']
            and (original or all(patch[k] == initial['terrain']['scatter'][k] for k in ('supplied', 'accepted')))
            and patch['submitted'] == patch['trees'] + patch['small'] + patch['sketched'] > 0
            and sky['submitted'] and len(sky['loadedFromWorld']) == 9
            and light['primaryEnabled'] and math.dist(source['toward'], light['primaryTowardWorld']) < 1e-5
            and len(spheres) == distant['count'] == len(distant['spheres']) > 0
            and all(all(a[k] == b[k] for k in ('id', 'center', 'radius'))
                    for a, b in zip(spheres, distant['spheres']))):
        raise ValueError(f'Inconsistent completed surface frame at {t}')
    return dict(seconds=t, frame=view['lastRecordedFrame'], speed=stamp['speed'], submitted=patch['submitted'],
                elevationDeg=math.degrees(math.asin(_dot(normal, source['toward']))),
                toward=light['primaryTowardWorld'], axes=sky['loadedFromWorld'],
                centers={s['id']: s['center'] for s in distant['spheres']})


def clock(trip, env, report):
    """Keep the shorter sunset and rewind leg for the combined orbital journey."""
    return _watch(trip, env, report, overnight=False)


def cycle(trip, env, report):
    """Watch sunset to sunrise, rewind dawn and replay the same applied instant."""
    return _watch(trip, env, report, overnight=True)


def _night_sky(trip, night):
    """Keep the default horizon shot and inspect higher sky with a long exposure."""
    trip.capture('night')
    # Preserve all available digits. The printable address rounds the pose.
    datum = night['address'].split('@')[0]
    here = f"{datum}@{night['latitudeDeg']},{night['longitudeDeg']},{night['heightM']},{night['headingDeg']}"
    try:
        trip.send(f'ray goto {here},68\nray exposure fixed 16')
        trip.settle()
        sky = rendered(trip)
        bright = trip.capture('night-sky')
        trip.check('Look up at night with a fixed exposure',
                   sky['epochSeconds'] == night['epochSeconds'] and sky['sceneSerial'] == night['sceneSerial']
                   and math.dist(sky['position'], night['position']) < .05 and abs(sky['pitchDeg'] - 68) < .1
                   and sky['exposureMode'] == 'fixed' and sky['exposureStops'] == 16,
                   brightPixelsInMiddle=bright, camera=sky)
    finally:
        trip.send(f"ray exposure {night['exposureMode']} {night['exposureStops']}\n"
                  f"ray goto {here},{night['pitchDeg']}")
        trip.settle()
    back = rendered(trip)
    trip.check('Restore the night horizon and original exposure',
               same_view(night, back) and all(night[k] == back[k] for k in
                   ('sceneSerial', 'epochSeconds', 'exposureMode', 'exposureStops')), camera=back)


def _watch(trip, env, report, *, overnight):
    pose, original = report['camera'], report['clock']
    body = report['body']
    patch = placement(trip, report)
    normal, sunset, day, heading = _sunset(trip, env, report)
    start, dusk = round(sunset - day / 40), round(sunset + day / 64)
    speed = max(1, round((dusk - start) / (6 if overnight else 10)))
    if overnight:
        _, sunrise, _, east = _sunset(trip, env, report, sunrise_after=sunset)
        midnight = (sunrise + sunset) / 2
        fast = max(speed, round((sunrise - sunset) / 14))

    def resolve(command):
        trip.send(command)
        trip.ready()
        trip.settle()
        trip.send('survey')
        survey = settled_surface(trip, trip.wait(lambda e: 'survey' in e, 60)['survey'])
        trip.check('Keep the observer and placement across ' + command,
                   survey['body'] == body and survey['system'] == report['system']
                   and standing(survey) and placement(trip, survey) == patch
                   and math.dist(pose['position'], survey['camera']['position']) < .05, survey=survey)
        return survey

    def face(current, bearing):
        angle = math.remainder(current['headingDeg'] - bearing, 360)
        trip.send(f'ray turn {angle:.9f}')
        trip.settle()

    def check_leg(label, leg, direction, rising):
        a, b = leg[0], leg[-1]
        sign = -1 if rising else 1
        trip.check(label + ' advances the light, angular catalogue and finite bodies together',
                   len(leg) >= 3 and sign * a['elevationDeg'] > 0 > sign * b['elevationDeg']
                   and all(direction * (j['seconds'] - i['seconds']) > 0 and j['frame'] > i['frame']
                           for i, j in zip(leg, leg[1:]))
                   and math.dist(a['toward'], b['toward']) > .01 and math.dist(a['axes'], b['axes']) > .01
                   and a['centers'].keys() == b['centers'].keys()
                   and all(center != b['centers'][k] for k, center in a['centers'].items()),
                   speed=b['speed'], samples=leg,
                   elapsedSeconds=b['wall'] - a['wall'], renderedFrames=b['frame'] - a['frame'])

    def advance(target, direction=1):
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            motion = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'], 30)['to']
            sample = _sample(motion, initial, body, normal)
            samples.append(dict(sample, wall=time.monotonic() - trip.start))
            if direction * (sample['seconds'] - target) >= 0:
                return sample
        raise TimeoutError('No confirmed horizon crossing before the clock deadline')

    def match(label, view, sample):
        trip.check(label,
                   view['epochSeconds'] == sample['seconds'] and 'epochScope' not in view
                   and math.dist(sample['toward'], view['terrain']['primaryTowardWorld']) < 1e-5
                   and sample['centers'] == {s['id']: s['center'] for s in view['distant']['spheres']}
                   and view['sceneSerial'] != initial['sceneSerial'] and same_view(view, initial),
                   sample=sample, camera=view)

    def pause():
        # The provider can finish one last frame before the pause takes effect.
        tail = trip.events.tell()
        resolve('clock pause')
        last = samples[-1]
        with Path(trip.events.name).open('rb') as log:
            log.seek(tail)
            while log.tell() < trip.events.tell():
                event = json.loads(log.readline())
                if event.get('changed') == 'motion' and 'applied' in event['to']:
                    last = _sample(event['to'], initial, body, normal)
        paused = rendered(trip)
        match('Resolve the last confirmed sky at pause', paused, last)
        return paused

    face(pose, heading)
    opening = resolve(f'clock set {start}')
    initial = rendered(trip)
    trip.check('Face the local sunset at an explicit, paused epoch',
               opening['clock'] == dict(seconds=start, paused=True, explicit=True)
               and initial['epochSeconds'] == start
               and abs(math.remainder(initial['headingDeg'] - heading, 360)) < 1
               and trip.capture('before-sunset') > 8, sunset=sunset, heading=heading, camera=initial)
    trip.send(f'clock speed {speed}\nclock play')
    samples = []
    advance(sunset)
    trip.capture('sunset')
    advance(dusk)
    trip.capture('dusk')

    if overnight:
        # Ray commands require a paused clock. Keep this orientation stable
        # until the middle of the night, then turn toward the rising star.
        trip.send(f'clock speed {fast}')
        advance(midnight)
        night = pause()
        check_leg('Sunset', samples, 1, rising=False)
        _night_sky(trip, night)
        face(night, east)
        initial = rendered(trip)
        trip.check('Face sunrise while the night sky is paused',
                   initial['epochSeconds'] == night['epochSeconds']
                   and _dot(normal, initial['terrain']['primaryTowardWorld']) < 0
                   and abs(math.remainder(initial['headingDeg'] - east, 360)) < 1,
                   sunrise=sunrise, heading=east, camera=initial)
        samples = []
        trip.send(f'clock speed {fast}\nclock play')
        advance(sunrise - day / 18)
        trip.send(f'clock speed {speed}')
        dawn = advance(sunrise)
        trip.capture('sunrise')
        trip.check('Keep the rising star within the camera field',
                   _dot(initial['forward'], dawn['toward']) > math.cos(math.radians(initial['verticalFovDeg']/2)),
                   sample=dawn)
        advance(sunrise + day / 64)

    trip.send(f'clock speed -{speed}')
    advance(sunrise - day / 64 if overnight else start, -1)
    paused = pause()
    trip.capture('rewound')
    peak = max(range(len(samples)), key=lambda i: samples[i]['seconds'])
    check_leg('Sunrise' if overnight else 'Sunset', samples[:peak + 1], 1, rising=overnight)
    check_leg('Rewind', samples[peak:], -1, rising=not overnight)
    trip.send('clock speed 1')
    if overnight:
        resolve(f"clock set {dawn['seconds']}")
        paused = rendered(trip)
        match('Replay the sunrise frame at its exact epoch', paused, dawn)
        trip.capture('sunrise-replay')
    face(paused, pose['headingDeg'])
    result = resolve(f"clock set {original['seconds']}" if original.get('explicit') else 'clock reset')
    trip.check('Restore the original paused coast and heading',
               result['clock'] == original and same_view(pose, result['camera'])
               and trip.capture('clock-restored') > 8, camera=result['camera'])
    return result
