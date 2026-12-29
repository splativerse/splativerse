"""Compare direct transmission of alternative Atmos v1 fits of the same voxels.

Optional lab diagnostic. No calls to the Atmos renderer or generator.
"""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr


def read(path):
    with ZipFile(path) as packet:
        m = json.loads(packet.read('manifest.json'))
        if (m['tool'], m['version']) != ('Atmos', 1):
            raise ValueError('Expected Atmos v1')
        n = m['resolution']
        if n < 2 or m['count'] < 0:
            raise ValueError('Invalid volume dimensions')
        volume = np.frombuffer(packet.read('extinction.f32'), '<f4').reshape(n, n, n).T.astype(float)
        rows = np.frombuffer(packet.read('gaussians.f32'), '<f4').reshape(m['count'], 10).astype(float)
    origin, step = (np.asarray(m['grid'][k], float) for k in ('origin', 'step'))
    if (origin.shape != (3, ) or step.shape != (3, ) or not np.isfinite(volume).all()
            or np.any(volume < 0) or not np.isfinite(rows).all()
            or np.any(rows[:, 9] <= 0) or np.any(step <= 0) or not np.isfinite([origin, step]).all()
            or not np.isclose(volume.sum()*step.prod(), rows[:, 9].sum(), rtol=1e-6, atol=0)):
        raise ValueError('Check dimensions, extinction and integrated weights')
    return m, origin, step, volume, rows


def voxel_depth(volume, origin, step, start, end):
    # Split a finite ray wherever it crosses a voxel face. Between crossings
    # one midpoint lookup gives the exact piecewise constant integral.
    a, v = (start-origin)/step, (end-start)/step
    faces = np.arange(len(volume)+1)
    t = np.zeros((len(a), 3, len(faces)))
    np.divide(faces-a[:, :, None], v[:, :, None], out=t, where=v[:, :, None] != 0)
    cuts = np.sort(np.clip(t.reshape(len(a), -1), 0, 1), axis=1)
    cuts = np.pad(cuts, ((0, 0), (1, 1)), constant_values=(0, 1))
    mid = (cuts[:, 1:]+cuts[:, :-1])*.5
    ijk = np.floor(a[:, None, :] + mid[:, :, None]*v[:, None, :]).astype(int)
    valid = ((ijk >= 0) & (ijk < len(volume))).all(axis=2)
    density = np.zeros_like(mid)
    density[valid] = volume[tuple(ijk[valid].T)]
    return np.linalg.norm(end-start, axis=1)*(density*np.diff(cuts)).sum(axis=1)


def mixture_depth(rows, start, end):
    # Whiten each segment with the inverse Cholesky factor of its kernel.
    # Integrate the 1D normal between the endpoints at fixed impact parameter.
    cov = rows[:, [[3, 4, 5], [4, 6, 7], [5, 7, 8]]]
    lower = np.linalg.cholesky(cov)
    inv = np.linalg.inv(lower)
    mass = rows[:, 9]/(2*np.pi*np.prod(np.diagonal(lower, axis1=1, axis2=2), axis=1))
    result = np.zeros(len(start))
    for i in range(0, len(start), 128):
        part = slice(i, i+128)
        v = end[part]-start[part]
        delta = start[part, None, :]-rows[None, :, :3]
        a = np.einsum('kij,bkj->bki', inv, delta)
        d = np.einsum('kij,bj->bki', inv, v)
        length = np.linalg.norm(d, axis=2)
        d /= length[:, :, None]
        lo = np.einsum('bki,bki->bk', a, d)
        transverse = a-lo[:, :, None]*d
        r2 = np.einsum('bki,bki->bk', transverse, transverse)
        # Mirror positive intervals into the negative tail to avoid 1 - 1.
        hi = lo+length
        fraction = ndtr(np.minimum(hi, -lo))-ndtr(np.minimum(lo, -hi))
        result[part] = np.linalg.norm(v, axis=1)*(mass*np.exp(-.5*r2)*fraction/length).sum(axis=1)
    return result


def paths(origin, step, volume, sun):
    width = step*len(volume)
    centre = origin+.5*width
    # A common orthographic screen. The solar screen spans the projected box.
    u, b = np.meshgrid((np.arange(48)+.5)/48-.5, (np.arange(48)+.5)/48-.5)
    u, b = u.reshape(-1, 1), b.reshape(-1, 1)
    span = np.linalg.norm(width)
    mid = centre + u*[width[0], 0, 0] + b*[0, width[1], 0]
    yield 'front', mid-[0, 0, span], mid+[0, 0, span]
    c, s = np.cos(np.deg2rad(sun)), np.sin(np.deg2rad(sun))
    axis = np.array([s, c, 0])
    mid = centre + u*[0, 0, width[2]] + b*axis*np.dot(width, abs(axis))
    sunward = span*np.array([-c, s, 0])
    yield 'sun', mid-sunward, mid+sunward
    # A lamp inside the grid, with short and long paths in all directions.
    lamp = origin + step*(np.array([len(volume)//2, round(.55*(len(volume)-1)), len(volume)//2])+.5)
    y = 2*b
    angle = 2*np.pi*u
    r = np.sqrt(1-y*y)
    direction = np.hstack((r*np.cos(angle), y, r*np.sin(angle)))
    for length in (1, 8):
        end = lamp + direction*length*min(step)
        yield f'lamp{length}', np.broadcast_to(lamp, end.shape), end


    # The centre can be opaque in every direction. Also distribute lights
    # over the occupied voxels, choosing by index before consulting any fit.
    occupied = np.argwhere(volume > 0)
    if len(occupied):
        index = ((np.arange(48)+.5)*len(occupied)/48).astype(int)
        lamps = origin + (occupied[index]+.5)*step
        start = np.repeat(lamps, 48, axis=0)
        # Each lamp gets 48 equal-area directions on a Fibonacci sphere.
        y = (np.arange(48)[:, None]+.5)/24-1
        angle = np.arange(48)[:, None]*np.pi*(3-np.sqrt(5))
        r = np.sqrt(1-y*y)
        direction = np.hstack((r*np.cos(angle), y, r*np.sin(angle)))
        yield 'distributed', start, start+np.tile(direction, (48, 1))*min(step)


def quadrature(rows, start, end):
    # Independent check in world units, without whitening or projection.
    cov = rows[:, [[3, 4, 5], [4, 6, 7], [5, 7, 8]]]
    precision = np.linalg.inv(cov)
    amplitude = rows[:, 9]/np.sqrt((2*np.pi)**3*np.linalg.det(cov))
    length = np.linalg.norm(end-start)
    direction = (end-start)/length

    def density(t):
        delta = start + t*direction - rows[:, :3]
        q = np.einsum('ki,kij,kj->k', delta, precision, delta)
        return amplitude @ np.exp(-q*.5)

    return quad(density, 0, length, epsabs=1e-10, epsrel=1e-10)[0]


def evaluate(files):
    base, origin, step, volume, _ = read(files[0])
    beams = [(key, a, b, np.exp(-voxel_depth(volume, origin, step, a, b)))
             for key, a, b in paths(origin, step, volume, base['params']['sun'])]
    for path in files:
        m, o, h, field, rows = read(path)
        if (m['seed'] != base['seed'] or m['params'] != base['params']
                or not np.array_equal(o, origin) or not np.array_equal(h, step)
                or not np.array_equal(field, volume)):
            raise ValueError('Expected fits of the same field')
        for key, a, b, ref in beams:
            depth = mixture_depth(rows, a, b)
            part = slice(None, None, 191)
            x, y = a[part], b[part]
            mid = (x+y)/2
            for check in (mixture_depth(rows, y, x),
                          mixture_depth(rows, x, mid)+mixture_depth(rows, mid, y)):
                np.testing.assert_allclose(check, depth[part], rtol=1e-9, atol=1e-10)
            if key in ('distributed', 'lamp1', 'lamp8'):
                i = np.argmin(abs(depth-1))
                np.testing.assert_allclose(depth[i], quadrature(rows, a[i], b[i]), atol=1e-9, rtol=1e-9)
            yield path, len(rows), key, ref, np.exp(-depth)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fits', type=Path, nargs='+', help='Atmos v1 ZIPs of the same field')
    for path, count, name, ref, fit in evaluate(parser.parse_args().fits):
        delta = abs(ref-fit)
        print(json.dumps(dict(fit=path.name, kernels=count, beam=name, rays=len(ref),
                              reference=ref.mean(), mean=delta.mean(),
                              p95=np.quantile(delta, .95), worst=delta.max()), allow_nan=False))
