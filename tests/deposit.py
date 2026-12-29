"""Compare body-fixed deposits with independent quadrature and signed face transfers."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

from loose_survey import COAST, MOON, disk_at, inspect

sys.path.insert(0, str(Path(__file__).resolve().parent/'terrain_guide'))
from survey_flux import check_grid


def integrated(target, offset):
    """Integrate all included cells using a fixed rule in the site's local frame."""
    sample = target['bodies.landscape-spacing']
    n, sphere = (sample['grid'][key] for key in ('side', 'referenceRadiusM'))
    deposit = target['bodies.loose-mass-area']['deposit']
    kg, extent, pitch = (deposit[key] for key in ('massKg', 'radiusM', 'cellM'))
    assert sample['value'] == pitch
    initial = np.array(target['bodies.loose-exchange']['exchange']['initialKg'], float).reshape(n, n)
    north, east = np.where(np.isfinite(initial))
    nodes, weights = np.polynomial.legendre.leggauss(32)
    x = (east[:, None, None] - n//2 + nodes[None, :]/2) * pitch/sphere
    y = (north[:, None, None] - n//2 + nodes[:, None]/2) * pitch/sphere
    angle = np.hypot(x, y)
    jac = np.sinc(angle/np.pi)
    # The survey moved north by offset metres. The deposit remains at
    # (0, -sin(offset/R), cos(offset/R)) in this site's local coordinates.
    a = offset/sphere
    delta2 = (x*jac)**2 + (y*jac + np.sin(a))**2 + (np.cos(angle)-np.cos(a))**2
    rim2 = (2*np.sin(.5*extent/sphere))**2
    density = 6 * np.maximum(0, 1-delta2/rim2)**5 / (np.pi*sphere**2*rim2)
    expected = kg * (.5*pitch)**2 * (weights @ (density*jac) @ weights)
    observed = initial[north, east]
    np.testing.assert_allclose(observed, expected, rtol=0, atol=kg*1.e-10)
    return float(np.max(abs(observed-expected))/kg)


def survey(folder, world, kg, extent, offset, life=False):
    folder.mkdir()
    row, = inspect(world, [*disk_at(world), f'deposit-mass {kg} kg', f'deposit-radius {extent} m',
                           'bulk-density 1200 kg/m3', 'friction 0', 'cohesion 0 Pa',
                           offset, 'report'], life, folder)
    report = (folder/'site.html').read_text()
    assert 'Tapered deposit' in report and 'Initial mass' in report and 'one trial pass' in report
    site = folder/'site.json'
    target = json.loads(site.read_text())['sample']['targets'][0]
    error = integrated(target, row['northM'])
    summary = check_grid(site)
    assert summary['movedKg'] > 0
    return dict(summary, centreKgM2=target['bodies.loose-mass-area']['value'],
                maxFractionError=error, captured=summary['stockKg']/kg)


def run(folder):
    folder.mkdir()
    cases = [('coast', COAST, 30000, 14), ('ice', MOON, 1000000000, 12000),
             ('mineral', (217, 'p2', 0, 0, 800000, 500000), 1000000000000, 160000)]
    checks = {}
    for name, world, kg, extent in cases:
        record = survey(folder/name, world, kg, extent, 0, life=name == 'coast')
        assert abs(record['captured']-1.) < 1.e-9
        checks[name] = record
    # All of this cap lies in the survey. The sea removes wet squares.
    shore = (5158, 'p3', 22.6957669, -151.4135428, 1200, 960)
    checks['shore'] = survey(folder/'shore', shore, 30000000, 640, 0)
    assert 0 < checks['shore']['captured'] < 1 and checks['shore']['squares'] < checks['coast']['squares']
    # Shift the survey, leaving the deposit fixed on the same meridian.
    moon = (*MOON[:4], 60000, MOON[-1])
    for offset in (1500, 6000):
        name = f'ice-{offset}'
        checks[name] = survey(folder/name, moon, 1000000000, 12000, offset)
    assert abs(checks['ice-1500']['captured']-1.) < 1.e-9
    assert 0 < checks['ice-1500']['centreKgM2'] < checks['ice']['centreKgM2']
    assert 0 < checks['ice-6000']['captured'] < .95 and checks['ice-6000']['centreKgM2'] == 0
    (folder/'checks.json').write_text(json.dumps(checks, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    run(parser.parse_args().output)
