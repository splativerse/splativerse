"""Compare body-scale phase with applied terrain and a local wave experiment."""
import json
import math
import os
from pathlib import Path
import subprocess as sp
import time

from .installations import body_tools
from .control import control_launcher
from .discovery import provider
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def choose(catalogs):
    """Require a fully frozen ocean and a coast with a resolved material."""
    found = {}
    for seed, (rows, offers) in catalogs.items():
        for row in rows:
            if row.get('ground', {}).get('value') != 'yes':
                continue
            names = offers.get(row['id'], {}).get('places', [])
            phase = row.get('sea-phase', {}).get('value')
            share = row.get('sea', {}).get('value')
            if phase == 'solid' and share == 1 and 'surface' in names and 'coast' not in names:
                found.setdefault('ice', (seed, row, 'surface'))
            if phase == 'liquid' and isinstance(share, (int, float)) and 0 < share < 1 and 'coast' in names:
                if all(row.get(key, {}).get('value') for key in ('sea-density', 'sea-index', 'sea-tension')):
                    found.setdefault('liquid', (seed, row, 'coast'))
    if not all(k in found for k in ('ice', 'liquid')):
        raise ValueError('Need a complete frozen sea and a liquid coast. Check the recorded offers or change --seeds.')
    return found


def matte_control(trip, renderer, env, log, seed, body, place):
    """Repeat the selected view with only the solid-interface capability withheld."""
    forms = (trip.folder / 'forms.txt').read_text()
    control = control_launcher(trip.tmp, renderer, forms, 'planet', 'solid-facets')
    with trip.session(env, log, 'matte', '--no-session', '--browse', '--ray', control, gui=True, seed=seed):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        name = body['id']
        trip.send(f'set exposure fixed 2\nat {name}\ngo {name} {place}')
        trip.ready()
        time.sleep(1)
        camera = rendered(trip)
        trip.capture('matte')
        return camera


def ice_comparison(trip, control, camera, terrain, facts, point):
    from PIL import Image, ImageChops, ImageStat

    facets = terrain['solidFacets']
    pairs = {'refractiveIndex': 'sea-index', 'rmsSlope': 'sea-rms-slope'}
    trip.check('Apply solid optics without enabling liquid dynamics',
               same_view(control, camera) and control['exposureMode'] == camera['exposureMode']
               and control['exposureStops'] == camera['exposureStops']
               and 'solidFacets' not in control['terrain'] and facets == camera['terrain']['solidFacets']
               and 'seaWind' not in camera['terrain']
               and all(math.isclose(facets[key], facts[k]['value'], rel_tol=1e-5)
                       and point['bodies.' + k]['value'] == facts[k]['value'] for key, k in pairs.items()),
               control=control, applied=facets)
    with Image.open(trip.folder / 'matte.png') as matte, Image.open(trip.folder / 'solid.png') as solid:
        w, h = solid.size
        area = (w//4, 2*h//3, 3*w//4, 9*h//10)
        change = ImageChops.difference(matte.crop(area).convert('L'), solid.crop(area).convert('L'))
        trip.check('Measure the reflected light in the frozen foreground',
                   change.getextrema()[1] > 0, peak=change.getextrema()[1], mean=ImageStat.Stat(change).mean[0])


def visit(trip, regions, seed, body, place, control=None):
    name = body['id']
    phase = body['sea-phase']['value']
    frozen = phase == 'solid'
    system = (trip.folder / f'{seed}-system.jsonl').read_bytes()
    chart = json.loads(sp.check_output([regions, name], input=system, timeout=30))
    (trip.folder / f'{phase}-map.json').write_text(json.dumps(chart))
    facts = chart['standpoint']['facts']
    keys = ('sea', 'sea-phase', 'sea-density', 'sea-index', 'sea-tension', 'gravity')
    if frozen:
        keys += ('sea-rms-slope',)
    trip.check(f'{seed}/{name} · Standpoint describes the same sea',
               all(facts[k] == body[k] for k in keys) and
               (not frozen or (not chart['coasts']['fine'] and len(chart['classes']) == 1
                               and chart['classes'][0].get('phase') == 'solid')), facts=facts)
    seen = {}

    def snapshot(event):
        if event.get('changed') in ('seed', 'bodies', 'worlds'):
            seen[event['changed']] = event['to']
        return event.get('changed') == 'startup' and event['to'] == {}

    trip.wait(snapshot, 45)
    trip.check('Match Navigator selection options to the provider',
               seen['seed'] == str(seed) and body in seen['bodies'] and place in seen['worlds'][name]
               and ('coast' in seen['worlds'][name]) != frozen, places=seen['worlds'][name])
    if frozen:
        trip.send('set exposure fixed 2')
    trip.send(f'at {name}')
    trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == name)
    time.sleep(1)
    trip.send(f'go {name} {place}')
    trip.ready()
    time.sleep(1)
    camera = rendered(trip)
    trip.capture(phase)
    trip.send('survey')
    report = trip.wait(lambda e: 'survey' in e)['survey']
    terrain = report['terrain']
    applied = camera['terrain']
    pairs = {'gravityMps2': 'gravity'}
    if not frozen:
        pairs.update(densityKgM3='sea-density', tensionNPerM='sea-tension', refractiveIndex='sea-index')
    trip.check('Compare provider values, survey and rendered frame',
               report['body'] == name and report['camera']['address'] == camera['address']
               and all(report['properties'][k] == facts[k] for k in keys)
               and terrain['frozenSea'] == applied['frozenSea'] == frozen
               and all(math.isclose(terrain[key], facts[prop]['value'], rel_tol=1e-5)
                       and terrain[key] == applied[key] for key, prop in pairs.items())
               and (not frozen or (terrain['fullSea'] and terrain['seaFraction'] == 1
                                   and report['reliefM'] == 0
                                   and terrain['center']['waves']['status'] == 'frozen'
                                   and 'heightM' not in terrain['center']['waves'])), survey=report, rendered=camera)
    command = f"site {name} {camera['latitudeDeg']:.7f} {camera['longitudeDeg']:.7f}"
    trip.send(command)
    site = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']['details']['site']
    point, = site['sample']['targets']
    coverage = point['bodies.sea-covered']
    trip.check('Inspect the same coordinates without steering Ray',
               site['body'] == report['body'] and site['system'] == report['system']
               and site['host'] == report['hostId'] and site['clock'] == report['clock']
               and abs(site['frame']['latitude'] - camera['latitudeDeg']) < 1e-6
               and abs(site['frame']['longitude'] - camera['longitudeDeg']) < 1e-6
               and site['sample']['seconds'] == report['clock']['seconds']
               and (coverage.get('value') == 1 and point['bodies.sea-phase']['value'] == 'solid'
                    if frozen else coverage.get('value') is None and 'shoreline' in coverage.get('none', ''))
               and rendered(trip)['address'] == camera['address'], site=site)
    if frozen:
        ice_comparison(trip, control, camera, terrain, facts, point)
        trip.send('tool wind-fetch 9 65')
        try:
            trip.wait(lambda e: e.get('entry', {}).get('done') and
                      e['entry'].get('command') == 'tool wind-fetch 9 65')
        except ValueError as reason:
            if 'rendered sea is frozen' not in str(reason):
                raise
            trip.check('Decline the open-water calculation on ice', True, refusal=str(reason))
            return
        raise ValueError('Expected a frozen sea refusal')
    terrain_point = site['sample'].get('shoreline', {})
    trip.check('Compare independent point and rendered terrain at the same filter',
               terrain_point.get('terrain') == camera['address'].split('@')[0]
               and terrain_point['cellM'] == terrain['cellM']
               and terrain_point['referenceRadiusM'] == terrain['referenceRadiusM']
               and terrain_point['seconds'] == report['clock']['seconds']
               and terrain_point['seaFraction'] == applied['seaFraction']
               and all(abs(terrain_point[key] - terrain['center'][key]) < .02
                       for key in ('groundM', 'depthM')),
               projected=terrain_point, center=terrain['center'])
    trip.send(command + ' within 100 filter 2')
    area = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']['details']['site']
    sample = area['sample']
    target, = sample['targets']
    share = target['ray.terrain.wet-share']
    points = sample['shoreline']['points']
    trip.check('Match the five survey points without moving the observer',
               sample['radius'] == terrain['radiusM'] == 100
               and sample['resolutionM'] == terrain['cellM'] == 2
               and all(sample[k] == site['sample'][k] and sample[k] is not None
                       for k in ('reality', 'revision', 'seconds'))
               and target['bodies.sea-covered']['status'] == 'unsupported'
               and share['status'] == 'available' and share['uncertainty'] is None
               and [p['name'] for p in points] == ['center', 'east', 'west', 'north', 'south']
               and share['value'] == sum(p['seaCovered'] for p in points) / 5
               and all(abs(p[k] - terrain[p['name']][k]) < .02
                       for p in points for k in ('groundM', 'depthM'))
               and rendered(trip)['address'] == camera['address'], site=area)
    trip.send('tool site-report')
    entry = trip.wait(lambda e: e.get('entry', {}).get('command') == 'tool site-report'
                      and e['entry'].get('done'))['entry']
    details = entry['details']
    page, = details['reports']
    trip.check('Keep the selected footprint and recorded epoch in the exported observation',
               json.loads(Path(details['data']).read_text()) == area
               and 'ray.terrain.wet-share' in Path(page).read_text()
               and rendered(trip)['address'] == camera['address'], report=page)
    command = 'tool wind-fetch 9 65 0'
    trip.send(command)
    event = trip.wait(lambda e: e.get('entry', {}).get('command') == command
                      and e['entry'].get('done'), 55)
    details = event['entry']['details']
    windy, calm = details['results']
    probe = windy['probe']
    trip.check('Compare wind and calm at the same sampled water point',
               details['inputs']['body'] == name and details['inputs']['address'] == camera['address']
               and details['inputs']['host'] == site['host'] and details['inputs']['clock'] == site['clock']
               and all(math.isclose(v, applied[key], rel_tol=1e-6) for key, v in windy['model'].items())
               and windy['model'] == calm['model']
               and all(probe[k] == calm['probe'][k] for k in ('eastM', 'northM', 'fetchM'))
               and probe['heightRmsM'] > 0 == calm['probe']['heightRmsM']
               and all(Path(path).is_file() for path in details['reports']),
               windy=probe, calm=calm['probe'], inputs=details['inputs'], file=details['data'])

    exposed, still = windy['contrast'], calm['contrast']
    fields = ('eastM', 'northM', 'directFetchM', 'fetchM')
    trip.check('Compare one sheltered and one exposed reach on the same chart',
               exposed['status'] == still['status'] == 'available'
               and all(exposed[key][k] == still[key][k]
                       for key in ('open', 'sheltered') for k in fields)
               and all(not exposed[key]['edge'] and not exposed[key]['directEdge']
                       and still[key]['heightRmsM'] == 0 for key in ('open', 'sheltered'))
               and all(exposed['open'][k] >= 2 * exposed['sheltered'][k]
                       for k in ('directFetchM', 'fetchM'))
               and exposed['open']['heightRmsM'] > exposed['sheltered']['heightRmsM'] > 0,
               windy=exposed, calm=still)
    apply_wind(trip, name, details)


def apply_wind(trip, name, study):
    """Replay a diagnostic as a stated observation, keeping its original chart."""
    source = study['inputs']
    lat, lon = map(float, source['address'].split('@')[1].split(',')[:2])
    point = study['results'][0]['probe']
    fields = {'wind-latitude': lat, 'wind-longitude': lon, 'wind-east': point['eastM'],
              'wind-north': point['northM'], 'wind-toward': source['towardDeg']}
    for field, value in fields.items():
        command = f'state {name}.{field} {value}'
        trip.send(command)
        trip.wait(lambda e: e.get('entry', {}).get('command') == command and e['entry'].get('done'), 30)
    for result in study['results']:
        speed = fields['wind-speed'] = result['speedMps']
        trip.send(f'state {name}.wind-speed {speed}')
        trip.ready()
        # Keep the coarse opening frames on video before comparing the settled reflections.
        time.sleep(2)
        frame = rendered(trip)
        sea = frame['terrain']
        anchor = sea.get('seaWind', {})
        trip.send('survey')
        report = trip.wait(lambda e: 'survey' in e)['survey']
        trip.capture('wind-' + str(speed))
        target = result['probe']
        trip.check(f'Compare the applied {speed} m/s spectrum with the independent study',
                   report['body'] == name and report['clock'] == source['clock']
                   and frame['address'] == source['address']
                   and all(report['windObservation'][k]['value'] == v for k, v in fields.items())
                   and anchor.get('status') == 'applied' and anchor['speedMps'] == speed
                   and anchor['latitudeDeg'] == lat and anchor['longitudeDeg'] == lon
                   and anchor['towardDeg'] == source['towardDeg']
                   and all(anchor[k] == target[k] for k in ('eastM', 'northM', 'directFetchM', 'edge', 'directEdge'))
                   and sea['waveClock'] == 'track' and sea['waveTimeSeconds'] == source['clock']['seconds']
                   and not sea['windDefaulted'] and math.isclose(sea['windSpeedMps'], speed, rel_tol=1e-6)
                   and all(math.isclose(sea[k], target[k], rel_tol=1e-5) and report['terrain'][k] == sea[k]
                           for k in study['waveColumns']), survey=report, rendered=frame, expected=target)

    immersion(trip, name, frame, study['results'][0]['speedMps'])


def immersion(trip, name, frame, speed):
    """Measure a dropped ball on the same water body without guessing its density."""
    anchor = frame['terrain']['seaWind']
    lat, lon = anchor['anchorLatitudeDeg'], anchor['anchorLongitudeDeg']

    def sample_water():
        trip.send(f'site {name} {lat:.9f} {lon:.9f}')
        entry = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']
        return entry['details']['site']['sample']['shoreline']

    water = sample_water()
    trip.check('Locate the water independently before moving the observer',
               water['seaCovered'] and water['depthM'] > 1 and water['terrain'] == frame['address'].split('@')[0]
               and rendered(trip)['address'] == frame['address'], point=water)
    address = f"{water['terrain']}@{lat:.9f},{lon:.9f},{water['seaLevelM'] + 2.2:.4f},90,-16"
    trip.send('ray goto ' + address)
    time.sleep(1.5)
    report = floating_hull(trip, water, windy=False)
    terrain = report['terrain']
    calm = terrain['center']['waves']
    values = ('heightM', 'slopeEast', 'slopeNorth')
    trip.check('Resolve zero wave height and slope in calm water',
               calm['status'] == 'available' and calm['clock'] == 'track'
               and calm['seconds'] == report['clock']['seconds']
               and all(calm[k] == 0 for k in values), waves=calm)
    for command, clock in [(f'state {name}.wind-speed {speed}', 'track'), ('clock set -12.5', 'epoch')]:
        trip.send(command)
        trip.ready()
        time.sleep(1.5)
        trip.send('survey')
        report = trip.wait(lambda e: 'survey' in e)['survey']
        sea = report['terrain']
        waves = sea['center']['waves']
        trip.capture('wave-' + clock)
        trip.check(f'Measure the submitted waves at the same water point on the {clock} clock',
                   report['body'] == name and sea['seaWind']['speedMps'] == speed
                   and abs(report['camera']['latitudeDeg'] - lat) < 1e-6
                   and abs(report['camera']['longitudeDeg'] - lon) < 1e-6
                   and waves['status'] == 'available' and waves['count'] > 0
                   and waves['clock'] == clock and waves['seconds'] == report['clock']['seconds']
                   and (clock != 'epoch' or waves['seconds'] == -12.5)
                   and all(math.isfinite(waves[k]) for k in values)
                   and math.hypot(waves['slopeEast'], waves['slopeNorth']) > 0, survey=report)

    # The epoch change loads a fresh scene. Recheck the water datum there
    # before measuring a second hull at the held, windy phase.
    held = sample_water()
    trip.check('Match the sea datum at the held epoch',
               held['seconds'] == -12.5 and held['seaCovered'] and held['depthM'] > 1
               and all(held[k] == water[k] for k in ('terrain', 'body', 'referenceRadiusM', 'seaLevelM')),
               point=held)
    floating_hull(trip, held, windy=True)


def sphere_immersion(ball):
    """Volume of the spherical cap below the measured water plane, as a fraction."""
    plane = ball['waves']
    r = (3 * ball['volumeM3'] / (4 * math.pi)) ** (1 / 3)
    delta = [c - w for c, w in zip(plane['hullCenterWorld'], plane['atWorld'], strict=True)]
    height = r - sum(d * n for d, n in zip(delta, plane['normalWorld'], strict=True))
    h = min(2 * r, max(0., height))
    return math.pi * h * h * (r - h / 3) / ball['volumeM3']


def floating_hull(trip, water, *, windy):
    """Read the actual hull plane independently of the point under the camera."""
    trip.send('ray drop ball')
    # The first dynamic object may have to wait for a background shader.
    timeline, report = [], None
    suffix = '-epoch' if windy else ''
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        time.sleep(1)
        trip.send('survey')
        report = trip.wait(lambda e: 'survey' in e)['survey']
        terrain = report['terrain']
        bodies = terrain.get('dynamics', {}).get('bodies', [])
        if bodies:
            ball, = bodies
            timeline.append(ball)
            if len(timeline) == 1:
                trip.capture('immersion' + suffix)
            if ball['rests'] or ball['ageSeconds'] > 12:
                break
    trip.capture('floating' + suffix)
    label = 'windy epoch' if windy else 'calm sea'
    # The drop has forward velocity. Even a held wave packet presents a moving
    # hull with different slopes. Mass balance is a still-water equilibrium test.
    errors = [abs(sphere_immersion(b) - b['submergedFraction']) for b in timeline
              if b.get('submergedFraction') is not None and b['waves'].get('status') == 'available']
    trip.check(f'Compare displaced volume with the measured spherical cap in the {label}',
               bool(errors) and len(errors) == len(timeline) and max(errors) < .001
               and ball['kind'] == 'ball' and (ball['rests'] or ball['ageSeconds'] > 12)
               and any(0 < b['submergedFraction'] < 1 for b in timeline)
               and terrain['center']['depthM'] > 1,
               timeline=timeline, survey=report, fractionErrors=errors)
    if not windy:
        trip.check('Balance calm-water displacement against hull mass',
                   abs(ball['submergedFraction'] - ball['massKg'] /
                       (ball['volumeM3'] * terrain['densityKgM3'])) < .035, ball=ball)
    plane = ball.get('waves', {})
    trip.check(f'Identify the immersion plane in the {label}',
               plane.get('status') == 'available' and plane['method'] == 'resolved-sea-modes/1'
               and plane['clock'] == ('epoch' if windy else 'track')
               and plane['seconds'] == water['seconds'] == report['clock']['seconds']
               and report['body'] == water['body']
               and report['camera']['address'].split('@')[0] == water['terrain']
               and terrain['referenceRadiusM'] == water['referenceRadiusM']
               and terrain['densityKgM3'] == plane['densityKgM3']
               and (terrain['windSpeedMps'] > 0 if windy else terrain['windSpeedMps'] == 0)
               and all(len(plane[k]) == 3 and all(map(math.isfinite, plane[k]))
                       for k in ('atWorld', 'normalWorld', 'slopeWorld'))
               and math.hypot(*plane['atWorld']) > 0,
               plane=plane, point=water)

    radius = math.hypot(*plane['atWorld'])
    up = [v / radius for v in plane['atWorld']]
    slope = plane['slopeWorld']
    normal = [u - s for u, s in zip(up, slope)]
    magnitude = math.hypot(*normal)
    expected = [v / magnitude for v in normal] if magnitude else None
    # A Gaussian matching the per-axis variance of the equivalent disk.
    sigma = .5 * (3 * ball['volumeM3'] / (4 * math.pi)) ** (1 / 3)
    height = radius - terrain['referenceRadiusM'] - water['seaLevelM']
    trip.check(f'Resolve the filtered displacement and tilt in the {label}',
               math.isclose(plane['sigmaM'], sigma, rel_tol=1e-6)
               and abs(plane['heightM'] - height) < 1e-5
               and abs(sum(u * s for u, s in zip(up, slope))) < 1e-6
               and expected is not None and math.dist(expected, plane['normalWorld']) < 1e-7
               and (math.hypot(*slope) > 0 if windy else math.hypot(*slope) == plane['heightM'] == 0),
               expectedSigmaM=sigma, observedHeightM=height, expectedNormalWorld=expected,
               displacedKg=ball['volumeM3'] * ball['submergedFraction'] * plane['densityKgM3'], ball=ball)
    return report


def shoreline(app, folder, tmp, seeds):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    cases = choose(provider(parts, folder, seeds))
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        for label, (seed, body, place) in cases.items():
            control = None
            if label == 'ice':
                renderer = Path(os.environ.get('RAY', parts / 'ray/build/ray')).resolve()
                control = matte_control(trip, renderer, env, log, seed, body, place)
            with trip.session(env, log, label, '--no-session', '--browse', gui=True, seed=seed,
                              expected_refusal='rendered sea is frozen' if label == 'ice' else None):
                visit(trip, body_tools(parts)[1] / 'regions', seed, body, place, control)
