"""Place a solid reference sample on a liquid sea and measure its displacement."""
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess as sp
import time

from .installations import body_tools
from .discovery import provider
from .exploration import Trip
from .program_capture import recording_display
from .recovery import rendered


def choose(catalogs):
    for seed, (rows, offers) in catalogs.items():
        for row in rows:
            if (row.get('sea', {}).get('value') == 1 and row.get('sea-phase', {}).get('value') == 'liquid'
                    and 'surface' in offers.get(row['id'], {}).get('places', [])):
                liquid, solid = (row.get(k, {}) for k in ('sea-density', 'sea-solid-density'))
                if (liquid.get('unit') == solid.get('unit') == 'kg/m3'
                        and 10 <= (solid.get('value') or 0) < (liquid.get('value') or 0) <= 30000):
                    return seed, row
    raise ValueError('Need a complete liquid sea with a lighter solid reference. Try other --seeds.')


def assembly(root, seed, name, terrain, density):
    """Use the same surveyed assembly contract as the meadow. Never edit installed resources."""
    if not re.fullmatch(r'[a-zA-Z0-9_.-]+', terrain):
        raise ValueError('Invalid terrain identifier for a placement')
    assets = root / 'assemblies'
    placements = root / 'placements' / str(seed)
    assets.mkdir(parents=True)
    placements.mkdir(parents=True)
    asset = 'assemblies/specimen'
    catalog = {asset: dict(file='specimen.inc', eye=[0, 1.55, 1.6], target=[0, -.24, 0], focalLength=46)}
    (assets / 'catalog.json').write_text(json.dumps(catalog))
    (assets / 'specimen.inc').write_text(f"""(material sample-face (type diffuse) (rgb .72 .83 .9))
(local-solid specimen (box (half .3 .06 .3)) (density {density}) (at $anchor-x $anchor-y $anchor-z) sample-face)
""")
    node = dict(id='specimen', kind='scene', parent=name, asset=asset, latitude=0, longitude=0, height=.25)
    (placements / (terrain + '.jsonl')).write_text(json.dumps(node) + '\n')


def balance(trip, name, facts, datum):
    history = []
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        trip.send('survey')
        report = trip.wait(lambda e: 'survey' in e)['survey']
        water = report['terrain']
        for item in water.get('dynamics', {}).get('bodies', []):
            if item.get('solidId') == 'specimen':
                history.append(item)
        if history and history[-1]['ageSeconds'] >= 16:
            break
        time.sleep(.35)
    if not history:
        raise ValueError('Ray did not report the placed solid')
    trip.capture('floating')
    camera = rendered(trip)
    hull = history[-1]
    applied = camera['terrain']
    rho = facts['sea-density']['value']
    solid = facts['sea-solid-density']['value']
    volume = 8 * math.prod(hull['halfM'])
    radius = datum['referenceRadiusM']
    trip.check('Use the physical ocean radius for the camera, atmosphere and hull',
               datum['radiusExplicit'] and datum['continuousSea']
               and report['properties']['radius']['unit'] == 'earth'
               and abs(report['properties']['radius']['value'] * 6371000 - radius) <= .5
               and applied['radiusExplicit'] and applied['referenceRadiusM'] == water['referenceRadiusM'] == radius
               and ('gas' not in applied or applied['gas']['referenceRadiusM'] == radius)
               and abs(math.hypot(*camera['position']) - radius - camera['heightM']) < .01
               and abs(math.hypot(*hull['positionWorld']) - radius - hull['positionSceneM'][1]) < .001,
               datum=datum, address=camera['address'])
    trip.check('Measure the placed box in the liquid selected by the graph',
               report['body'] == name and report['camera']['address'] == camera['address']
               and all(report['properties'][key] == facts[key] for key in facts)
               and applied['fullSea'] and not applied['frozenSea'] and water['center']['depthM'] > 1
               and math.isclose(applied['densityKgM3'], rho, rel_tol=1e-5)
               and math.isclose(water['gravityMps2'], facts['gravity']['value'], rel_tol=1e-5)
               and hull['kind'] == 'box' and math.isclose(volume, .0432, rel_tol=1e-5)
               and math.isclose(hull['volumeM3'], volume, rel_tol=1e-5)
               and math.isclose(hull['densityKgM3'], solid, rel_tol=1e-5)
               and math.isclose(hull['massKg'], solid * volume, rel_tol=1e-5),
               survey=report, camera=camera)
    window = [b for b in history if b['ageSeconds'] >= 10]
    mean = statistics.mean(b['submergedFraction'] for b in window) if window else None
    trip.check('Balance displaced liquid and solid mass in calm water',
               len(window) >= 6 and window[-1]['ageSeconds'] - window[0]['ageSeconds'] >= 4
               and all(b['waves']['heightM'] == 0 and not b['waves'].get('contactPlane') for b in window)
               and 0 < mean < 1 and abs(mean - solid / rho) < .025,
               expectedFraction=solid / rho, meanFraction=mean, timeline=history)

    trip.send(f'state {name}.wind-speed 4')
    trip.ready()
    time.sleep(2)
    trip.send('clock set 0')
    trip.ready()
    time.sleep(2)
    trip.send('clock speed 1\nclock play')
    moving = []
    for _ in range(12):
        motion = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])['to']
        view = motion['applied']
        box, = view['terrain']['dynamics']['bodies']
        moving.append(dict(epoch=motion['clock']['seconds'], frame=view['lastRecordedFrame'],
                           waveTime=view['terrain']['waveTimeSeconds'], hull=box))
    trip.capture('moving')
    boxes = [m['hull'] for m in moving]
    heights = [b['waves']['heightM'] for b in boxes]
    trip.check('Measure moving wave support on completed preview frames',
               view['terrain']['referenceRadiusM'] == radius
               and view['terrain']['seaWind']['speedMps'] == 4
               and any(b['waves'].get('contactPlane') for b in boxes)
               and all(b['solidId'] == 'specimen' and b['waves']['status'] == 'available'
                   and b['waves']['clock'] == 'epoch' for b in boxes)
               and all(a['epoch'] < b['epoch'] and a['frame'] < b['frame'] for a, b in zip(moving, moving[1:]))
               and all(m['epoch'] == m['waveTime'] == m['hull']['waves']['seconds'] for m in moving)
               and max(heights) - min(heights) > .001
               and math.dist(boxes[0]['positionSceneM'], boxes[-1]['positionSceneM']) > .001,
               applied=view, timeline=moving)
    trip.send('clock pause')
    trip.ready()


def flotation(app, folder, tmp, seeds):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, row = choose(provider(parts, folder, seeds))
    name = row['id']
    _, tools = body_tools(parts)
    system = (folder / f'{seed}-system.jsonl').read_bytes()
    forms = (folder / 'forms.txt').read_text()
    if not any(line.split()[:2] == ['local-solid', 'box'] for line in forms.splitlines()):
        raise ValueError('Ray must advertise local-solid box to measure a placed specimen')
    resolved = json.loads(sp.check_output([tools / 'looks', name, '--at', '0,0', '--ray-forms', forms,
                                           '--scenes', os.environ.get('SCENES', parts / 'ray/scenes')],
                                          input=system, timeout=30))
    terrain = resolved['stand']['planet']
    if not resolved.get('terrain', {}).get('radiusExplicit'):
        raise ValueError('Need a full sea with a supported physical radius. Check the renderer and gas column.')
    chart = json.loads(sp.check_output([tools / 'regions', name], input=system, timeout=30))
    facts = {k: row[k] for k in ('sea-phase', 'sea-density', 'sea-solid-density', 'gravity')}
    resources = folder / 'resources'
    assembly(resources, seed, name, terrain, facts['sea-solid-density']['value'])
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        env.update(SPLATIVERSE_RESOURCES=str(resources))
        with trip.session(env, log, 'water', '--no-session', '--browse', gui=True, seed=seed):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send(f'at {name}\nset exposure fixed 2')
            for key in ('wind-latitude', 'wind-longitude', 'wind-toward', 'wind-speed'):
                command = f'state {name}.{key} 0'
                trip.send(command)
                trip.wait(lambda e: e.get('entry', {}).get('command') == command and e['entry'].get('done'), 30)
            trip.send(f'site {name} 0 0')
            site = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']['details']['site']
            point = site['sample']['targets'][0]
            trip.check(f'{seed}/{name} · Separate the host liquid from a solid reference at the placement',
                       site['body'] == name and site['frame']['latitude'] == site['frame']['longitude'] == 0
                       and point['bodies.sea-covered']['value'] == 1
                       and all(chart['standpoint']['facts'][k] == v for k, v in facts.items())
                       and all(point['bodies.' + k]['value'] == facts[k]['value']
                               for k in ('sea-phase', 'sea-density', 'sea-solid-density')),
                       site=site, facts=facts)
            trip.send(f'go {name} specimen')
            trip.ready()
            trip.capture('release')
            balance(trip, name, facts, resolved['terrain'])
    return 0
