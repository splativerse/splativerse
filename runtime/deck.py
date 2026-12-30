"""Approach a resolved atmospheric band without landing on the gas envelope."""
import math
import time

from .exploration import Trip, same_view
from .layers import GIANT, column, matches_span, open_control, sphere, timings
from .program_capture import recording_display
from .recovery import rendered


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def offset(a, b, scale):
    return [x + scale*y for x, y in zip(a, b, strict=True)]


def local(body, normal):
    # The zero meridian follows the scene's shortest rotation of +Y to
    # the pole, then turns east by turnDeg. The mask drifts independently.
    x, y, z = pole = body['axis']
    zero = [0, 0, -1] if y < -1+1e-12 else [-x*z/(1+y), -z, 1-z*z/(1+y)]
    east = [y*zero[2]-z*zero[1], z*zero[0]-x*zero[2], x*zero[1]-y*zero[0]]
    lat = math.degrees(math.asin(max(-1, min(1, dot(normal, pole)))))
    lon = math.degrees(math.atan2(dot(normal, east), dot(normal, zero)))
    return lat, math.remainder(lon-body['turnDeg'], 360)


def pose(trip, position, forward, up, duration=0):
    numbers = [*position, *forward, *up, 24, duration]
    command = 'ray pose ' + ' '.join(f'{v:.15f}' for v in numbers)
    trip.send(command)
    time.sleep(duration + .25)
    for _ in range(30):
        camera = rendered(trip)
        if camera['navigation'] != 'journey' and math.dist(camera['position'], position) < .01:
            return camera
        time.sleep(.1)
    raise ValueError(f'Pose missed by {math.dist(camera["position"],position):g} scene units')


def centre(folder, label):
    from PIL import Image, ImageStat
    with Image.open(folder/(label+'.png')) as image:
        x, y = image.width//2, image.height//2
        return ImageStat.Stat(image.convert('RGB').crop((x-4, y-4, x+4, y+4))).mean


def local_span(layer, probe):
    """Check the provider's local support against the optical centroid."""
    mid, width = layer['radiusRatio'], layer['thicknessRatio']
    inset = probe['insetFraction']
    lo, hi = probe['baseRadiusRatio'], probe['topRadiusRatio']
    centre = sum((2*i+1)*f/8 for i,f in enumerate(layer['fractions']))
    if not (0 <= inset <= layer['taper'] and lo < hi
            and math.isclose(hi-lo, width*(1-inset), abs_tol=1e-12, rel_tol=0)
            and math.isclose(lo+centre*(hi-lo), mid+width*(centre-.5), abs_tol=1e-12, rel_tol=0)):
        raise ValueError('Local support changed the column centroid or exceeded its bounds')
    return lo, hi


def transmission(trip, name, body, normal):
    # Sample independent provider directions along the slanted light
    # path. Filtering and block compression affect the displayed result.
    layer = body['sheet']
    sun = body['lightTowardWorld']
    mu = dot(normal, sun)
    width, mid = layer['thicknessRatio'], layer['radiusRatio']
    shares = layer.get('fractions', [.25]*4)
    cuts = [math.sqrt((mid+width*(i/4-.5))**2 - 1 + mu*mu)-mu for i in range(5)]
    start, end = cuts[0], cuts[-1]
    step = (end-start)/8
    samples = []
    depth = 0.
    for i in range(8):
        a = start+i*step
        point = offset(normal, sun, a+.5*step)
        unit = [x/math.hypot(*point) for x in point]
        field = column(trip, name, local(body, unit))['fields']['bodies.column-ice-sheet']
        if (not matches_span(layer, field) or layer.get('taper') != field.get('taper')
                or field['detail']['rgbaSha256'] != layer['detail']['rgbaSha256']):
            raise ValueError('The sampled pattern changed during the light path')
        # Slant distance in each radial quarter, clipped to this probe.
        probe = field['probe']
        local_cuts, active = cuts, width
        if 'taper' in layer:
            base, top = local_span(layer, probe)
            active = top-base
            local_cuts = [math.sqrt((base+active*i/4)**2 - 1 + mu*mu)-mu for i in range(5)]
        if 'upperPhaseRad' in layer:
            densities = [probe['lowerResolvedDepth']]*2 + [probe['upperResolvedDepth']]*2
        else:
            densities = [probe['resolvedDepth']]*4
        depth += sum(4*f*d*max(0., min(a+step, hi)-max(a, lo))
                     for f, d, lo, hi in zip(shares, densities, local_cuts[:-1], local_cuts[1:], strict=True))/active
        samples.append(probe)
    return math.exp(-depth), samples


def approach(trip, name, opacity, taper=None):
    trip.send(f'state {name}.level-ice-extinction {opacity} m2/kg')
    trip.ready()
    if taper is not None:
        trip.send(f'state {name}.level-ice-taper {taper}')
        trip.ready()
    start = rendered(trip)
    body = sphere(start, name)
    layer = body['sheet']
    centre_xyz = body['center']
    r = body['radius']
    width, mid = layer['thicknessRatio'], layer['radiusRatio']
    eye = start['position']
    down = [(c-p)/math.dist(eye, centre_xyz) for c,p in zip(centre_xyz, eye, strict=True)]
    up = start['up']
    normal = [-v for v in down]
    direction = local(body, normal)
    point = column(trip, name, direction)
    inspected = rendered(trip)
    field = point['fields']['bodies.column-ice-sheet']
    tau = field['probe']['opticalDepth']
    trip.check('Probe the band beneath the actual observer',
               point['seconds'] == start['epochSeconds'] and point['frame'] == name
               and same_view(start, inspected) and start['sceneSerial'] == inspected['sceneSerial']
               and start['epochSeconds'] == inspected['epochSeconds']
               and field['rgbaSha256'] == layer['rgbaSha256'] and tau > 0
               and layer['detail'] == dict(field['detail'], status='loaded')
               and dot(normal, body['lightTowardWorld']) > 0
               and layer.get('taper') == field.get('taper') == taper
               and matches_span(layer, field)
               and mid-width/2 > 1 and 'anchor' not in point,
               column=point, camera=start, afterInspection=inspected,
               thicknessM=width*r*start['distant']['metresPerUnit'])

    def at(ratio):
        return offset(centre_xyz, normal, ratio*r)

    # Slow down near the planet and look across the band before crossing
    # it at nadir. Keep both sides of the crossing in the same recording.
    # Use identical physical camera holds for a profile and its uniform
    # fallback, even though their optical boundaries differ.
    route = field.get('profile', field)
    mid, width = route['radiusRatio'], route['thicknessRatio']
    above, below = at(mid + width), at(mid - width)

    def look(position, degrees, label):
        # Sweep from grazing to oblique so gaps and shadow displacement
        # remain visible even when the nadir column is opaque.
        angle = math.radians(degrees)
        forward = offset([math.cos(angle)*x for x in up], normal, math.sin(angle))
        pose(trip, position, forward, normal, 1)
        capture(label)

    def capture(label):
        trip.capture(name+'-'+label)

    with trip.film('ice-' + name):
        pose(trip, at(1.025), down, up, 3)
        pose(trip, at(mid + width*12), down, up, 2)
        pose(trip, above, up, normal, 2)
        capture('approach')
        look(above, -28, 'across')
        pose(trip, above, down, up, 1)
        capture('above')
        within = pose(trip, at(mid), down, up, 2)
        capture('inside')
        low = pose(trip, below, down, up, 2)
        capture('below')
        pose(trip, below, up, normal, 1)
        capture('horizon')
        look(below, 28, 'underside')
    trip.check('Keep the same field from orbit to the underside',
               all(sphere(v,name)['sheet'] == layer and v['sceneSerial'] == start['sceneSerial']
                   for v in (within, low)), within=within, below=low)

    shadow(trip, name, body, normal, low)
    return body, point['fields']


def shadow(trip, name, body, normal, low):
    """Compare slanted transmission to the same surface with the layer disabled."""
    expected, samples = transmission(trip, name, body, normal)
    trip.send(f'state {name}.level-ice-extinction 0 m2/kg')
    trip.ready()
    control = pose(trip, low['position'], low['forward'], low['up'])
    trip.capture(name+'-clear')
    a, b = centre(trip.folder, name+'-below'), centre(trip.folder, name+'-clear')
    ratio = sum((i/j)**2.2 for i, j in zip(a,b,strict=True))/3 if min(b) > 0 else None
    trip.check('Measure the shadow under the band at fixed exposure',
               'sheet' not in sphere(control,name) and control['exposureMode'] == low['exposureMode'] == 'fixed'
               and control['exposureStops'] == low['exposureStops']
               and math.dist(control['position'],low['position']) < .01
               and control['epochSeconds'] == low['epochSeconds']
               and control['focalLengthMm'] == low['focalLengthMm']
               and sphere(control,name)['picture'] == body['picture']
               and math.dist(control['forward'],low['forward']) < 1e-6
               and min(b) > 5 and max(b) < 223 and min(a) > 5 and abs(ratio-expected) < .06,
               shadow=a, clear=b, expected=expected, measured=ratio, probes=samples, camera=control)


GROUND = (276, 'p1', 'globe', ['molar-mass 28 g/mol'], .003, 20)
DECKS = (GIANT, GROUND)


def deck(app, folder, tmp, taper=None, wind_source=None):
    with recording_display(folder, tmp) as (env, log, _), (folder/'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        trip = Trip(app, folder, tmp, checks)
        for seed, name, place, carrier, amount, opacity in DECKS:
            with trip.session(env, log, name, '--browse', '--no-session', gui=True, seed=seed):
                open_control(trip, name, place, carrier, amount, wind_source=wind_source)
                body, fields = approach(trip, name, opacity, taper)
                sheet = fields['bodies.column-ice-sheet']
                wind = sheet.get('ascentWind', {})
                trip.check('Confirm the requested wind reached the rendered cloud',
                           wind.get('method') == wind_source
                           and math.isclose(body['sheet']['driftRadPerSec'], sheet['driftRadPerSec'])
                           and (not wind_source or math.isclose(sheet['driftRadPerSec'],
                                                              wind['speedMps']/wind['speedRadiusM'])),
                           wind=wind, driftRadPerSec=sheet['driftRadPerSec'])
            check_crossing(trip, name, body, fields)


def check_crossing(trip, name, body, fields):
    views = timings(trip, name)
    layer = body['sheet']
    heights = [(math.dist(v['position'],body['center'])/body['radius']-layer['radiusRatio'])
               /layer['thicknessRatio'] for v in views]
    # All descent poses follow the same radial column at a frozen
    # epoch. Count frames inside the local cloud, even if its top
    # and base both fall between two full-profile interfaces.
    lo, hi = -.5, .5
    if 'taper' in layer:
        lo, hi = ((r-layer['radiusRatio'])/layer['thicknessRatio']
                  for r in local_span(layer, fields['bodies.column-ice-sheet']['probe']))
    inside = sum(lo < h < hi for h in heights)
    # Count the largest recorded step during entry, passage and
    # exit, including any jump that skips a whole boundary.
    steps = [a-b for a,b in zip(heights, heights[1:]) if min(a,b) <= .75]
    trip.check('Record a continuous pass through both boundaries',
               heights[0] > 1 and heights[-1] < -.5 and inside >= 15
               and min(steps) >= -1e-6 and max(steps) < .25*(hi-lo)
               and min(heights) > (1-layer['radiusRatio'])/layer['thicknessRatio'],
               inside=inside, largestStepWidths=max(steps)/(hi-lo))
