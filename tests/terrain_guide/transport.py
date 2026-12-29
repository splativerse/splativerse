"""Closed-chart debris transfer and a small two-output CPU surrogate.

All lengths are metres. The iteration is a relaxation step, not elapsed time.
Use scenarios only to interrogate the model. They are not climate observations.
"""

from typing import NamedTuple

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from denoiser import condition, forward


class Layer(NamedTuple):
    depth: float
    repose: float  # threshold in rise/run
    slip: float    # fraction of excess relief exchanged per step
    creep: float   # fraction of total relief exchanged per step


CASES = {
    "fixed": Layer(0, 0, 0, 0),
    "thin": Layer(.5, .35, .06, .005),
    "steep": Layer(6, .35, .06, 0),
    "mobile": Layer(6, .12, .06, .015),
    "creep": Layer(6, 0, 0, .04),
}
UNSEEN = Layer(2, .22, .04, .012)
PITCH = 64.


def transfer(height, layer, steps=12):
    """Return net deposited depth. Each internal edge transfers equal volumes.

    Use a four-neighbour stencil with no flux through the outer boundary.
    All exports from a cell share its finite stock before imports arrive.
    """
    if (not np.isfinite(layer).all() or min(layer) < 0 or layer.creep + layer.slip > .125
            or not np.isfinite(height).all() or steps < 0):
        raise ValueError("Invalid input for the bounded transport experiment")
    stock = np.full_like(height, layer.depth, dtype=float)
    bed = height - layer.depth
    pairs = [(np.s_[..., :-1, :], np.s_[..., 1:, :]),
             (np.s_[..., :, :-1], np.s_[..., :, 1:])]
    for _ in range(steps):
        z = bed + stock
        request = np.zeros_like(stock)
        flows = []
        for a, b in pairs:
            relief = z[a] - z[b]
            flux = layer.creep*relief + layer.slip*np.sign(relief)*np.maximum(0, abs(relief)-PITCH*layer.repose)
            request[a] += np.maximum(0, flux)
            request[b] += np.maximum(0, -flux)
            flows.append((a, b, flux))
        ratio = np.minimum(1, np.divide(stock, request, out=np.ones_like(request), where=request > 0))
        for a, b, flux in flows:
            moved = flux * np.where(flux > 0, ratio[a], ratio[b])
            stock[a] -= moved
            stock[b] += moved
    delta = stock - layer.depth
    assert stock.min() >= -1e-10
    assert np.max(np.abs(delta.sum(axis=(-1, -2)))) < 1e-9
    return delta


def conserve(delta, depth):
    """Project predicted net transfers onto nonnegative, equal-volume stock."""
    if not depth:
        return np.zeros_like(delta)
    # Orthogonal projection onto the simplex by subtracting a shared threshold.
    x = delta.reshape(-1, delta.shape[-1]*delta.shape[-2])
    u = -np.sort(-x, axis=1)
    shifts = (u.cumsum(1) - x.shape[1]*depth) / np.arange(1, x.shape[1]+1)
    last = (u > shifts).sum(1)-1
    stock = np.maximum(0, x-shifts[np.arange(len(x)), last, None])
    return stock.reshape(delta.shape)-depth


def inputs(parent, layer):
    """Only the even grid is supplied. Odd heights are never a conditioning input."""
    z = np.zeros((len(parent), 2*parent.shape[1]-1, 2*parent.shape[2]-1))
    z[:, ::2, ::2] = parent
    base, scale, feat = condition(z)
    padded = np.pad(base, ((0, 0), (2, 2), (2, 2)), mode="edge")
    patches = sliding_window_view(padded, (5, 5), axis=(1, 2))
    local = (patches.reshape(*base.shape, 25) - base[..., None])/scale[..., None]
    constants = np.broadcast_to(np.array(layer)/[6, .35, .06, .04], (*base.shape, 4))
    grade = np.broadcast_to(np.log1p(scale), base.shape)[..., None]
    x = np.concatenate((local, feat, constants, grade), axis=-1)
    return x.reshape(-1, x.shape[-1]), base, scale


def fit(heights):
    """Fit on complete training charts with both initial relief and material targets."""
    rng = np.random.default_rng(717)
    xs, ys = [], []
    for layer in CASES.values():
        x, base, scale = inputs(heights[:, ::2, ::2], layer)
        d = transfer(heights, layer)
        xs.append(x)
        ys.append(np.stack([(heights-base)/scale, d/max(.5, layer.depth)], -1).reshape(-1, 2))
    x, y = np.concatenate(xs), np.concatenate(ys)
    dims = [x.shape[1], 48, 32, 2]
    params = [v for a,b in zip(dims,dims[1:]) for v in
              (rng.normal(size=(a,b))/np.sqrt(a), np.zeros(b))]
    m, v = [[np.zeros_like(w) for w in params] for _ in range(2)]
    for step in range(1, 3501):
        j = rng.integers(len(x), size=512)
        a, b, prediction = forward(params, x[j])
        err = (prediction-y[j])/len(j)
        db = (err @ params[4].T)*(1-b*b)
        da = (db @ params[2].T)*(1-a*a)
        for k, g in enumerate((x[j].T@da, da.sum(0), a.T@db, db.sum(0), b.T@err, err.sum(0))):
            m[k] = .9*m[k] + .1*g
            v[k] = .999*v[k] + .001*g*g
            params[k] -= .002*m[k]/(1-.9**step)/(np.sqrt(v[k]/(1-.999**step))+1e-8)
    return params


def infer(params, x):
    # Avoid high per-call BLAS overhead on these narrow layers.
    a, b, c, d, e, f = params
    u = np.tanh(np.einsum("ik,kj->ij", x, a) + b)
    v = np.tanh(np.einsum("ik,kj->ij", u, c) + d)
    return np.einsum("ik,kj->ij", v, e) + f


def predict(params, parent, layer):
    # Material may change the redistribution, never the starting relief.
    x, base, scale = inputs(parent, CASES["fixed"])
    initial = base + infer(params, x)[:, 0].reshape(base.shape)*scale
    initial[:, ::2, ::2] = parent
    if not layer.depth:
        return initial, np.zeros_like(base)
    return initial, redistribution(params, parent, layer)


def redistribution(params, parent, layer):
    x, base, _ = inputs(parent, layer)
    y = infer(params, x).reshape(*base.shape, 2)
    delta = conserve(y[..., 1]*max(.5,layer.depth), layer.depth)
    assert np.max(abs(delta.sum(axis=(-1,-2)))) < 1e-9 and delta.min() >= -layer.depth
    return delta
