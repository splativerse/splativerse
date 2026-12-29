"""Compare a single moving mask with two different drift rates on the same deck."""
import math

from .attachment import frame_mode
from .deck import DECKS, dot, local, offset, pose, shadow
from .exploration import Trip
from .layers import column, matches_span, open_control, sphere, timings
from .program_capture import recording_display
from .recovery import rendered


def difference(folder, first, second):
    from PIL import Image, ImageChops, ImageStat

    def middle(label):
        with Image.open(folder / (label+'.png')) as image:
            w, h = image.size
            return image.crop((w//4, h//4, 3*w//4, 3*h//4)).convert('RGB')

    return sum(ImageStat.Stat(ImageChops.difference(middle(first), middle(second))).mean)/3


def pair(rigid, shifted, mixed):
    """Reconstruct both components from two longitudes on the original moving mask."""
    lower = sum(rigid['profile']['fractions'][:2])
    expected = {}
    for key in ('opticalDepth', 'resolvedDepth'):
        a = rigid['probe'][key]
        b = shifted['probe']['lower'+key[0].upper()+key[1:]]
        expected[key] = lower*a + (1-lower)*b
        for prefix, value in [('lower', a), ('upper', b)]:
            expected[prefix+key[0].upper()+key[1:]] = value
    return 0 < lower < 1 and all(math.isclose(mixed['probe'][key], value, abs_tol=1e-6)
                                 for key, value in expected.items())


def aligned(a, b):
    return (math.dist(a['position'], b['position']) < .01 and math.dist(a['forward'], b['forward']) < 1e-6
            and math.dist(a['up'], b['up']) < 1e-6 and a['exposureMode'] == 'fixed'
            and all(a[k] == b[k] for k in ('exposureMode', 'exposureStops', 'focalLengthMm',
                                           'pixels', 'epochSeconds', 'spectralMapping')))


def exercise(trip, name, opacity, upper_speed, seconds, speed, coupled=False):
    trip.send(f'state {name}.level-ice-extinction {opacity} m2/kg')
    trip.ready()
    trip.wait(lambda e: e.get('changed') == 'session'
              and e['to'].get('pose', {}).get('sample') == 'live', 25)
    frame_mode(trip, name, 'focus')
    trip.send(f'clock set {seconds}')
    trip.ready()
    body = sphere(rendered(trip), name)
    # Keep the sun to the side for visible slanted shadows. Use the
    # same inertial pose for the rigid, sheared and rewound comparisons.
    sun, axis = body['lightTowardWorld'], body['axis']
    east = [axis[1]*sun[2]-axis[2]*sun[1], axis[2]*sun[0]-axis[0]*sun[2], axis[0]*sun[1]-axis[1]*sun[0]]
    normal = offset([.8*x for x in sun], east, .6/math.hypot(*east))
    lat, lon = local(body, normal)
    down = [-x for x in normal]
    up = offset(axis, normal, -dot(axis, normal))

    def at(ratio):
        return offset(body['center'], normal, body['radius']*ratio)

    def sample(longitude):
        return column(trip, name, (lat, longitude))['fields']['bodies.column-ice-sheet']

    def hold(label):
        # From just above the deck the two layers overlap in projection.
        # Save an oblique view as well as the orbital view used for playback.
        sheet = body['sheet']
        angle = math.radians(25)
        across = offset([math.cos(angle)*x/math.hypot(*up) for x in up], down, math.sin(angle))
        pose(trip, at(sheet['radiusRatio']+sheet['thicknessRatio']), across, normal)
        trip.capture(name+'-'+label+'-across')
        camera = pose(trip, at(2.6), down, up)
        field = sample(lon)
        loaded = sphere(camera, name)['sheet']
        trip.check(name+' reads the same profiled deck at '+label,
                   camera['epochSeconds'] == seconds and 'fractions' in loaded and matches_span(loaded, field)
                   and loaded['status'] == 'loaded' and loaded['rgbaSha256'] == field['rgbaSha256']
                   and loaded['detail'] == dict(field['detail'], status='loaded')
                   and math.isclose(loaded['depth'], field['value'])
                   and math.isclose(loaded['phaseRad'], field['phaseRad'])
                   and math.isclose(loaded['driftRadPerSec'], field['driftRadPerSec']),
                   camera=camera, field=field)
        trip.capture(name+'-'+label)
        return camera, field

    control, rigid = hold('rigid')
    modelled = upper_speed is None
    change = 'ice-slip 1' if modelled else f'upper-east-wind {upper_speed} m/s'
    trip.send(f'state {name}.level-{change}')
    trip.ready()
    camera, mixed = hold('shear')
    layer = sphere(camera, name)['sheet']
    if modelled:
        evidence = mixed['momentum']
        spin = evidence['spinRadPerSec']
        centre, quarter = rigid['profile']['radiusRatio'], rigid['profile']['thicknessRatio']/4
        ratio = (centre-quarter)/(centre+quarter)
        rate = (spin+rigid['driftRadPerSec'])*ratio**2-spin
        trip.check(name+' conserves axial angular momentum between the two heights',
                   evidence['slip'] == evidence['profiles'] == 1
                   and math.isclose(evidence['lowerRadiusM']/evidence['upperRadiusM'], ratio)
                   and math.isclose(mixed['upperDriftRadPerSec'], rate, rel_tol=1e-12)
                   and rate < rigid['driftRadPerSec'], evidence=evidence, expectedRate=rate)
    else:
        rate = rigid['driftRadPerSec'] * upper_speed / 150
    # Probe the unchanged lower half at the matching longitude.
    delta = math.degrees(rigid['phaseRad'] - rate*seconds)
    shifted = sample(math.remainder(lon+delta, 360))
    changed = difference(trip.folder, name+'-rigid', name+'-shear')
    trip.check(name+' separates upper motion from a missing upper wind',
               aligned(control, camera) and 'upperPhaseRad' not in rigid
               and 'upperPhaseRad' not in sphere(control, name)['sheet']
               and mixed['profile'] == rigid['profile'] and mixed['value'] == rigid['value']
               and mixed['rgbaSha256'] == rigid['rgbaSha256'] and mixed['detail'] == rigid['detail']
               and mixed['phaseRad'] == rigid['phaseRad']
               and all(math.isclose(f['upperDriftRadPerSec'], rate)
                       and math.isclose(f['upperPhaseRad'], math.remainder(seconds*rate, math.tau))
                       for f in (mixed, layer))
               and pair(rigid, shifted, mixed) and changed > 1,
               shifted=shifted, meanAbsoluteDifference=changed, input=change)

    comparison = 'shear'
    if coupled:
        trip.send(f'state {name}.level-ice-deformation 1')
        trip.ready()
        reference, original = camera, mixed
        comparison = 'flow'
        camera, mixed = hold(comparison)
        layer = sphere(camera, name)['sheet']
        probe = mixed['probe']
        changed = difference(trip.folder, name+'-shear', name+'-flow')
        trip.check(name+' shares one moving outline at both heights',
                   aligned(camera, reference) and 'flow' not in original
                   and all(original[k] == mixed[k] for k in ('rgbaSha256','detail','profile','value',
                                                              'driftRadPerSec','upperDriftRadPerSec'))
                   and layer['flow'] == mixed['flow']
                   and probe['lowerOpticalDepth'] == probe['upperOpticalDepth'] == probe['opticalDepth']
                   and changed > 1, meanAbsoluteDifference=changed)

    steps = []
    with trip.film('ice-'+name):
        trip.send(f'clock speed {speed}\nclock play')
        for _ in range(14):
            event = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])
            v = event['to']['applied']
            steps.append((v['epochSeconds'], v['sceneSerial'], sphere(v, name)['sheet']))
    trip.send('clock pause')
    trip.ready()
    trip.send(f'clock set {seconds}')
    trip.ready()
    back, restored = hold('rewind')
    residual = difference(trip.folder, name+'-'+comparison, name+'-rewind')
    trip.check(name+' returns to the same wind phases and pixels',
               aligned(camera, back) and restored == mixed and sphere(back, name)['sheet'] == layer
               and residual < 1, afterRewind=residual)

    below = pose(trip, at(layer['radiusRatio']-layer['thicknessRatio']), down, up)
    trip.capture(name+'-below')
    shadow(trip, name, sphere(below, name), normal, below)
    return layer, steps


# Giant has a calm upper half. The smaller world's upper half moves westward.
WINDS = [(0, 14400, 3600), (-90, 1800, 480)]


def shear(app, folder, tmp):
    return compare_winds(app, folder, tmp, WINDS)


def compare_winds(app, folder, tmp, winds, coupled=False):
    with recording_display(folder, tmp) as (env, log, _), (folder/'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        trip = Trip(app, folder, tmp, checks)
        for case, wind in zip(DECKS, winds, strict=True):
            seed, name, place, carrier, amount, opacity = case
            with trip.session(env, log, name, '--browse', '--no-session', gui=True, seed=seed):
                open_control(trip, name, place, carrier, amount, exposure=-2.5)
                layer, steps = exercise(trip, name, opacity, *wind, coupled=coupled)
            views = timings(trip, name)
            epochs = [v['epochSeconds'] for v in views]
            if coupled:
                motions = [s['flow'] for _,_,s in steps]
                trip.check(name+' changes shape during playback',
                           len({m['phaseRad'] for m in motions}) > 5
                           and len({(m['sineRad'], m['cosineRad']) for m in motions}) > 5,
                           first=motions[0], last=motions[-1])
            rates = (('phaseRad', 'driftRadPerSec'), ('upperPhaseRad', 'upperDriftRadPerSec'))
            trip.check(name+' advances both halves without reloading the scene',
                       len(set(epochs)) > 5 and epochs == sorted(epochs)
                       and len({v['sceneSerial'] for v in views} | {s for _, s, _ in steps}) == 1
                       and all(a[0] < b[0] for a, b in zip(steps, steps[1:]))
                       and all(sheet['rgbaSha256'] == layer['rgbaSha256']
                               and all(math.isclose(sheet[phase], math.remainder(t*layer[key], math.tau),
                                                    abs_tol=1e-9) for phase, key in rates)
                               for t, _, sheet in steps),
                       start=epochs[0], end=epochs[-1], samples=steps)
