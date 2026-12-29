"""Compare the graph's onset estimate with fluxes on rotated synthetic planes."""
import argparse
import json
from pathlib import Path

import numpy as np

from relax import propose
from slope_flux import Layer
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path, help='inventory.json from loose_survey.py --inventory')
    print(json.dumps(compare(parser.parse_args().inventory), allow_nan=False, indent=2))
