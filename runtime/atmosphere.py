"""Measure a clear atmosphere from one low-sun viewpoint at fixed exposure."""
import json
import math
import os
from pathlib import Path
import socket
import subprocess as sp
import time

from .installations import body_tools
from .discovery import provider
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def choose(catalogs):
    """Prefer a substantial clear column. Keep an opaque control when available."""
    eligible, opaque = [], None
    for seed, (rows, offers) in catalogs.items():
        for row in rows:
            def value(key):
                return row.get(key, {}).get('value')

            scatter = value('gas-scatter')
            if (not scatter or len(scatter) != 3 or value('sea') != 0 or value('cloud') not in (None, 0)
                    or not row.get('gas-absorb', {}).get('none') or not 1000 <= (value('gas-height') or 0) <= 20000
                    or row.get('pressure', {}).get('unit') != 'bar' or not (value('pressure') or 0) > 0
                    or 'surface' not in offers.get(row['id'], {}).get('places', [])):
                continue
            if max(scatter) > 8:
                opaque = seed, row
            elif max(scatter) >= .05:
                eligible.append((seed, row))
    if not eligible:
        raise ValueError('No dry surface with a measurable clear gas column. Try other --seeds.')
    return max(eligible, key=lambda pair: pair[1]['pressure']['value']), opaque


def fallback(trip, parts, seed, row):
    """Check the adapter's refusal to silently clamp an over-limit atmosphere."""
    folder = trip.folder
    result = json.loads(sp.check_output([
        body_tools(parts)[1] / 'looks', row['id'], '--place', 'surface',
        '--scenes', os.environ.get('SCENES', parts / 'ray/scenes'),
        '--ray-forms', (folder / 'forms.txt').read_text()],
        input=(folder / f'{seed}-system.jsonl').read_bytes(), timeout=30))
    trip.check(f"{seed}/{row['id']} · Explain the fallback for an opaque band",
               bool(result.get('scene')) and '(gas ' not in result['scene']
               and any('legacy sky' in note for note in result['said']),
               scattering=row['gas-scatter'], notes=result.get('said'))


def close(a, b, tolerance=1e-5, absolute=0):
    return len(a) == len(b) == 3 and all(math.isclose(x, y, rel_tol=tolerance, abs_tol=absolute)
                                         for x, y in zip(a, b))


def slant_column(radius, top, height, start, cosine):
    """Integrate density in scale heights along an outward ray above a sphere."""
    if not 0 < cosine <= 1 or not 0 <= start < top:
        raise ValueError('The measured surface must face the primary within the atmosphere.')
    impact2 = (radius + start)**2 * (1 - cosine**2)
    step = (top - start) / 1024
    heights = (start + (i + .5) * step for i in range(1024))
    return step / height * sum(math.exp(-z / height) / math.sqrt(1 - impact2 / (radius + z)**2)
                               for z in heights)


def capture(trip, name, label, absorption):
    trip.ready()
    time.sleep(2)
    if label == 'column':
        # Let the walker land first. Keep gravity and contact correction
        # from changing the measured viewpoint as each scene reloads.
        trip.send('ray walk off')
        time.sleep(.5)
    frame = rendered(trip)
    trip.capture(label)
    trip.send('survey')
    survey = trip.wait(lambda e: 'survey' in e)['survey']
    terrain = survey['terrain']
    gas = terrain.get('gas', {})
    applied = frame['terrain'].get('gas', {})
    props = survey['properties']
    fields = ('pressure', 'gas-column', 'gas-height', 'gas-scatter', 'gas-absorb')
    # Inspect only complete events through this survey, even if the next
    # pose is already being written by a separate process.
    graph = {}
    with open(trip.events.name, 'rb') as log:
        for event in map(json.loads, log.read(trip.events.tell()).splitlines()):
            if event.get('changed') == 'bodies':
                graph = next(r for r in event['to'] if r['id'] == name)
    preview = absorption is None
    trip.check(f'{label} · Compare the graph, survey and rendered gas column',
               survey['body'] == name and all(k in props and props[k] == graph.get(k) for k in fields)
               and survey['camera']['scene'] == frame['scene'] and same_view(survey['camera'], frame)
               and frame['exposureMode'] == 'fixed' and frame['exposureStops'] == 0
               and bool(applied) and all(gas.get(k) == v for k, v in applied.items())
               and gas['wavelengthNm'] == [640, 550, 440] and gas['referenceRadiusM'] == terrain['referenceRadiusM']
               and props['gas-column']['unit'] == 'molecule/m2' and props['gas-column']['value'] > 0
               and props['gas-height']['unit'] == 'm'
               and math.isclose(gas['heightM'], props['gas-height']['value'], rel_tol=1e-5)
               and close(gas['scatter'], props['gas-scatter']['value'])
               and props['gas-absorb']['value'] == absorption
               and close(gas['absorb'], [0, 0, 0] if preview else absorption)
               and any('zero absorption' in note for note in survey['notes']) == preview,
               survey=survey, rendered=frame)
    height = props['gas-height']['value']
    depth = [s + a for s, a in zip(props['gas-scatter']['value'], gas['absorb'])]
    fraction = -math.expm1(-gas['topM'] / height)
    mu = sum(x*y for x, y in zip(frame['position'], terrain['primaryTowardWorld'])) / math.hypot(*frame['position'])
    surface = max(0, terrain['center']['groundM'] + terrain['center']['depthM'])
    slant = slant_column(terrain['referenceRadiusM'], gas['topM'], height, surface, mu)
    zenith = [math.exp(-tau * fraction) for tau in depth]
    local = [math.exp(-tau * slant) for tau in depth]
    # Allow for Ray's finite integration steps and interpolation of the sun table.
    trip.check(f'{label} · Measure direct transmission at zenith and toward the primary',
               terrain['primaryEnabled'] and math.isclose(gas['primaryCosine'], mu, abs_tol=1e-6)
               and terrain['zenith']['transmission'] == gas['zenithTransmission']
               and all(math.isfinite(d) and (d > 0 if s > 0 else d == 0)
                       for d, s in zip(terrain['zenith']['diffuse'], gas['scatter']))
               and gas['surfaceHeightM'] == surface and math.isclose(gas['columnFraction'], fraction, rel_tol=1e-6)
               and close(gas['zenithTransmission'], zenith, .01, .0001)
               and close(gas['primaryTransmission'], local, .02, .001),
               zenith=zenith, primary=local, applied=gas)
    return frame, props, gas


def atmosphere(app, folder, tmp, seeds):
    from PIL import Image, ImageStat
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    (seed, body), opaque = choose(provider(parts, folder, seeds))
    name = body['id']
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        if opaque:
            fallback(trip, parts, *opaque)
        with trip.session(env, log, 'atmosphere', '--no-session', '--browse', gui=True, seed=seed):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send(f'set exposure fixed 0\nat {name}\ngo {name} surface')
            start, original, full = capture(trip, name, 'column', None)
            pressure = body['pressure']['value'] / 2
            trip.send(f'state {name}.pressure {pressure} bar')
            half, thin, clear = capture(trip, name, 'half', None)
            trip.check(f'{seed}/{name} · Halve the pressure at constant composition',
                       all(body[k] == original[k] for k in original if k.startswith('gas-') or k == 'pressure')
                       and math.isclose(thin['pressure']['value'], pressure, rel_tol=1e-5)
                       and math.isclose(thin['gas-column']['value'] * 2, original['gas-column']['value'], rel_tol=1e-5)
                       and close([2*x for x in clear['scatter']], full['scatter'])
                       and all(a < b for a, b in zip(full['zenithTransmission'], clear['zenithTransmission'])))
            # Submit the three component edits as a single interactive burst.
            # Navigator coalesces the edits before preparing a replacement view.
            with socket.socket(socket.AF_UNIX) as control:
                control.connect(trip.control)
                edits = ''.join(f'state {name}.gas-absorb-{band} {int(band == 640)}\n' for band in (640, 550, 440))
                control.sendall(('hello atmosphere\n' + edits).encode())
                red, altered, dark = capture(trip, name, 'absorption', [1, 0, 0])
            trip.check('Change absorption in the red band alone',
                       altered['pressure'] == thin['pressure'] and dark['scatter'] == clear['scatter']
                       and dark['primaryTransmission'][0] < clear['primaryTransmission'][0]
                       and math.dist(dark['primaryTransmission'][1:], clear['primaryTransmission'][1:]) < 1e-5)
            offsets = [math.dist(start['position'], f['position']) for f in (half, red)]
            angles = [math.dist(start['terrain']['primaryTowardWorld'], f['terrain']['primaryTowardWorld'])
                      for f in (half, red)]
            trip.check('Hold the observer, lens and light direction through both edits',
                       all(f['navigation'] == 'camera' and same_view(start, f) for f in (start, half, red))
                       # The uploaded float light rotates back through the local terrain basis.
                       # Use the same direction precision as the camera axes in same_view.
                       and max(angles) < 1e-6, displacementM=offsets, primaryDirectionError=angles)

            def sky(label):
                with Image.open(folder / (label + '.png')) as image:
                    w, h = image.size
                    return ImageStat.Stat(image.convert('RGB').crop((w//4, h//5, 3*w//4, 2*h//5))).mean

            original, thin, absorbed = map(sky, ('column', 'half', 'absorption'))
            trip.check('See a pressure change and reduced red light above the horizon',
                       math.dist(original, thin) > 1 and absorbed[0] < thin[0] - 1,
                       column=original, half=thin, absorption=absorbed)
