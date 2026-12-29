"""Measure a stated aerosol layer alone and above a moving ice deck."""
import math

from .attachment import frame_mode
from .deck import DECKS, centre, dot, offset, pose
from .exploration import Trip
from .layers import column, matches_span, open_control, sphere, timings
from .program_capture import recording_display
from .recovery import rendered
from .shear import aligned, difference


def applied(trip, name, camera, rgb):
    """Match the scene to the physical reference, independent of scene scaling."""
    point = column(trip, name)
    fields = point['fields']
    fact = fields['bodies.column-haze']
    evidence = fact['haze']
    reference = fields['bodies.column-radius']['value']
    radius = evidence['bodyRadiusM']
    mass = fields['bodies.column-mass']['value'] * .0001
    depth = mass * evidence['extinctionM2Kg']
    inner, outer = (reference+8000)/radius, (reference+20000)/radius
    veil = sphere(camera, name)['veil']
    trip.check(name+' matches the suspended mass and both optical boundaries',
               point['seconds'] == camera['epochSeconds'] and point['frame'] == name
               and fact['status'] == 'available' and evidence['fraction'] == .0001
               and evidence['referenceM'] == reference and evidence['baseM'] == 8000
               and evidence['topM'] == 20000 and math.isclose(evidence['massKgM2'], mass)
               and evidence['albedo'] == veil['albedo'] == rgb
               and math.isclose(fact['value'], depth) and math.isclose(veil['depth'], depth)
               and math.isclose(veil['innerRatio'], inner) and math.isclose(veil['outerRatio'], outer),
               camera=camera, field=fact, columnMassKgM2=fields['bodies.column-mass']['value'])
    return fields, inner, outer, depth


def exercise(trip, name, opacity, speed):
    trip.wait(lambda e: e.get('changed') == 'session'
              and e['to'].get('pose', {}).get('sample') == 'live', 25)
    frame_mode(trip, name, 'focus')
    start = rendered(trip)
    body = sphere(start, name)
    fields = column(trip, name)['fields']
    missing = fields['bodies.column-haze']
    trip.check(name+' starts without an aerosol inventory or visible ice',
               missing['status'] == 'unknown' and 'veil' not in body and 'sheet' not in body
               and fields['bodies.column-ice-sheet']['value'] == 0, field=missing, camera=start)
    distance = math.dist(start['position'], body['center'])
    normal = [(p-c)/distance for p,c in zip(start['position'], body['center'], strict=True)]
    down = [-x for x in normal]
    tangent = offset(start['up'], normal, -dot(start['up'], normal))
    # Stay a kilometre below the stated base on both hosts. Only the
    # incoming beam crosses the aerosol when looking straight down.
    ratio = (fields['bodies.column-radius']['value']+7000) / (body['radius']*start['distant']['metresPerUnit'])
    low = offset(body['center'], normal, body['radius']*ratio)

    def hold(label, position=low, forward=down, up=tangent):
        camera = pose(trip, position, forward, up)
        trip.capture(name+'-'+label)
        return camera

    clear = hold('clear')
    trip.send(f'state {name}.level-haze-fraction 0.0001')
    trip.ready()
    shaded = hold('absorbing')
    _, inner, outer, depth = applied(trip, name, shaded, [0, 0, 0])
    mu = dot(normal, body['lightTowardWorld'])
    chord = math.sqrt(outer**2-1+mu**2) - math.sqrt(inner**2-1+mu**2)
    expected = math.exp(-depth*chord/(outer-inner))
    a, b = centre(trip.folder, name+'-absorbing'), centre(trip.folder, name+'-clear')
    measured = sum((i/j)**2.2 for i,j in zip(a,b,strict=True))/3 if min(b) > 0 else None
    shaded_body = sphere(shaded, name)
    trip.check(name+' attenuates the slanted beam reaching the surface',
               aligned(clear, shaded) and 'sheet' not in shaded_body and 1 < ratio < inner
               and all(shaded_body[k] == body[k] for k in ('picture', 'lightTowardWorld', 'center', 'radius'))
               and mu > 0 and min(b) > 5 and max(b) < 223 and min(a) > 5 and abs(measured-expected) < .06,
               clear=b, shadow=a, expected=expected, measured=measured, clearCamera=clear)

    dark = hold('limb-absorbing', low, tangent, normal)
    rgb = [.5, .75, 1]
    # Every live edit may replace the scene. Finish each transfer before
    # the next edit so the limb hold cannot observe a partly updated tint.
    for key, value in zip(('red', 'green', 'blue'), rgb, strict=True):
        trip.send(f'state {name}.level-haze-{key} {value}')
        trip.ready()
        trip.wait(lambda e: e.get('changed') == 'session'
                  and e['to'].get('pose', {}).get('sample') == 'live', 25)
    lit = hold('limb-scattering', low, tangent, normal)
    _, _, _, lit_depth = applied(trip, name, lit, rgb)
    before, after = centre(trip.folder, name+'-limb-absorbing'), centre(trip.folder, name+'-limb-scattering')
    trip.check(name+' scatters light on the same grazing ray at unchanged extinction',
               aligned(dark, lit) and depth == lit_depth and 'sheet' not in sphere(lit, name)
               and min(y-x for x,y in zip(before, after, strict=True)) > 2,
               absorbing=before, scattering=after, darkCamera=dark)

    trip.send(f'state {name}.level-ice-extinction {opacity} m2/kg')
    trip.ready()
    both = hold('limb-ice', low, tangent, normal)
    orbit = offset(body['center'], normal, body['radius']*2.6)
    camera = hold('before', orbit)
    fields, _, _, _ = applied(trip, name, camera, rgb)
    ice = fields['bodies.column-ice-sheet']
    layer = sphere(camera, name)['sheet']
    veil = sphere(lit, name)['veil']
    trip.check(name+' carries moving ice below the same aerosol layer',
               aligned(lit, both) and sphere(both, name)['veil'] == sphere(camera, name)['veil'] == veil
               and layer['status'] == 'loaded' and matches_span(layer, ice)
               and layer['radiusRatio']+.5*layer['thicknessRatio'] < inner
               and layer['rgbaSha256'] == ice['rgbaSha256'] and math.isclose(layer['depth'], ice['value'])
               and math.isclose(layer['driftRadPerSec'], ice['driftRadPerSec']) and ice['driftRadPerSec'] != 0
               and layer['phaseRad'] == ice['phaseRad'] == 0, field=ice, limb=both)
    steps = []
    with trip.film('ice-'+name):
        trip.send(f'clock speed {speed}\nclock play')
        for _ in range(14):
            event = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])
            view = event['to']['applied']
            observed = sphere(view, name)
            steps.append((view['epochSeconds'], view['sceneSerial'], observed['sheet'], observed['veil']))
    trip.send('clock pause')
    trip.ready()
    trip.send('clock set 0')
    trip.ready()
    restored = hold('rewind', orbit)
    residual = difference(trip.folder, name+'-before', name+'-rewind')
    trip.check(name+' recovers both layers and their appearance at the starting time',
               aligned(camera, restored) and sphere(restored, name)['veil'] == veil
               and sphere(restored, name)['sheet'] == layer and residual < 1,
               camera=restored, afterRewind=residual)
    return layer, veil, steps


def haze(app, folder, tmp):
    # The two column masses differ by over a factor of five. Choose
    # extinction coefficients that put both vertical depths near .25.
    with recording_display(folder, tmp) as (env, log, _), (folder/'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        trip = Trip(app, folder, tmp, checks)
        for case, (extinction, speed) in zip(DECKS, [(3.5, 3600), (19.2, 480)], strict=True):
            seed, name, place, carrier, amount, opacity = case
            settings = [*carrier, f'haze-extinction {extinction} m2/kg', 'haze-base 8000 m',
                        'haze-top 20000 m', 'haze-red 0', 'haze-green 0', 'haze-blue 0']
            with trip.session(env, log, name, '--browse', '--no-session', gui=True, seed=seed):
                open_control(trip, name, place, settings, amount)
                layer, veil, steps = exercise(trip, name, opacity, speed)
            views = timings(trip, name)
            epochs = [v['epochSeconds'] for v in views]
            trip.check(name+' advects ice under a constant veil without a scene reload',
                       len(set(epochs)) > 5 and epochs == sorted(epochs)
                       and len({v['sceneSerial'] for v in views} | {s for _,s,_,_ in steps}) == 1
                       and all(v['body'] == name and v['exposureMode'] == 'fixed' for v in views)
                       and all(a[0] < b[0] for a,b in zip(steps, steps[1:]))
                       and all(haze == veil and sheet['rgbaSha256'] == layer['rgbaSha256']
                               and math.isclose(sheet['phaseRad'], math.remainder(t*layer['driftRadPerSec'], math.tau),
                                                abs_tol=1e-9) for t,_,sheet,haze in steps),
                       start=epochs[0], end=epochs[-1], samples=steps)
