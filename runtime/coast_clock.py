"""Watch sunset from the discovered coast, rewind and restore the paused observer."""
import json
import math
from pathlib import Path
import time

from .epoch import vector
from .exploration import same_view, standing
from .home import placement
from .recovery import rendered


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _sunset(trip, env, report):
    """Bracket the descending horizon crossing from the session's own generated graph."""
    with Path(trip.events.name).open() as events:
        rows = next(e['to'] for e in map(json.loads, events) if e.get('changed') == 'bodies')
    body = report['body']
    solar = next(row for row in rows if row['id'] == body)['sun-day']
    if solar['unit'] != 'hour' or not solar['value'] > 0:
        raise ValueError('A coast with a known solar day is required')
    day = 3600 * solar['value']
    tools = Path(env.get('SPLATIVERSE_PARTS', trip.app.parent.parent)) / 'bodies/build/bin'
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

    before = report['clock']['seconds']
    high, _ = sample(before)
    for i in range(1, 25):
        after = report['clock']['seconds'] + day * i / 24
        low, _ = sample(after)
        if high > 0 >= low:
            break
        before, high = after, low
    else:
        raise ValueError('No sunset over this coast during the next solar day')
    while after - before > 1:
        mid = (before + after) / 2
        if sample(mid)[0] > 0:
            before = mid
        else:
            after = mid
    sunset = round(after)
    _, sun = sample(sunset)
    lat, lon = map(math.radians, (camera['latitudeDeg'], camera['longitudeDeg']))
    east = [math.cos(lon), 0, -math.sin(lon)]
    north = [-math.sin(lat) * math.sin(lon), math.cos(lat), -math.sin(lat) * math.cos(lon)]
    heading = math.degrees(math.atan2(_dot(sun, east), _dot(sun, north)))
    return normal, sunset, day, heading


def _sample(motion, initial, body, normal):
    stamp, view = motion['clock'], motion['applied']
    t = stamp['seconds']
    source, = motion['illumination'][body]
    light = view['terrain']
    sky, distant = view['farLights'], view['distant']
    spheres = source['previewSky']['spheres']
    patch = light['scatter']
    if not (not stamp['paused'] and stamp['scope'] == view['epochScope'] == 'primary-light-preview'
            and all(obj['epochSeconds'] == t for obj in (source, view, light, sky, distant))
            and view['sceneEpochSeconds'] == sky['sceneEpochSeconds'] == initial['epochSeconds']
            and view['sceneSerial'] == initial['sceneSerial'] and same_view(initial, view)
            and all(patch[k] == initial['terrain']['scatter'][k] for k in ('id', 'supplied', 'accepted'))
            and patch['submitted'] == patch['trees'] + patch['small'] > 0
            and sky['submitted'] and len(sky['loadedFromWorld']) == 9
            and light['primaryEnabled'] and math.dist(source['toward'], light['primaryTowardWorld']) < 1e-5
            and len(spheres) == distant['count'] == len(distant['spheres']) > 0
            and all(all(a[k] == b[k] for k in ('id', 'center', 'radius'))
                    for a, b in zip(spheres, distant['spheres']))):
        raise ValueError(f'Inconsistent completed surface frame at {t}')
    return dict(seconds=t, frame=view['lastRecordedFrame'], submitted=patch['submitted'],
                elevationDeg=math.degrees(math.asin(_dot(normal, source['toward']))),
                toward=light['primaryTowardWorld'], axes=sky['loadedFromWorld'],
                centers=[s['center'] for s in distant['spheres']])


def clock(trip, env, report):
    """Run inside a settled home session and return its restored survey."""
    pose, original = report['camera'], report['clock']
    body = report['body']
    patch = placement(trip, report)
    normal, sunset, day, heading = _sunset(trip, env, report)
    start, stop = round(sunset - day / 40), round(sunset + day / 64)
    speed = max(1, round((stop - start) / 10))

    def resolve(command):
        trip.send(command)
        trip.ready()
        trip.settle()
        trip.send('survey')
        survey = trip.wait(lambda e: 'survey' in e, 60)['survey']
        trip.check('Keep the observer and patch across ' + command,
                   survey['body'] == body and survey['system'] == report['system']
                   and standing(survey) and placement(trip, survey) == patch
                   and math.dist(pose['position'], survey['camera']['position']) < .05, survey=survey)
        return survey

    angle = math.remainder(pose['headingDeg'] - heading, 360)
    trip.send(f'ray turn {angle:.9f}')
    trip.settle()
    opening = resolve(f'clock set {start}')
    initial = rendered(trip)
    trip.check('Face the local sunset at an explicit, paused epoch',
               opening['clock'] == dict(seconds=start, paused=True, explicit=True)
               and initial['epochSeconds'] == start
               and abs(math.remainder(initial['headingDeg'] - heading, 360)) < 1
               and trip.capture('before-sunset') > 8, sunset=sunset, heading=heading, camera=initial)
    trip.send(f'clock speed {speed}\nclock play')
    samples = []
    deadline = time.monotonic() + 75

    def advance(until):
        while time.monotonic() < deadline:
            motion = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'], 30)['to']
            sample = _sample(motion, initial, body, normal)
            samples.append(dict(sample, wall=time.monotonic() - trip.start))
            if until(samples[-1]['seconds']):
                return
        raise TimeoutError('No confirmed horizon crossing before the clock deadline')

    advance(lambda t: t >= sunset)
    trip.capture('sunset')
    advance(lambda t: t >= stop)
    trip.send(f'clock speed -{speed}')
    trip.capture('dusk')
    advance(lambda t: t <= start)
    # One request may still complete between the pause command and reload.
    tail = trip.events.tell()
    trip.send('clock pause')
    trip.ready()
    trip.settle()
    paused = rendered(trip)
    last = samples[-1]
    with Path(trip.events.name).open('rb') as log:
        log.seek(tail)
        while log.tell() < trip.events.tell():
            event = json.loads(log.readline())
            if event.get('changed') == 'motion' and 'applied' in event['to']:
                last = _sample(event['to'], initial, body, normal)

    trip.capture('rewound')
    peak = max(range(len(samples)), key=lambda i: samples[i]['seconds'])
    for label, leg, direction in [('Sunset', samples[:peak + 1], 1), ('Rewind', samples[peak:], -1)]:
        a, b = leg[0], leg[-1]
        trip.check(label + ' advances the light, angular catalogue and finite bodies together',
                   len(leg) >= 3 and direction * a['elevationDeg'] > 0 > direction * b['elevationDeg']
                   and all(direction * (j['seconds'] - i['seconds']) > 0 and j['frame'] > i['frame']
                           for i, j in zip(leg, leg[1:]))
                   and math.dist(a['toward'], b['toward']) > .01 and math.dist(a['axes'], b['axes']) > .01
                   and all(x != y for x, y in zip(a['centers'], b['centers'])),
                   speed=direction * speed, samples=leg,
                   elapsedSeconds=b['wall'] - a['wall'], renderedFrames=b['frame'] - a['frame'])
    trip.check('Resolve the last confirmed sky at pause',
               paused['epochSeconds'] == last['seconds'] and 'epochScope' not in paused
               and math.dist(last['toward'], paused['terrain']['primaryTowardWorld']) < 1e-5
               and placement(trip, paused) == patch
               and paused['sceneSerial'] != initial['sceneSerial'] and same_view(paused, initial), camera=paused)
    trip.send(f'clock speed 1\nray turn {-angle:.9f}')
    trip.settle()
    result = resolve(f"clock set {original['seconds']}" if original.get('explicit') else 'clock reset')
    trip.check('Restore the original paused coast and heading',
               result['clock'] == original and same_view(pose, result['camera'])
               and trip.capture('clock-restored') > 8, camera=result['camera'])
    return result
