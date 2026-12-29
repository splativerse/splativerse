"""Check the difference between an explicitly sterile coast and a missing provider."""
from .exploration import Trip
from .home import settled_surface
from .program_capture import recording_display


def sterile(app, folder, tmp):
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        env['RAY_SURFACE_SELECTION'] = '1'
        trip = Trip(app, folder, tmp, checks)
        # The sterile control asks for the biological profile explicitly.
        # A missing provider is a different result from measured absence.
        with trip.session(env, log, 'sterile', '--no-session', '--browse', '--with', 'biosphere',
                          gui=True, seed='9354'):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send('at p6')
            trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == 'p6')
            trip.send('go p6 coast')
            trip.ready()
            with trip.film('sterile'):
                trip.settle()
                trip.send('survey')
                bare = trip.wait(lambda e: 'survey' in e, 60)['survey']
                bare = settled_surface(trip, bare)
                terrain = bare['terrain']
                page = terrain.get('surfaceStream')
                # A mineral stream is independent of the biosphere.
                inorganic = (page is None and not terrain.get('scatter')) or (
                    page and page['support'] == 'ground' and page.get('digest')
                    and page.get('renderResident') and not page['failures']
                    and terrain['scatter']['trees'] == 0
                    and all(g['properties'].get('phase') == 'solid' for g in page.get('groups', [])))
                trip.check('Observe an explicitly sterile liquid coast',
                           bare['system'] == '9354' and bare['body'] == 'p6'
                           and bare['properties']['biosphere']['value'] == 'sterile'
                           and bare['properties']['sea-phase']['value'] == 'liquid'
                           and inorganic
                           and trip.capture('sterile') > 8, survey=bare)
