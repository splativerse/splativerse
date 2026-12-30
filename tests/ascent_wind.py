"""Replay the wind derived from regional ice ascent as a stated speed on 704/p2."""
import argparse
import math
from pathlib import Path
import tempfile

from region_flight import NOW, ROOT, SHEET, inspect, matching, replay, route
from runtime.deck import pose
from runtime.exploration import Trip
from runtime.layers import column, sphere, timings
from runtime.program_capture import recording_display
from runtime.recovery import rendered
from runtime.shear import difference


def flight(trip, env, log, speed=None):
    name = 'ascent' if speed is None else 'stated'
    settings = Path(trip.tmp) / name
    settings.mkdir()
    private = dict(env, SPLATIVERSE_SETTINGS=str(settings))
    with trip.session(private, log, name, '--browse', '--no-session', gui=True, seed=704):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send(f'set exposure fixed 0\nclock set {NOW}\nstate p2.level-ice-source regional\n'
                  'state p2.level-ice-extinction 0 m2/kg')
        clear = column(trip, 'p2', (80, 0))['fields'][SHEET]
        trip.send('state p2.level-ice-extinction 0.25 m2/kg')
        pending = column(trip, 'p2', (80, 0))['fields']
        missing = pending[SHEET]
        trip.check(f'{name} distinguishes clear ice from missing transport',
                   clear['status'] == 'available' and clear['value'] == 0
                   and pending['bodies.column-ice-optics']['value'] > 0
                   and missing['status'] == 'unknown' and 'wind' in missing['none']
                   and 'rgbaSha256' not in missing, clear=clear, missing=missing)

        source = 'wind-source ascent' if speed is None else f'east-wind {speed} m/s'
        trip.send(f'state p2.level-{source}\nat p2\ngo p2 globe')
        trip.ready()
        trip.send('ray overlay navigation off\nray hud off')
        camera = pose(trip, *route(sphere(rendered(trip), 'p2'))[1])
        body = sphere(camera, 'p2')
        if speed is None:
            wind = column(trip, 'p2', (80, 0))['fields'][SHEET]['ascentWind']
            radius = body['radius'] * camera['metresPerUnit']
            speed = wind['speedMps']
            trip.check('Read the ascent estimate before replaying its speed',
                       wind['method'] == 'ascent' and wind['profiles'] > 0
                       and wind['spinRadPerSec'] != 0 and speed != 0
                       and wind['centroidRadiusM'] > wind['referenceRadiusM'] > 0
                       and math.isclose(wind['speedRadiusM'], radius, rel_tol=1e-5), wind=wind)
        fact, _ = inspect(trip, 'regional', camera, NOW, 0, speed=speed)
        if name == 'stated':
            trip.check('Stated speed has no ascent attribution', 'ascentWind' not in fact)
        probe = fact['probe']
        with trip.film('ice-' + name):
            trip.capture(name)
        if name == 'ascent':
            replay(trip, camera, fact, 0, speed=speed, initial_label=name)

    frames = timings(trip, name)
    trip.check(f'{name} holds the same view throughout the recording',
               all(matching(camera, v) and v['sceneSerial'] == camera['sceneSerial'] for v in frames))
    return speed, camera, probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(mode=0o700, parents=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', PYTHONDONTWRITEBYTECODE='1')
        trip = Trip(args.launcher.absolute(), folder, tmp, checks)
        speed, initial, probe = flight(trip, env, log)
        _, repeated, sample = flight(trip, env, log, speed)
        error = difference(folder, 'ascent', 'stated')
        trip.check('Replay the same layer, probe and view with only the inferred speed',
                   matching(initial, repeated) and sphere(initial, 'p2') == sphere(repeated, 'p2')
                   and probe == sample and error < 1, meanAbsRgb=error)


if __name__ == '__main__':
    main()
