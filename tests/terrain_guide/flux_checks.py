"""Analytic controls plus optional paired 64 m coastal surveys, with no training."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from slope_flux import Layer
from relax import propose


def sweep():
    y, x = np.indices((5, 5)) - 2
    pitch, rho, sigma, g, mu, rate = 64., 1200., 600., 10., .12, .12
    summary = []
    for grade, cohesion in ((.15, 0.), (.15, 120.), (.15, 210.), (.10, 0.)):
        speed = rate*pitch*max(0., (grade-mu)/np.hypot(1, grade)-cohesion/(sigma*g))
        errors, old, revised = [], [], []
        for degrees in range(360):
            angle = np.deg2rad(degrees)
            direction = np.array([np.sin(angle), np.cos(angle)])
            z = -grade*pitch*(y*direction[0]+x*direction[1])
            layer, mass = Layer.start(z, np.ones_like(z, dtype=bool), sigma, rho, mu, cohesion, pitch, g)
            moved, faces = layer.step(mass, rate)
            # A uniform plane has zero net interior divergence, even while flowing.
            np.testing.assert_allclose(moved[1:-1, 1:-1], mass[1:-1, 1:-1], rtol=1e-14)
            np.testing.assert_allclose(mass, sigma*pitch**2*np.hypot(1, grade), rtol=1e-14)
            actual = np.array([f[2, 2] for f in faces]) / (rho*pitch**2)
            errors.append(np.linalg.norm(actual - direction*speed))
            revised.append(np.linalg.norm(actual))
            _, old_faces = propose(z, mu, cohesion/(sigma*g), rate)
            old.append(np.linalg.norm([face[2, 2] for _, _, face in old_faces]))
        assert max(errors) < 1.e-13
        summary.append(dict(grade=grade, cohesionPa=cohesion, expectedMm=1000*speed,
                            peakVectorErrorMm=1000*max(errors),
                            legacyActive=int(np.count_nonzero(old)),
                            fullActive=int(np.count_nonzero(revised)),
                            legacyAt0_30_45mm=[1000*old[i] for i in (0, 30, 45)]))
    return summary


def capped_sweep():
    # With only 30 kg/m² the same requested vector overdraws every donor.
    y, x = np.indices((5, 5)) - 2
    values, fractional = [], []
    for degrees in range(360):
        angle = np.deg2rad(degrees)
        direction = np.array([np.sin(angle), np.cos(angle)])
        z = -.15*64*(y*direction[0] + x*direction[1])
        layer, mass = Layer.start(z, np.ones_like(z, dtype=bool), 30., 1200., .12, 0., 64., 10.)
        moved, faces = layer.step(mass, .12)
        np.testing.assert_allclose(moved[1:-1, 1:-1], mass[1:-1, 1:-1], rtol=1.e-14)
        actual = np.array([f[2, 2] for f in faces])
        # Cardinal exports add as absolute face fluxes, even when their
        # vector magnitude is smaller than their sum.
        np.testing.assert_allclose(actual, direction*mass[2, 2]/abs(direction).sum(),
                                   atol=1.e-9, rtol=1.e-13)
        _, alternative = layer.step(mass, .12, fractional=True)
        vector = np.array([f[2, 2] for f in alternative])/mass[2, 2]
        expected = .12*(.15-.12)/np.hypot(1, .15)
        np.testing.assert_allclose(vector, expected*direction, atol=1.e-14)
        fractional.append(np.linalg.norm(vector))
        values.append(1000*np.linalg.norm(actual)/(1200*64**2))
    return dict(minMm=min(values), maxMm=max(values), diagonalToAxis=values[45]/values[0],
                fractionalDiagonalToAxis=fractional[45]/fractional[0])


def run(layer, first, n, budget, fractional=False):
    current = first
    totals = [np.zeros_like(first[a]) for a in (np.s_[:-1, :], np.s_[:, :-1])]
    worst = 0.
    for _ in range(n):
        current, exchanges = layer.step(current, budget/n, fractional=fractional)
        for total, kg in zip(totals, exchanges):
            total += kg
        assert np.isfinite(current).all() and current.min() >= 0 and not current[~layer.dry].any()
        worst = max(worst, abs(current.sum() - first.sum())/first.sum())
    assert worst < 1.e-13
    # Reconstruct the state independently from the signed shared faces.
    balance = first.copy()
    balance[:-1] -= totals[0]
    balance[1:] += totals[0]
    balance[:, :-1] -= totals[1]
    balance[:, 1:] += totals[1]
    np.testing.assert_allclose(balance, current, atol=1.e-6, rtol=1.e-13)
    return current, totals, worst


def controls():
    # A level upper surface stays level with nonuniform buried stock, and
    # an unsupported inventory must never silently supply zero mass.
    flat = np.zeros((2, 2))
    layer, initial = Layer.start(flat, flat == 0., [[0., 1.], [2., 3.]], 1000., 0., 0., 1., 10.)
    np.testing.assert_array_equal(layer.step(initial, .1)[0], initial)
    for invalid in (float('nan'), -1., None):
        try:
            Layer.start(flat, flat == 0., invalid, 1000., 0., 0., 1., 10.)
        except ValueError:
            continue
        raise AssertionError("Missing or invalid mass accepted")

    # A two-cell 100% slope. First pass transfers exactly half the mass,
    # then the depleted donor has too little weight to overcome cohesion.
    z = np.array([[1., 0.]])
    layer, initial = Layer.start(z, z >= 0, [[100., 0.]], 1000., 0., 450., 1., 10.)
    rate = .5*initial[0, 0]/(1000*(1/np.sqrt(2.) - .45))
    once, _ = layer.step(initial, rate)
    twice, _ = layer.step(once, rate)
    np.testing.assert_allclose(once, initial.sum()/2)
    np.testing.assert_array_equal(twice, once)
    after = layer.bed + layer.vertical(once)
    area, _ = layer.geometry(after)
    ratio = once[0, 0] / area[0, 0]
    assert 450./ratio > 10.*(after[0, 0]-after[0, 1])/area[0, 0] > 4.5

    # The peak has four downhill faces. Incoming mass cannot be spent
    # immediately. The empty, lower corners must remain empty on pass one.
    y, x = np.indices((5, 5)) - 2
    height = -(abs(y)+abs(x)).astype(float)
    peak = (height == 0)
    layer, mass = Layer.start(height, height <= 0, peak*5, 1500, 0., 0., 1., 10.)
    final, _ = layer.step(mass, .12)
    np.testing.assert_allclose(final, (height == -1)*1.25)

    peak_total = float(final.sum())

    # A closed gap separates two independent budgets. Vary both initial
    # mass and local receiving density and check non-symmetric rotations.
    rng = np.random.default_rng(653)
    z = rng.normal(size=(9, 13))
    dry = np.ones_like(z, bool)
    dry[:, 6] = False
    args = [z, dry, rng.uniform(0, 400, z.shape), rng.uniform(850, 1500, z.shape),
            rng.uniform(.025, .095, z.shape), rng.uniform(0, 50, z.shape)]
    reference = None
    for k in range(4):
        layer, initial = Layer.start(*(np.rot90(a, k) for a in args), 2., 10.)
        final, _, _ = run(layer, initial, 48, .48)
        final = np.rot90(final, -k)
        if reference is None:
            reference = final
            for side in (np.s_[:, :6], np.s_[:, 7:]):
                np.testing.assert_allclose(final[side].sum(), initial[side].sum(), rtol=1.e-13)
        np.testing.assert_allclose(final, reference, atol=1.e-9, rtol=1.e-13)
    return dict(donorKgM2AfterTransfer=ratio, resistanceAfterMps2=450./ratio,
                sharedPeakKg=peak_total, closedGap=True, quarterTurns=4)


def coast(folder, gravity, budget, fractional):
    results, changes, cropped, heights = {}, {}, {}, {}
    for name in ('west', 'east', 'control'):
        source = folder / (name + '.npz')
        with np.load(source) as data:
            z, cells = data['height'], data['cells']
            assert z.shape == (31, 31) and (z.flat[cells] > 0).all()
            if name == 'west':
                west = cells
            elif name == 'east':
                np.testing.assert_array_equal(cells, west + 30)
        # Same stated experiment on both coasts. Material is supported
        # only on original dry cells. The full dry domain can exchange.
        layer, initial = Layer.start(z, z > 0, 300., 1200., .04, 12., 64., gravity)
        estimates = {}
        for n in (96, 192, 384):
            final, (rows, cols), error = run(layer, initial, n, budget, fractional)
            change = 1000*layer.vertical(final-initial)
            estimates[n] = change
        if name in ('west', 'east'):
            # Identical closed footprint in map indices, independent samples.
            # Rebuild initial slope areas after moving the outer walls.
            y, x = np.unravel_index(cells, z.shape)
            if name == 'west':
                common = z[:-1, 1:]
                x -= 1
            else:
                common = z[1:, :-1]
                y -= 1
            heights[name] = common
            sub, original = Layer.start(common, common > 0, 300., 1200., .04, 12., 64., gravity)
            reduced, _, _ = run(sub, original, 384, budget, fractional)
            cropped[name] = 1000*sub.vertical(reduced-original)[y, x]
        # Count flux through all interfaces separating the original basin
        # from dry land outside it. Water is impermeable in this experiment.
        mask = np.zeros_like(z, int)
        mask.flat[cells] = 1
        net_kg = (rows*np.diff(mask, axis=0)).sum() + (cols*np.diff(mask, axis=1)).sum()
        np.testing.assert_allclose(net_kg, (final-initial).flat[cells].sum(), atol=1.e-6)
        changes[name] = change.flat[cells]
        results[name] = dict(sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                             cells=len(cells), dry=int(layer.dry.sum()),
                             changedBy1mm=int(np.count_nonzero(abs(changes[name]) >= 1.)),
                             netBasinKg=net_kg, maxRelativeMassError384=error,
                             peakInteriorChangeMm=float(abs(changes[name]).max()),
                             maxDiffMm96to192=float(abs(estimates[96]-estimates[192]).max()),
                             maxDiffMm192to384=float(abs(estimates[192]-change).max()))
    np.testing.assert_array_equal(heights['west'] > 0, heights['east'] > 0)
    results.update(budget=budget, fractional=fractional)
    results['maxSharedDomainChangeDiffMm'] = float(abs(cropped['west']-cropped['east']).max())
    results['maxShiftedChangeDiffMm'] = float(abs(changes['west']-changes['east']).max())
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origins', type=Path, help='Include face guide survey archives')
    parser.add_argument('--gravity', type=float, help='Common hypothetical gravity in m/s²')
    args = parser.parse_args()
    report = dict(sweep=sweep(), cappedSweep=capped_sweep(), controls=controls())
    assert report['sweep'][0]['legacyActive'] < report['sweep'][0]['fullActive'] == 360
    assert report['sweep'][-1]['fullActive'] == 0
    if args.origins:
        if args.gravity is None:
            parser.error("finite gravity required with --origins")
        # Normalize the second volume trial to the same initial flat-column
        # request as the fractional trial. Slopes and subsequent steps differ.
        matched = 24.*300./(1200.*64.)
        report.update(gravityMps2=args.gravity,
                      matchedVolume=coast(args.origins, args.gravity, matched, False),
                      volume=coast(args.origins, args.gravity, .96, False),
                      fractional=coast(args.origins, args.gravity, 24., True))
    print(json.dumps(report, allow_nan=False, indent=2))
