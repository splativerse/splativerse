"""Discover a neighboring system through graph queries and visit one of its moons."""
import json
import math
import time

from .discovery import restore_event, restored_view
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered
from .virtual_ui import desktop, recording, WIDTH, HEIGHT


def search(trip, predicate):
    command = f'find near 5 16 {predicate}'
    trip.send(command)
    entry = trip.wait(lambda e: e.get('entry', {}).get('command') == command
                      and e['entry']['done'], 45)['entry']
    details = entry['details']
    result = details['search']
    trip.check(f'Search nearby systems for {predicate}', result['center'] == 'home'
               and result['generated'] <= 16 and result['radiusPc'] == 5,
               search=result)
    return [(row[0], row[3]) for row in details.get('rows', [])]


def candidates(posts, belts, moons):
    """Prefer the nearest visible sign that offers both parts of the trip."""
    for host, belt in belts:
        spot = posts.get(host, {}).get('screen')
        if not spot or not (0 < spot[0] < WIDTH and 0 < spot[1] < HEIGHT):
            continue
        targets = [name for star, name in moons if star == host]
        if targets:
            return host, belt, targets
    raise ValueError('No visible signpost with both a belt and a solid moon in this page. '
                     'See the search results in outbound.jsonl or try another --seed.')


def neighborhood(trip, host):
    snapshot = {}

    def accept(event):
        if event.get('changed') in ('bodies', 'neighborhood', 'worlds'):
            snapshot[event['changed']] = event['to']
        return snapshot.get('neighborhood', {}).get('current') == host and len(snapshot) == 3

    trip.wait(accept, 30)
    return snapshot


def inspect(trip, orbit, belts, moons):
    with desktop([trip.app, 'attach', trip.control, '--tell'], trip.folder / 'panes.jsonl') as ui, \
            recording(ui, trip.folder) as frame:
        def show(step, ok):
            deadline = time.monotonic() + 12
            steady = 0
            while steady < 6:
                ui.refresh()
                frame(dict(loading={}, observer={}), step, 'Hold home orbit', orbit)
                steady = steady + 1 if ok() else 0
                if time.monotonic() > deadline:
                    raise TimeoutError(f'{step} failed. See panes.jsonl')

        ui.click(100, 16)
        show('Open Spatial', lambda: ui.pane == 'Orbits' and bool(ui.scope))
        # Attach may already be at the system. Up from there opens Nearby stars.
        if ui.scope != 'star':
            ui.click(178, 52)
        show('Read the Spatial signposts', lambda: ui.pane == 'Orbits' and bool(ui.signs))
        host, belt, targets = candidates(ui.signs, belts, moons)
        ui.click(*ui.aim(host))
        show('Select ' + host, lambda: ui.signs.get(host, {}).get('selected'))
        ui.double_click(*ui.aim(host))
        remote = neighborhood(trip, host)
        show('Inspect ' + host, lambda: ui.signs.get('home', {}).get('return') and belt in ui.belts)
        bodies = {b['id']: b for b in remote['bodies']}
        offered = remote['worlds']
        moon = next((m for m in targets if {'surface', 'orbit'} <= set(offered.get(m, []))), None)
        if moon is None:
            raise ValueError('The matched moons have no compatible orbit and surface views.')
        trip.send('at ' + belt)
        trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == belt)
        show('Inspect the belt ' + belt, lambda: ui.scope == belt and belt in ui.belts)
        model, seen = bodies[belt], ui.belts[belt]
        trip.check('Compare the belt population and extent with the diagram',
                   model['kind'] == 'belt' and seen['population'] == model['bodies']
                   and 0 < seen['dots'] <= seen['samples'] <= 256
                   and 'orbit' in offered.get(belt, []) and 'surface' not in offered[belt]
                   and seen['firstMember']['id'] and seen['opticalDepth'] > 0
                   and all(model[k]['unit'] == 'km' and math.isclose(model[k]['value'], seen[k + 'Km'])
                           for k in ('inner', 'outer')), host=host, model=model, diagram=seen)
        ui.double_click(*ui.aim('home'))
        neighborhood(trip, 'home')
        show('Return to the departure system', lambda: ui.signs.get(host, {}).get('selected'))
        ui.double_click(*ui.aim(host))
        revisit = neighborhood(trip, host)
        show('Reopen ' + host, lambda: ui.signs.get('home', {}).get('return'))
        trip.send('at ' + moon)
        trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == moon)
        show('Inspect the destination ' + moon, lambda: ui.scope == moon)
        after = trip.camera()
        trip.check('Return to the same neighborhood without moving Ray',
                   revisit['bodies'] == remote['bodies'] and after['scene'] == orbit['scene']
                   and same_view(after, orbit), camera=after, host=host, target=bodies[moon])
        return host, bodies[moon]


def check_vacuum(trip, moon, report, epoch):
    # The overhead diagnostic fixes incidence, independent of where the
    # physical star currently stands. The source disk sets the penumbra.
    terrain = report['terrain']
    zenith = terrain['zenith']
    trip.check('Measure an unattenuated beam and no scattered sky at the airless moon',
               report['properties']['air'] == moon['air']
               and report['properties']['pressure'] == moon['pressure']
               and zenith['wavelengthNm'] == [640, 550, 440]
               and zenith['transmission'] == [1, 1, 1] and zenith['diffuse'] == [0, 0, 0]
               and zenith == trip.moon_orbit['terrain']['zenith'],
               zenith=zenith, air=moon['air'], pressure=moon['pressure'])
    if epoch is None:
        return
    sources = []
    with open(trip.events.name, 'rb') as stream:
        for event in map(json.loads, stream.read(trip.events.tell()).splitlines()):
            if event.get('changed') == 'illumination':
                sources = event['to'].get(moon['id'], [])
    if len(sources) == 1 and 'angularRadiusDeg' in sources[0]:
        star = sources[0]
        # The light adapter caps the displayed angular radius at five degrees.
        trip.check('Match the shadow source to the stellar disk at landing',
                   star['epochSeconds'] == epoch and terrain['primaryEnabled']
                   and math.dist(star['toward'], terrain['primaryTowardWorld']) < 1.e-5
                   and abs(min(star['angularRadiusDeg'], 5) - terrain['primaryRadiusDeg']) < .0001,
                   source=star, appliedRadiusDeg=terrain['primaryRadiusDeg'])


def expedition(app, folder, tmp, seed, epoch=None):
    with (recording_display(folder, tmp) as (env, log, recorder),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(SPLATIVERSE_SETTINGS=str(folder / 'profile'), QT_SCALE_FACTOR='1')
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'outbound', seed=seed):
            rows = trip.wait(lambda e: e.get('changed') == 'bodies')['to']
            offers = trip.wait(lambda e: e.get('changed') == 'worlds')['to']
            home = next((b for b in rows if b['kind'] == 'planet'
                         and {'surface', 'orbit'} <= set(offers.get(b['id'], []))), None)
            if not home:
                raise ValueError('This system has no planet with both surface and orbit views.')
            if epoch is not None:
                trip.send(f'clock set {epoch:.17g}')
                trip.wait(lambda e: e.get('changed') == 'session'
                          and e['to']['clock'].get('explicit') and e['to']['clock']['seconds'] == epoch)
            trip.send('set follow on\ngo ' + home['id'] + ' orbit')
            trip.ready()
            belts = search(trip, 'kind=belt')
            moons = search(trip, 'kind=moon ground=yes gravity>0')
            with trip.film('orbit'):
                trip.home_orbit = trip.camera()
                host, moon = inspect(trip, trip.home_orbit, belts, moons)
            held = trip.cross(host)
            if epoch is not None:
                trip.check('Hold the physical epoch from orbit into empty space',
                           all(view.get('epochSeconds') == epoch for view in
                               (trip.home_orbit, held, trip.stopped, trip.stopped['camera']))
                           and trip.stopped['clockSeconds'] == epoch, crossing=trip.stopped)
        with trip.session(env, log, 'inbound', '--resume', seed=seed, gui=True):
            report = trip.arrive(held, host, moon['id'])
            datum = report['terrain']['referenceRadiusM']
            radial = moon.get('radius', {})
            if report['terrain'].get('radiusExplicit') or trip.moon_orbit['terrain'].get('radiusExplicit'):
                trip.check('Use the generated moon radius in orbit and on foot',
                           radial.get('unit') == 'earth' and abs(radial['value'] * 6371000 - datum) <= .5
                           and all(p['terrain']['referenceRadiusM'] == datum
                                   and abs(math.hypot(*p['position']) - p['heightM'] - datum) < .01
                                   for p in (trip.moon_orbit, report['camera'])),
                           radius=radial, datumM=datum)
            trip.check('Verify the surveyed moon against the preflight graph',
                       report['properties']['gravity'] == moon['gravity']
                       and math.isclose(report['terrain']['gravityMps2'], moon['gravity']['value'], rel_tol=1e-5),
                       gravity=moon['gravity'], applied=report['terrain']['gravityMps2'])
            if moon.get('air', {}).get('value') in ('lost', 'frozen'):
                check_vacuum(trip, moon, report, epoch)
        trip.verify(held, 'orbit')
        if epoch is not None:
            with (folder / 'inbound.jsonl').open() as events:
                live = [event['to'] for event in map(json.loads, events)
                        if event.get('changed') == 'session' and event['to'].get('body') == moon['id']
                        and event['to'].get('host') == host and 'pose' in event['to']]
            trip.check('Publish the landed observer to Navigator at the survey epoch',
                       bool(live) and live[-1]['clock'] == report['clock']
                       and live[-1]['pose'].get('epochSeconds') == epoch
                       and live[-1]['pose']['navigation'] == 'walk',
                       observer=live[-1] if live else None)
        # Restart from the departure seed. A completed crossing cannot
        # supply this pose, and a local body ID alone is ambiguous.
        saved = json.loads(trip.crossing.with_name('session.json').read_text())
        trip.check('Save the landing under the original home seed',
                   saved['anchor']['host'] == host and saved['anchor']['body'] == moon['id']
                   and same_view(saved['camera'], report['camera']), anchor=saved['anchor'])
        with trip.session(env, log, 'landed', seed=seed, gui=True):
            restored = trip.wait(restore_event, 240)['to']
            trip.settle()
            pose = rendered(trip)
            if epoch is not None:
                trip.check('Keep the crossing epoch through landing, survey and reopening',
                           saved['clock'] == report['clock'] == restored['clock']
                           == {'seconds': epoch, 'explicit': True, 'paused': True}
                           and all(item.get('epochSeconds') == epoch for item in
                                   (report['camera'], report['terrain'], pose, pose['terrain'])),
                           clock=report['clock'], camera=pose)
            trip.check('Reopen the surveyed moon after normal exit',
                       restored['camera'] == saved['camera']
                       and all(restored[k] == saved[k] for k in ('anchor', 'reality', 'revision'))
                       and pose['navigation'] == 'walk' and restored_view(saved['camera'], pose)
                       and trip.capture('reopened') > 8, camera=pose, host=host, body=moon['id'])
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')
