"""Compare direct ice transmission along synthetic rays on a recorded deck journey.

Use the lower stock parcel. Pressure and ice mass fraction vary linearly
with rise between samples. Hold lateral depth constant at a thin test
value and at the observer's resolved probe. Excludes terrain relief, texture
variation along the path, lighting, scattering and renderer sampling.
Print one JSON record per world. Errors are absolute transmission differences.
Count individual rays whose error increases by more than 0.0001.
"""
import argparse
import json
from pathlib import Path

import numpy as np


def paths(bulk, bottom, top):
    # Elevation from the local horizontal. Both sweeps include the tangent.
    # Halfway to the bulk sphere and just outside the bottom test two
    # different path lengths in clear air before the first ice.
    width = top - bottom
    for view, eyes, sign in (
        ('below', [0.5*(bulk+bottom), bottom-.01*width], 1),
        ('insideUp', bottom + width*(np.arange(32)+.5)/32, 1),
        ('insideDown', bottom + width*(np.arange(32)+.5)/32, -1),
    ):
        for label, angles in [('steep', [45, 60, 75, 90]),
                              ('oblique', [5, 10, 15, 20, 28, 35, 40]),
                              ('grazing', [0, .125, .25, .5, 1, 2, 3, 4])]:
            eye, mu = np.meshgrid(eyes, sign*np.sin(np.radians(angles)))
            yield view, label, eye.ravel(), mu.ravel()


def depth(bulk, eye, mu, radii, fractions):
    """Column multiples through concentric constant-density shells.

    Use signed distance along the ray from closest approach. Clip each
    sphere's chord to the forward ray, stopping at the first bulk hit.
    Differencing nested lengths includes both legs of an unblocked chord.
    """
    start = eye*mu
    hit = (bulk-eye)*(bulk+eye) + start**2
    end = np.where((start < 0) & (hit >= 0), -np.sqrt(np.maximum(0, hit)), np.inf)
    half = np.sqrt(np.maximum(0, (radii-eye[:, None])*(radii+eye[:, None]) + start[:, None]**2))
    length = np.maximum(0, np.minimum(end[:, None], half) - np.maximum(start[:, None], -half))
    return np.sum(np.diff(length) * (fractions/np.diff(radii)), axis=1)


def check_chords():
    # For a shell spanning radii 4..6, the vertical fraction from radius 5
    # is half in either direction. Tangency at 4 misses the bulk sphere.
    eye = np.array([3, 5, 5, 4, 8, 8, 8], float)
    mu = np.array([1, -1, 1, 0, -np.sqrt(.75), -1, 1])
    expected = [1, .5, .5, np.sqrt(5), 2*np.sqrt(5), 1, 0]
    for count in (1, 4):
        result = depth(2, eye, mu, np.linspace(4, 6, count+1), np.full(count, 1/count))
        np.testing.assert_allclose(result, expected, atol=1e-7)


def parcel(fields):
    case = min(fields['bodies.column-ice-stock']['cases'], key=lambda c: c['iceKgM2'])
    z, p, ice = np.array([[row[k] for k in ('riseM', 'pressurePa', 'iceMassFraction')]
                          for row in case['levels']], float).T
    if (len(z) != 9 or not np.isfinite([z, p, ice]).all() or not np.all(np.diff(z) > 0)
            or not np.all(np.diff(p) < 0) or p[-1] <= 0 or np.any(ice < 0)
            or np.count_nonzero(ice) < 2):
        raise ValueError('Expected nine ordered pressure samples with at least two icy levels')
    gravity = fields['bodies.column-gravity']['value']
    mass = -np.diff(p) @ ((ice[1:]+ice[:-1])/2) / gravity
    np.testing.assert_allclose(mass, case['iceKgM2'], rtol=1e-10, atol=0)
    lo = max(0, np.flatnonzero(ice > 0)[0]-1)
    return case, z[lo:], p[lo:], ice[lo:]


def weights(z, p, ice, edges):
    # Exact pressure-weighted integral for each bin, splitting at every
    # crossed sample so the local pressure gradient is constant.
    cuts = np.unique(np.concatenate((z, edges)))
    q = np.interp(cuts, z, ice)
    mass = -np.diff(np.interp(cuts, z, p)) * (q[1:]+q[:-1])/2
    cumulative = np.r_[0, np.cumsum(mass)]
    return np.diff(cumulative[np.searchsorted(cuts, edges)]) / cumulative[-1]


def errors(ref, transmission):
    diff = np.abs(transmission-ref)
    return dict(mean=diff.mean(), p95=np.quantile(diff, .95), worst=diff.max())


def compare(column, derive_missing):
    fields = column['fields']
    sheet = fields['bodies.column-ice-sheet']
    reference = fields['bodies.column-radius']['value']
    case, z, p, ice = parcel(fields)
    # The pressure reference need not be the bulk radius. The old slab
    # is centred at the reported centroid in metres above that reference.
    if 'taper' in sheet:
        raise ValueError('This pressure-only comparison requires the deck without local taper')
    bulk = (reference + case['centroidM']) / sheet['radiusRatio']
    uniform = bulk*(sheet['radiusRatio'] + np.array([-.5, .5])*sheet['thicknessRatio'])
    edges = np.linspace(z[0], z[-1], 5)
    fractions = weights(z, p, ice, edges)
    bins = reference + edges
    source = 'recorded'
    if 'profile' in sheet:
        profile = sheet['profile']
        actual = bulk*(profile['radiusRatio'] + np.linspace(-.5, .5, 5)*profile['thicknessRatio'])
        values = np.array(profile['fractions'], float)
        if values.shape != (4,) or not np.all(values >= 0):
            raise ValueError('Expected four nonnegative depth fractions')
        np.testing.assert_allclose(actual, bins, rtol=0, atol=1e-6)
        np.testing.assert_allclose(values, fractions, rtol=0, atol=1e-9)
        bins, fractions = actual, values
    elif derive_missing:
        source = 'derived'
    else:
        raise ValueError('Missing sheet profile. Use --derive-missing for a pre-profile recording.')
    local = sheet['probe']['resolvedDepth']
    if not (np.isfinite(local) and local > 0 and bulk < bins[0] and bulk < uniform[0] < uniform[1]):
        raise ValueError('Expected a positive resolved depth and two bands above the bulk sphere')

    # Refine each pressure interval independently, preserving all knots and
    # the total mass. Each sub-shell gets the same pressure drop within
    # an interval and the mean of its two endpoint ice fractions.
    fine = []
    for n in (128, 512):
        rises = np.r_[np.linspace(z[:-1], z[1:], n, endpoint=False).T.ravel(), z[-1]]
        q = np.interp(rises, z, ice)
        mass = np.repeat(-np.diff(p)/n, n) * (q[1:]+q[:-1])/2
        fine.append((reference+rises, mass/mass.sum()))
    models = [*fine, (uniform, np.ones(1)), (bins, fractions)]
    for radii, mass in models:
        vertical = depth(bulk, np.array([bulk]), np.ones(1), radii, mass)
        np.testing.assert_allclose(vertical, [1.], rtol=1e-9)

    results = []
    for view, angle, eye, mu in paths(bulk, reference+z[0], reference+z[-1]):
        depths = np.array([depth(bulk, eye, mu, *model) for model in models])
        for calibration, tau in [('thin', .02), ('probe', local)]:
            coarse, ref, slab, binned = np.exp(-tau*depths)
            drift = np.abs(coarse-ref).max()
            if drift > 1e-4:
                raise ValueError(f'Unconverged reference for {view} {angle} ({drift:g})')
            results.append(dict(view=view, angle=angle, rays=len(eye), calibration=calibration,
                                tau=tau, meanTransmission=ref.mean(), refinementMax=drift,
                                uniform=errors(ref, slab), profile=errors(ref, binned),
                                worse=int(np.sum(abs(binned-ref) > abs(slab-ref)+1e-4))))
    return dict(world=f"{column['system']}/{column['frame']}", source=source,
                uniformRiseM=(uniform-reference).tolist(), profileRiseM=(bins-reference).tolist(),
                fractions=fractions.tolist(), results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('journey', type=Path, help='Directory from ./splat journey deck')
    parser.add_argument('--derive-missing', action='store_true',
                        help='Estimate absent four-bin profiles from archived levels')
    args = parser.parse_args()
    check_chords()
    with (args.journey/'checks.jsonl').open() as log:
        checks = list(map(json.loads, log))
    readings = [row for row in checks if 'column' in row]
    columns = [row['column'] for row in readings]
    if (not all(row['passed'] for row in checks) or len(columns) != 2
            or {col['frame'] for col in columns} != {'p5', 'p1'}):
        parser.error('Need passing checks with one column on each world')
    for row, column in zip(readings, columns, strict=True):
        profile = column['fields']['bodies.column-ice-sheet'].get('profile')
        if profile is not None:
            body, = (item for item in row['camera']['distant']['spheres'] if item['id'] == column['frame'])
            loaded = body['sheet']
            if loaded['status'] != 'loaded' or 'fractions' not in loaded:
                parser.error(f"{column['frame']} has a provider profile but Ray did not load it")
            for key in ('radiusRatio', 'thicknessRatio', 'fractions'):
                np.testing.assert_allclose(loaded[key], profile[key], rtol=1e-10, atol=1e-12)
        print(json.dumps(compare(column, args.derive_missing), allow_nan=False))


if __name__ == '__main__':
    main()
