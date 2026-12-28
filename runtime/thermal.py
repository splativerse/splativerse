"""Compare a generated airless world with its own zero-emission control."""
import json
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


def radiance(nm, kelvin):
    """Planck spectral radiance per nanometre in SI, independent of the shader."""
    h, c, k = 6.62607015e-34, 299792458, 1.380649e-23
    wavelength = nm * 1e-9
    return (2 * h * c**2 * 1e-9 / wavelength**5 /
            math.expm1(h * c / (wavelength * k * kelvin))) if kelvin > 0 else 0.


def radial_incidence(position, sun):
    return max(0, min(1, sum(a*b for a, b in zip(position, sun)) / math.hypot(*position)))


def center_emission(view, body, bands):
    """Intersect the camera axis with the reference sphere, ignoring local relief."""
    origin, forward = view['position'], view['forward']
    radius = view['terrain']['referenceRadiusM']
    along = -sum(a*b for a, b in zip(origin, forward))
    discriminant = along**2 - (math.hypot(*origin)**2 - radius**2)
    if discriminant < 0 or along <= 0:
        raise ValueError('The centre ray misses the thermal sphere.')
    distance = along - math.sqrt(discriminant)
    point = [a + b * distance for a, b in zip(origin, forward)]
    incidence = radial_incidence(point, view['terrain']['thermal']['towardWorld'])
    flux = body['thermal-base']['value'] + incidence * body['thermal-solar']['value']
    kelvin = (flux / 5.670374419e-8)**.25
    return point, incidence, flux, kelvin, [radiance(nm, kelvin) for nm in bands]


def observe_site(trip, name, position, incidence, flux, kelvin):
    """Select a geographic point through the same interface as the map."""
    x, y, z = position
    lat = math.degrees(math.atan2(y, math.hypot(x, z)))
    lon = math.degrees(math.atan2(x, z))
    trip.send(f'site {name} {lat:.9f} {lon:.9f}')
    entry = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']
    site = entry['details']['site']
    target, = site['sample']['targets']
    def matches(field, unit, value):
        fact = target['bodies.thermal-' + field]
        return (fact['status'] == 'available' and fact['unit'] == unit
                and math.isclose(fact['value'], value, rel_tol=2e-5, abs_tol=1e-6))
    trip.check('Match the selected geographic point to the thermal model',
               site['anchorStatus'] == 'confirmed' and site['sample']['seconds'] == 0
               and site['clock']['explicit'] and site['clock']['paused']
               and site['body'] == target['id'] == name
               and matches('incidence', '', incidence) and matches('flux', 'W/m2', flux)
               and matches('temperature', 'K', kelvin), site=site)
    return site


def spectral(trip, frame, body, local):
    from PIL import Image, ImageStat

    def switch(name, active, stops):
        trip.send(f'set exposure fixed {stops}\nset mapping {name}')
        profile = trip.wait(lambda e: e.get('changed') == 'spectralProfile'
                            and e['to']['name'] == name)['to']
        deadline = time.monotonic() + 15
        while True:
            view = rendered(trip)
            if (view.get('requestedSpectralMapping', view['spectralMapping']) == name
                    and view['spectralMapping'] == active and view['exposureStops'] == stops
                    and view['lastRecordedFrame'] > frame['lastRecordedFrame']):
                break
            if time.monotonic() > deadline:
                raise ValueError(f'No completed frame for {name}. Last reply: {view}')
            time.sleep(.1)
        if (view['sceneSerial'] != frame['sceneSerial'] or view['exposureMode'] != 'fixed'
                or math.dist(view['forward'], frame['forward']) > 1e-6
                or math.dist(view['position'], frame['position']) > .01):
            raise ValueError('The mapping changed the camera or reloaded the scene.')
        return profile, view

    profile, infrared = switch('near-infrared', 'near-infrared', -5)
    trip.send('survey')
    terrain = trip.wait(lambda e: 'survey' in e)['survey']['terrain']
    trip.capture('infrared')
    bands = [700 + 300 * (display - 450) / 190 for display in (610, 549, 465)]
    def agrees(a, b):
        return len(a) == len(b) == 3 and all(math.isclose(x, y, rel_tol=3e-5, abs_tol=1e-8)
                                             for x, y in zip(a, b))
    normal = [radiance(nm, body['thermal-peak']['value']) for nm in bands]
    surface = [radiance(nm, local['temperatureK']) for nm in bands]
    trip.check('Compare the saved range, applied wavelengths and local emission',
               infrared.get('spectralScope') == 'thermal-emission-only'
               and terrain['thermal'] == infrared['terrain']['thermal']
               and all(agrees(row['emissionWavelengthNm'], bands)
                       for row in (profile, infrared, terrain['thermal']))
               and agrees(terrain['thermal']['emissionNormalRadianceWm2SrNm'], normal)
               and agrees(terrain['center']['thermal']['emissionRadianceWm2SrNm'], surface),
               profile=profile, rendered=infrared, center=terrain['center'], normal=normal, local=surface)
    with Image.open(trip.folder / 'infrared.png') as image:
        x, y = image.width // 2, image.height // 2
        pixel = ImageStat.Stat(image.convert('RGB').crop((x-3, y-3, x+3, y+3))).median
    point, incidence, flux, kelvin, beam = center_emission(infrared, body, bands)
    observe_site(trip, body['id'], frame['position'], local['incidence'], local['fluxWm2'], local['temperatureK'])
    site = observe_site(trip, body['id'], point, incidence, flux, kelvin)
    trip.send('tool site-report')
    details = trip.wait(lambda e: e.get('entry', {}).get('command') == 'tool site-report'
                        and e['entry'].get('done'))['entry']['details']
    page, = details['reports']
    trip.check('Export the selected beam location independently of the observer',
               json.loads(Path(details['data']).read_text()) == site
               and 'bodies.thermal-temperature' in Path(page).read_text()
               and rendered(trip)['address'] == frame['address'], report=page)
    expected = [round(255 * min(1, value / 10 * 2**-5)**(1/2.2)) for value in beam]
    trip.check('Measure emission at the centre ray independently of the site below the camera',
               max(abs(a-b) for a, b in zip(pixel, expected)) <= 4,
               expected=expected, measured=pixel, beamIncidence=incidence, siteIncidence=local['incidence'])
    _, fallback = switch('vegetation', 'eye', -5)
    _, restored = switch('eye', 'eye', -1)
    trip.check('Explain an unsupported band profile and restore visible light',
               bool(fallback.get('spectralFallback')) and not restored.get('spectralFallback')
               and all('emissionWavelengthNm' not in view for view in (fallback, restored)),
               fallback=fallback, restored=restored)


def thermal(app, folder, tmp, seeds):
    from PIL import Image, ImageStat
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, body = choose(provider(parts, folder, seeds))
    name = body['id']
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'heat', '--no-session', '--browse', gui=True, seed=seed):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send(f'set exposure fixed -1\nclock set 0\nat {name}')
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
                       applied['primaryEnabled'] and math.isclose(local['incidence'],
                           radial_incidence(frame['position'], applied['towardWorld']), abs_tol=1e-6)
                       and math.isclose(local['fluxWm2'], body['thermal-base']['value'] +
                                        body['thermal-solar']['value'] * local['incidence'], rel_tol=1e-5), local=local)
            spectral(trip, frame, body, local)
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
