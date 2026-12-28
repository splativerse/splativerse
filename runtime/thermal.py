"""Compare a generated airless world with its own zero-emission control."""
import math
import os
from pathlib import Path
import time

from .discovery import provider
from .exploration import Trip
from .limb import measure_limb
from .program_capture import recording_display
from .recovery import rendered


def choose(catalogs):
    for seed, (rows, offers) in catalogs.items():
        for body in rows:
            if (body.get('thermal-model', {}).get('value') == 'vacuum-equilibrium'
                    and body.get('thermal-peak', {}).get('value', 0) > 1900
                    and 'orbit' in offers.get(body['id'], {}).get('places', [])):
                return seed, body
    raise ValueError('No exposed hot ground with a thermal spectrum. Try another set of --seeds.')


def capture(trip, label):
    trip.ready()
    time.sleep(2)
    trip.capture(label)
    frame = rendered(trip)
    trip.send('survey')
    survey = trip.wait(lambda e: 'survey' in e)['survey']
    return frame, survey


def thermal(app, folder, tmp, seeds):
    from PIL import Image, ImageStat
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, body = choose(provider(parts, folder, seeds))
    name = body['id']
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'heat', '--no-session', '--browse', gui=True, seed=seed):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send(f'set exposure fixed -1\nat {name}')
            trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == name)
            trip.send(f'go {name} orbit')
            frame, survey = capture(trip, 'emission')
            terrain = survey['terrain']
            radius = body['radius']
            if radius.get('unit') != 'earth':
                raise ValueError('Expected body dimensions in Earth radii.')
            metres = math.floor(radius['value'] * 6371000 + .5)
            distance = math.hypot(*frame['position'])
            trip.check('Match the graph radius to the rendered orbit and the survey datum',
                       radius == survey['properties']['radius']
                       and terrain['referenceRadiusM'] == frame['terrain'].get('referenceRadiusM') == metres
                       and abs(distance - frame['heightM'] - metres) < .01,
                       radius=radius, survey=survey, camera=frame)
            limb = measure_limb(frame, folder / 'emission.png')
            predicted = math.degrees(math.asin(metres / distance))
            trip.check('Measure the illuminated limb against the predicted angular radius',
                       abs(limb['observedDeg'] - predicted) < 3 * limb['pixelDeg']
                       and limb['medianDeviationDeg'] < 2 * limb['pixelDeg'],
                       predictedDeg=predicted, measured=limb)
            fields = ('thermal-model', 'thermal-base', 'thermal-solar', 'thermal-peak', 'thermal-spectrum')
            applied = terrain.get('thermal', {})
            trip.check(f'{seed}/{name} · Compare provider flux and the three emitted bands with Ray',
                       survey['body'] == name and all(survey['properties'][k] == body[k] for k in fields)
                       and applied and applied == frame['terrain']['thermal']
                       and applied['wavelengthNm'] == [640, 550, 440]
                       and all(math.isclose(applied[key], body[prop]['value'], rel_tol=1e-5)
                               for key, prop in zip(('baseWm2', 'normalWm2', 'normalTemperatureK'), fields[1:4]))
                       and all(math.isclose(a, b, rel_tol=2e-5) for a, b in zip(
                           applied['normalRadianceWm2SrNm'], body['thermal-spectrum']['value'], strict=True)),
                       survey=survey, rendered=frame)
            local = terrain['center']['thermal']
            trip.check('Resolve local heating from the applied direction',
                       applied['primaryEnabled'] and 0 <= local['incidence'] <= 1
                       and math.isclose(local['fluxWm2'], body['thermal-base']['value'] +
                                        body['thermal-solar']['value'] * local['incidence'], rel_tol=1e-5), local=local)
            trip.send(f'state {name}.surface-temperature 0 K')
            cold, control = capture(trip, 'reflected')
            off = cold['terrain']['thermal']
            trip.check('Disable emission while preserving the view and illumination',
                       control['properties']['surface-temperature']['value'] == 0
                       and off['baseWm2'] == off['normalWm2'] == 0
                       and off['normalRadianceWm2SrNm'] == [0, 0, 0]
                       and math.dist(off['towardWorld'], applied['towardWorld']) < .001
                       and frame['exposureMode'] == cold['exposureMode'] == 'fixed'
                       and frame['exposureStops'] == cold['exposureStops'] == -1
                       and math.dist(frame['forward'], cold['forward']) < .001
                       and math.dist(frame['position'], cold['position']) < 2,
                       survey=control, rendered=cold)
            def colour(view):
                with Image.open(folder / (view + '.png')) as picture:
                    w, h = picture.size
                    return ImageStat.Stat(picture.convert('RGB').crop((w//4, h//4, 3*w//4, 3*h//4))).mean
            hot, reflected = colour('emission'), colour('reflected')
            trip.check('Visible red emission increases on the same terrain',
                       hot[0] > reflected[0] + 2 and hot[0] - reflected[0] > hot[2] - reflected[2],
                       emitting=hot, reflectionOnly=reflected)
