"""A CPU denoiser for the odd samples of a 2:1 interpolated terrain chart."""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def condition(z, fixed_scale=None):
    base = z.copy()
    base[:, 1::2, ::2] = 0.5 * (base[:, ::2, ::2][:, :-1] + base[:, ::2, ::2][:, 1:])
    base[:, :, 1::2] = 0.5 * (base[:, :, ::2][:, :, :-1] + base[:, :, ::2][:, :, 1:])
    dy, dx = np.gradient(base, axis=(1, 2))
    scale = np.maximum(0.001, np.sqrt(np.mean(dx**2 + dy**2, axis=(1, 2), keepdims=True)))
    if fixed_scale is not None:
        scale[:] = fixed_scale
    parity = np.indices(z.shape[1:]) % 2
    curv = [np.gradient(d, axis=ax) for d, ax in ((dy, 1), (dx, 2), (dy, 2))]
    feat = np.stack(
        [
            dx / scale,
            dy / scale,
            *[c / scale for c in curv],
            np.broadcast_to(parity[0], z.shape),
            np.broadcast_to(parity[1], z.shape),
        ],
        -1,
    )
    return base, scale, feat


def neighbors(x):
    return sliding_window_view(
        np.pad(x, ((0, 0), (1, 1), (1, 1)), mode="reflect"), (3, 3), axis=(1, 2)
    ).reshape(-1, 9)


def forward(params, x):
    a, b, c, d, e, f = params
    u = np.tanh(x @ a + b)
    v = np.tanh(u @ c + d)
    return u, v, v @ e + f


def train(height):
    """Hold out entire charts and learn the velocity of a cosine noise schedule."""
    rng = np.random.default_rng(61741)
    mask = np.ones(height.shape[1:], bool)
    mask[::2, ::2] = False
    n = len(height)
    train = n * 4 // 5
    base, scale, features = condition(height)
    factor = np.sqrt(np.mean((((height - base) / scale)[:train, mask]) ** 2))
    clean = (height - base) / scale / factor
    print("charts", n, "train", train, "scale", factor, flush=True)
    features = features.reshape(n, -1, 7)[:, mask.ravel()].reshape(-1, 7)
    patch = neighbors(clean).reshape(n, -1, 9)[:, mask.ravel()].reshape(-1, 9)
    valid = (
        neighbors(np.broadcast_to(mask, height.shape)).reshape(n, -1, 9)[:, mask.ravel()].reshape(-1, 9)
    )
    cut = train * mask.sum()

    def batch(count, test=False):
        idx = rng.integers(cut, len(patch), count) if test else rng.integers(cut, size=count)
        theta = rng.uniform(0.02, 1.55, (count, 1))
        c, s = np.cos(theta), np.sin(theta)
        eps = rng.normal(size=(count, 9)) * valid[idx]
        noisy = patch[idx] * c + eps * s
        # Learn velocity for the reverse trajectory, one output per fine site.
        return np.column_stack((features[idx], noisy, c, s)), (eps * c - patch[idx] * s)[:, 4:5]

    def weight(i, o):
        return rng.normal(size=(i, o)) / np.sqrt(i)

    params = [weight(18, 48), np.zeros(48), weight(48, 32), np.zeros(32), weight(32, 1), np.zeros(1)]

    def fit():
        m = [np.zeros_like(w) for w in params]
        v = [np.zeros_like(w) for w in params]
        for step in range(1, 2601):
            x, y = batch(512)
            h, g, p = forward(params, x)
            d = (p - y) / len(y)
            dg = (d @ params[4].T) * (1 - g * g)
            dh = (dg @ params[2].T) * (1 - h * h)
            for j, grad in enumerate((x.T @ dh, dh.sum(0), h.T @ dg, dg.sum(0), g.T @ d, d.sum(0))):
                m[j] = 0.9 * m[j] + 0.1 * grad
                v[j] = 0.999 * v[j] + 0.001 * grad**2
                params[j] -= 0.002 * m[j] / (1 - 0.9**step) / (np.sqrt(v[j] / (1 - 0.999**step)) + 1e-8)

    fit()
    x, y = batch(8192, True)
    p = forward(params, x)[-1]
    return (params, factor), dict(
        trainCharts=int(train),
        testCharts=int(n - train),
        parameters=sum(w.size for w in params),
        heldoutMse=float(np.mean((p - y) ** 2)),
        zeroMse=float(np.mean(y * y)),
    )


def generate(model, z, seed, field=None, fixed_scale=None):
    params, factor = model
    # One canonical chart. Same seed and coarse samples must give exact replay.
    b, r, f = condition(z[None], fixed_scale)
    mask = np.ones(z.shape, bool)
    mask[::2, ::2] = False
    next_x = (np.random.default_rng(seed).normal(size=z.shape) if field is None else field) * mask
    angles = np.linspace(1.55, 0, 17)
    inp = f[0][mask]
    keep = mask.ravel()
    for t, end in zip(angles, angles[1:]):
        pts = neighbors(next_x[None])[keep]
        cs = np.broadcast_to([np.cos(t), np.sin(t)], (len(pts), 2))
        v = forward(params, np.column_stack((inp, pts, cs)))[-1][:, 0]
        next_x[mask] = next_x[mask] * np.cos(t - end) - v * np.sin(t - end)
    return b[0] + next_x * r[0] * factor
