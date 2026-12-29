"""Direct-beam checks for the Atmos systems v1 convective complex.

Read only the packet. Integrate the normalized Gaussian mixture along
parallel rays from a flat datum, with and without finite source distances.
"""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr


def read_packet(path):
    with ZipFile(path) as z:
        recipe = json.loads(z.read('recipe.json'))
        meta = json.loads(z.read('manifest.json'))
        cells = json.loads(z.read('cells.json'))
        sites = json.loads(z.read('exchange.json'))['sites']
        rows = np.frombuffer(z.read('gaussians.f32'), '<f4').reshape(meta['count'], 10).astype(float)
    if (recipe['tool'], recipe['version'], recipe['type']) != ('Atmos systems', 1, 3):
        raise ValueError('Expected Atmos systems v1 convective complex')
    layout = 'Float32 LE x,y,z metres, Cxx,Cxy,Cxz,Cyy,Cyz,Czz m², integrated extinction m².'
    if (not meta['format'].startswith(layout) or recipe['layers']['relief'] != 0
            or any(site['ground'] != 0 for site in sites)
            or not np.isfinite(rows).all() or np.any(rows[:, [4, 5, 7]] != 0)
            or np.any(rows[:, [3, 6, 8, 9]] <= 0)):
        raise ValueError('Expected flat terrain and positive diagonal kernels in SI units')
    cursor = 0
    for cell in cells:
        if not 0 <= cell['site'] < len(sites):
            raise ValueError('Unknown site')
        site = sites[cell['site']]
        if (cell['first'] != cursor or cell['count'] < 1
                or any(site[k] != cell[k] for k in ('x', 'z', 'pressure'))):
            raise ValueError('Site mapping or row range mismatch')
        cursor += cell['count']
    if not cursor or cursor != len(rows) or len({c['site'] for c in cells}) != len(cells):
        raise ValueError('Incomplete or repeated cell mapping')
    info = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), seed=recipe['seed'],
                minutes=recipe['minutes'], split=meta['split'], spanKm=meta['spanKm'],
                sites=len(sites), cells=len(cells), kernels=len(rows), integratedM2=rows[:, 9].sum())
    return info, rows


def integrate(x, z, rows, altitude, elevation, side):
    # Project along (c,s,0). The perpendicular coordinates are (sX-cY, Z).
    # Along the line the conditional normal has precision a and peak at h.
    c = side * np.cos(np.deg2rad(elevation)) if elevation != 90 else 0.
    s = np.sin(np.deg2rad(elevation))
    end = altitude / s
    tau = np.zeros((6, len(x)))  # full line, half line, segment, 3–5 sigma half lines
    for start in range(0, len(rows), 96):
        mx, my, mz, vx, _, _, vy, _, vz, w = rows[start:start+96].T
        dx = mx - x[:, None]
        var = s*s*vx + c*c*vy
        q = (s*dx-c*my)**2/var + (mz-z[:, None])**2/vz
        full = w*np.exp(-.5*q)/(2*np.pi*np.sqrt(var*vz))
        tau[0] += full.sum(axis=1)
        # Skip only terms already zero in double precision.
        i, j = np.nonzero(full)
        a = c*c/vx + s*s/vy
        h = (dx[i, j]*c/vx[j]+my[j]*s/vy[j])/a[j]
        lo = -h*np.sqrt(a[j])
        hi = (end-h)*np.sqrt(a[j])

        def add(k, fraction):
            tau[k] += np.bincount(i, full[i, j]*fraction, minlength=len(x))

        add(1, ndtr(-lo))
        add(2, np.where(lo > 0, ndtr(-lo)-ndtr(-hi), ndtr(hi)-ndtr(lo)))
        for k, radius in enumerate((3, 4, 5), start=3):
            # Intersect the forward ray with each Mahalanobis ellipsoid.
            # Retain the field's original density within the cutoff.
            edge = np.sqrt(np.maximum(0., radius**2-q[i, j]))
            add(k, np.maximum(0., ndtr(edge)-ndtr(np.maximum(lo, -edge))))
    if (np.min(tau) < 0 or np.max(tau[1]-tau[0]) > 1e-10 or np.max(tau[2:]-tau[1]) > 1e-10
            or np.max(tau[3:5]-tau[4:6]) > 1e-10):
        raise ValueError('Invalid optical depth ordering')
    return tau, (c, s), end


def numerical_chord(rows, x, z, direction, end):
    # Independent check in world coordinates, integrating extinction per metre.
    c, s = direction
    mx, my, mz, vx, _, _, vy, _, vz, w = rows.T
    density = w/np.sqrt((2*np.pi)**3*vx*vy*vz)
    dz2 = (mz-z)**2/vz

    def extinction(t):
        r2 = (x+t*c-mx)**2/vx + (t*s-my)**2/vy + dz2
        return np.dot(density, np.exp(-.5*r2))

    return quad(extinction, 0., end, epsabs=1e-10, epsrel=1e-10)[0]


def compare(reference, variant):
    error = np.abs(reference-variant)
    active = np.minimum(reference, variant) < .99
    return dict(active=int(active.sum()), mean=float(error.mean()),
                activeMean=float(error[active].mean()) if active.any() else None,
                activeP95=float(np.quantile(error[active], .95)) if active.any() else None,
                maximum=float(error.max()), over1pp=int((error > .01).sum()))


def audit(path):
    info, rows = read_packet(path)
    n, altitude = 64, 6000.
    axis = ((np.arange(n)+.5)/n-.5)*info['spanKm']*1000.
    x, z = (m.ravel() for m in np.meshgrid(axis, axis))
    info.update(grid=n, sourcePlaneM=altitude, directions={})
    for name, angle, sign in [('up', 90, 1), ('east42', 42, 1), ('west42', 42, -1)]:
        tau, direction, end = integrate(x, z, rows, altitude, angle, sign)
        whole, beam, plane, cut3, cut4, cut5 = np.exp(-tau)
        # Validate three chords spanning distinct optical depths at each angle.
        indices = [np.argmin(abs(tau[2]-target)) for target in (.1, 1., 10.)]
        errors = [abs(tau[2, i] - numerical_chord(rows, x[i], z[i], direction, end)) for i in indices]
        if max(errors) > 1e-8:
            raise ValueError('Finite ray does not match numerical integration')
        peak = np.argmax(cut3-beam)
        info['directions'][name] = dict(
            beamMean=float(beam.mean()), planeMean=float(plane.mean()), worstTauCheck=float(max(errors)),
            beamVsWhole=compare(beam, whole), planeVsBeam=compare(plane, beam),
            beamVs3Sigma=compare(beam, cut3), beamVs4Sigma=compare(beam, cut4),
            beamVs5Sigma=compare(beam, cut5),
            worst3Sigma=dict(xM=x[peak], zM=z[peak], beam=beam[peak], cut3=cut3[peak],
                             cut4=cut4[peak], cut5=cut5[peak]))
    return info


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 tests/atmos_transmission.py PATH_TO_CONVECTIVE_COMPLEX.zip')
    print(json.dumps(audit(Path(sys.argv[1])), indent=2, allow_nan=False))
