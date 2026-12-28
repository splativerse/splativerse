"""Check the difference between an explicitly sterile coast and a missing provider."""
from .exploration import Trip
from .program_capture import recording_display


def sterile(app, folder, tmp):
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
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
            trip.settle()
            trip.send('survey')
            bare = trip.wait(lambda e: 'survey' in e, 60)['survey']
            trip.check('Observe an explicitly sterile liquid coast',
                       bare['system'] == '9354' and bare['body'] == 'p6'
                       and bare['properties']['biosphere']['value'] == 'sterile'
                       and bare['properties']['sea-phase']['value'] == 'liquid'
                       and not bare['terrain'].get('scatter') and not bare['terrain'].get('surfaceStream')
                       and trip.capture('sterile') > 8, survey=bare)
