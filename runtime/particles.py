"""Compare two equal-mass ice populations using the usual column, scene and clock."""
import math

from .layers import GIANT, column, compare, run_layers


def subdivide(trip, name, lens):
    trip.send(f'state {name}.level-ice-retained 0.5\nstate {name}.level-ice-particles 1000000 1/m2')
    trip.ready()
    trip.send(f'ray lens {lens} 25 0')
    initial, coarse = compare(trip, name, name+'-coarse')
    before = column(trip, name)['fields']
    trip.send(f'state {name}.level-ice-particles 8000000 1/m2')
    trip.ready()
    trip.send(f'ray lens {lens} 25 0')
    updated, loaded = compare(trip, name, name+'-before')
    after = column(trip, name)['fields']
    supply = before['bodies.column-ice-supply']
    a, b = (facts['bodies.column-ice-optics'] for facts in (before, after))
    fine = after['bodies.column-ice-sheet']
    trip.check(name + ' holds supply and pattern fixed while halving particle radius',
               math.dist(initial['position'], updated['position']) < .01
               and math.dist(initial['forward'], updated['forward']) < 1e-6
               and all(initial[k] == updated[k] for k in ('exposureMode','exposureStops','focalLengthMm'))
               and loaded == fine
               and supply == after['bodies.column-ice-supply']
               and all(f['optics']['method'] == 'spheres'
                       and f['optics']['retainedKgM2'] == f['optics']['lostKgM2'] == supply['value']/2
                       for f in (a, b))
               and math.isclose(a['optics']['radiusM'], 2*b['optics']['radiusM'])
               and math.isclose(2*a['value'], b['value'])
               and math.isclose(2*coarse['value'], fine['value'])
               and coarse['rgbaSha256'] == fine['rgbaSha256'] and coarse['detail'] == fine['detail'],
               supplyKgM2=supply['value'], coarse=a, fine=b)
    return updated, loaded


def particles(app, folder, tmp):
    run_layers(app, folder, tmp, [(*GIANT[:-1], None),
                                  (276, 'p1', 'globe', ['molar-mass 28 g/mol'], .003, None)], subdivide=subdivide)
