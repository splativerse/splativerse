"""Compare the graph's onset estimate with fluxes on rotated synthetic planes."""
import argparse
import json
from pathlib import Path

import numpy as np

from relax import propose
from slope_flux import Layer, derivative
from transport import PITCH


def check(row):
    """Rotate a tangent plane through the observed grade. Never extrapolate missing inputs."""
    fields = row['fields']
    keys = ('loose-mass-area', 'loose-bulk-density', 'loose-friction', 'loose-cohesion',
            'loose-resistance', 'slope-excess', 'loose-active')
    for key in keys:
        fact = fields[key]
        if fact['status'] != 'available':
            return dict(skipped=key, status=fact['status'])
        if key == 'loose-mass-area' and fact['value'] == 0:
            assert fields['loose-active']['value'] == 0
            return dict(skipped=key, status='empty')
    sigma, density, friction, cohesion, resistance, excess, active = (fields[k]['value'] for k in keys)
    gravity = np.hypot(row['slope-downhill'], row['slope-normal'])
    grade = row['site-grade']
    assert row['interface-phase'] == 'solid' and gravity > 0
    np.testing.assert_allclose(resistance, cohesion/sigma)
    np.testing.assert_allclose(grade, row['slope-downhill']/row['slope-normal'])
    assert (excess > 0) == bool(active)
    # Use the same pitch as the earlier experiment. Keep requests comfortably
    # below stock so the onset check is independent of the donor limit.
    rate = min(.01, sigma/(4*density*PITCH))
    y, x = np.indices((5, 5)) - 2
    old, current, error = [], [], []
    for angle in np.deg2rad(np.arange(360)):
        direction = np.array([np.sin(angle), np.cos(angle)])
        z = -PITCH*grade*(direction[0]*y + direction[1]*x)
        layer, mass = Layer.start(z, np.ones_like(z, bool), sigma, density,
                                  friction, cohesion, PITCH, gravity)
        remaining, faces = layer.step(mass, rate)
        np.testing.assert_allclose(remaining.sum(), mass.sum(), rtol=1.e-13)
        vector = np.array([f[2, 2] for f in faces])*gravity/(density*PITCH**3*rate)
        _, relative = layer.step(mass, rate, fractional=True)
        relative_vector = np.array([f[2, 2] for f in relative])*gravity/(mass[2, 2]*rate)
        error.extend(np.linalg.norm(v - excess*direction) for v in (vector, relative_vector))
        current.append(bool(np.linalg.norm(vector) > 0))
        assert current[-1] == bool(np.linalg.norm(relative_vector) > 0)
        request, _ = propose(z, friction, resistance/gravity, rate)
        old.append(bool(request[2, 2] > 0))
    assert all(v == bool(active) for v in current) and max(error) < 1.e-12
    return dict(graphExcessMps2=excess, active=bool(active), angles=len(current),
                oldDisagreements=old.count(not bool(active)), newDisagreements=0,
                peakVectorErrorMps2=max(error))


def compare(path):
    rows = json.loads(path.read_text())
    report = {name: [check(row) for row in cases] for name, cases in rows.items()}
    # A missing survey, a depleted donor and a material below onset are distinct.
    assert [x.get('status') for x in report['coast']] == [None, None, 'empty', 'unsupported', None]
    assert [x.get('status') for x in report['moon']] == ['unknown', None, None]
    assert [x['active'] for x in report['moon'][1:]] == [False, True]
    assert report['coast'][0]['active'] and report['coast'][1]['active']
    assert report['coast'][-1]['active'] and report['coast'][-1]['oldDisagreements'] > 0
    return report


def checked_layer(path):
    """Use an independent array calculation to check net change on every supported square."""
    target = json.loads(path.read_text())['sample']['targets'][0]
    def value(key):
        fact = target['bodies.'+key]
        assert fact['status'] == 'available'
        return fact['value']

    spacing = value('landscape-spacing')
    grid = target['bodies.landscape-spacing']['grid']
    assert grid['order'] == 'east then north from southwest'
    n = grid['side']
    height = np.array(grid['groundM']).reshape(n, n)
    y, x = np.abs(np.indices(height.shape)-n//2) + .5
    dry = np.hypot(x, y) <= n//2
    if grid['seaLevelM'] is not None:
        dry &= height > grid['seaLevelM']
    gravity = np.hypot(value('slope-normal'), value('slope-downhill'))
    result = target['bodies.loose-exchange']['exchange']
    sigma = value('loose-mass-area')
    if 'initialKg' in result:
        initial = np.array(result['initialKg'], dtype=float).reshape(n, n)
        np.testing.assert_array_equal(np.isnan(initial), ~dry)
        dy, dx = [derivative(height, dry, axis, spacing) for axis in (0, 1)]
        area = spacing**2 * np.hypot(1., np.hypot(dx, dy))
        loading = np.where(dry, initial / area, 0.)
        np.testing.assert_allclose(loading[n//2, n//2], sigma, rtol=1.e-12)
        sigma = loading
    layer, mass = Layer.start(height, dry, sigma, value('loose-bulk-density'),
                              value('loose-friction'), value('loose-cohesion'), spacing, gravity)
    after, faces = layer.step(mass, .25, fractional=True)
    assert result['order'] == grid['order']
    recorded = np.array(result['netKg'], dtype=float).reshape(n, n)
    np.testing.assert_array_equal(np.isnan(recorded), ~dry)
    np.testing.assert_allclose(result['stockKg'], mass.sum(), rtol=1.e-12)
    np.testing.assert_allclose(result['movedKg'], sum(abs(f).sum() for f in faces), rtol=1.e-12)
    assert value('loose-exchange') == recorded[n//2, n//2]
    # Avoid cancellation in large inventories when comparing small net changes.
    net = np.zeros_like(height)
    for axis, face in enumerate(faces):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (1, 1)
        net -= np.diff(np.pad(face, pad), axis=axis)
    scale = mass.max()*1.e-12
    np.testing.assert_allclose(net[dry], recorded[dry], atol=scale, rtol=1.e-12)
    np.testing.assert_allclose(after, mass+net, atol=scale, rtol=1.e-12)
    summary = dict(squares=int(dry.sum()), stockKg=result['stockKg'], movedKg=result['movedKg'],
                   maxDifferenceKg=float(np.max(abs(recorded[dry]-net[dry]))))
    return layer, mass, summary


def check_grid(path):
    return checked_layer(path)[2]


def crossing_check(folder):
    """Move the survey centre by one interval east and south at 135° W."""
    from scipy.ndimage import binary_erosion

    result, net = {}, {}
    for name in ('west', 'east'):
        path = folder/name/'site.json'
        result[name] = check_grid(path)
        site = json.loads(path.read_text())
        sample = site['sample']
        assert site['body'] == 'p3' and str(site['system']) == '5158'
        assert ('biosphere' not in site.get('systemParts', []) and sample['radius'] == 960
                and sample['seconds'] == 36000 and sample['resolutionM'] == 2)
        row = sample['targets'][0]
        assert row['bodies.landscape-spacing']['value'] == 64
        net[name] = np.array(row['bodies.loose-exchange']['exchange']['netKg'], float).reshape(31, 31)
    # A sample needs donors at distance one, and their gradients need
    # a further ring. Count only stencils fully supported in both charts.
    diff = abs(net['west'][:-1, 1:] - net['east'][1:, :-1])
    shared = np.isfinite(diff)
    for key in ('overlap', 'oneRing', 'twoRings'):
        assert shared.any()
        result[key] = dict(squares=int(shared.sum()), maxDifferenceKg=float(diff[shared].max()))
        shared = binary_erosion(shared)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path, help='inventory.json from loose_survey.py --inventory')
    parser.add_argument('--site', type=Path, help='Also check the exported site.json exchange grid')
    parser.add_argument('--crossings', type=Path, help='Directory from loose_survey.py --crossings')
    args = parser.parse_args()
    report = compare(args.inventory)
    if args.site:
        report['grid'] = check_grid(args.site)
    if args.crossings:
        report['crossings'] = crossing_check(args.crossings)
    print(json.dumps(report, allow_nan=False, indent=2))
