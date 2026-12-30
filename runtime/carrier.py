"""Replay a generated gas mixture as two explicit inputs on the same descent."""
from tempfile import TemporaryDirectory

from .deck import GROUND, approach, check_crossing
from .exploration import Trip
from .layers import open_control
from .program_capture import recording_display


GAS = ('bodies.column-molar-mass', 'bodies.column-dry-exponent')
EVIDENCE = ('bodies.column-ice-lift', 'bodies.column-ice-stock',
            'bodies.column-ice-supply', 'bodies.column-ice-optics', 'bodies.column-ice-sheet')


def flight(app, folder, tmp, checks, env, log, mixture=None):
    # Keep water, temperature, wind, extinction and camera fixed across runs.
    seed, name, place, _, amount, opacity = GROUND
    origin = 'follows' if mixture is None else 'stated'
    dest = folder/origin
    dest.mkdir()
    settings = [] if mixture is None else [f'molar-mass {mixture[0]} g/mol']
    exponent = None if mixture is None else mixture[1]
    with TemporaryDirectory(dir=tmp) as profile:
        trip = Trip(app, dest, profile, checks)
        private = dict(env, SPLATIVERSE_SETTINGS=profile, SPLATIVERSE_OUTPUT=str(dest))
        with trip.session(private, log, name, '--browse', '--no-session', gui=True, seed=seed):
            open_control(trip, name, place, settings, amount, exponent=exponent)
            body, fields = approach(trip, name, opacity)
        check_crossing(trip, name, body, fields)
        values = [fields[key]['value'] for key in GAS]
        trip.check('Confirm the dry gas inputs and an active cloud',
                   all(fields[key]['origin'] == origin for key in GAS)
                   and values[0] > 0 and 0 < values[1] < 1
                   and all(fields[key]['status'] == 'available' for key in EVIDENCE)
                   and fields['bodies.column-ice-optics']['value'] > 0
                   and (mixture is None or values == mixture),
                   origin=origin, inputs=[fields[key] for key in GAS])
        return trip, values, body, {key: fields[key] for key in EVIDENCE}


def carrier(app, folder, tmp):
    with recording_display(folder, tmp) as (env, log, _), (folder/'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        args = app, folder, tmp, checks, env, log
        _, mixture, sphere, reference = flight(*args)
        trip, _, body, fields = flight(*args, mixture)
        trip.check('Reproduce ascent, retained ice, optical maps and local depth',
                   reference == fields and sphere == body)
