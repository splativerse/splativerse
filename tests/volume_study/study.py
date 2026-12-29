"""One-shot CPU comparison of a learned update and direct fits on Atmos v1 fixtures."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import atmos_chords as chords

TRAIN = ('cloud-onset-101', 'lift-35-101')
TEST = ('marine-layer-509', 'marine-layer-1729', 'dry-boundary-1729')
TRI = np.tril_indices(3)
COV = [[3, 4, 5], [4, 6, 7], [5, 7, 8]]
DIAG = [3, 5, 8]
CLOCK = time.perf_counter


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(directory):
    lib = Path(directory) / 'fit.so'
    subprocess.run(['g++', '-std=c++17', '-O3', '-ffp-contract=off', '-Wall', '-Wextra',
                    '-fPIC', '-shared', str(HERE / 'fit.cpp'), '-o', str(lib)],
                   env=dict(os.environ, TMPDIR=directory), check=True)
    fn = ctypes.CDLL(str(lib)).fit
    flat = np.ctypeslib.ndpointer(np.float32, flags='C_CONTIGUOUS')
    xyz = np.ctypeslib.ndpointer(np.float64, shape=(3,), flags='C_CONTIGUOUS')
    fn.argtypes = [flat, ctypes.c_int, xyz, xyz, ctypes.c_double, ctypes.c_int, ctypes.c_int, flat]
    fn.restype = ctypes.c_int
    return fn


def samples(seed, count):
    # Vectorized SplitMix32. Preserve the fit's row order to pair updates
    # with the corresponding terminal kernels in the lab packets.
    counter = np.arange(1, 5*count+1, dtype=np.uint32)
    words = (seed ^ 0x123abc) + counter*0x9e3779b9
    for shift, multiplier in ((16, 0x21f0aaad), (15, 0x735a2d97)):
        words = (words ^ (words >> shift))*multiplier
    return ((words ^ (words >> 15)).astype(float)/2**32).reshape(-1, 5)


class Case:
    def __init__(self, path):
        name = path.parent.name
        self.sha256 = digest(path)
        m, self.origin, self.step, self.volume, self.direct = chords.read(path)
        self.seed = m['seed']
        self.sun = m['params']['sun']
        self.n = len(self.volume)
        self.field = np.ascontiguousarray(self.volume.T, dtype=np.float32)
        self.mass = self.volume.sum()*self.step.prod()
        if (self.n != 96 or m['block'] != -2 or self.seed != int(name.split('-')[-1])
                or not np.isfinite(self.sun) or not np.isfinite(self.mass)
                or (self.mass == 0) != name.startswith('dry-boundary-')):
            raise ValueError(f'{path} does not match the expected field or fit')
        self.check(self.direct)

    def fit(self, fn, passes):
        # Derive the budget from the field alone, including its cost in each timing.
        q = self.n // 4
        count = np.count_nonzero(self.field.reshape(q, 4, q, 4, q, 4).any(axis=(1, 3, 5)))
        budget = int(np.ceil(.28*count))
        history = np.empty((passes+1, budget, 10), np.float32)
        if budget == 0:
            return history
        # Draw centres from wet cells in X-fastest order. The covariance
        # starts isotropic in cell coordinates with radius 1.3 to 2.45.
        wet = np.flatnonzero(self.field)
        density = self.field.ravel()[wet].astype(float)
        mass = np.cumsum(density)[-1]
        for spacing in self.step:
            mass *= spacing
        cdf = np.cumsum(.25+np.minimum(1., density*self.step[1]))
        draws = samples(self.seed, budget)
        idx = wet[np.searchsorted(cdf, draws[:, 0]*cdf[-1], side='right')]
        cells = np.column_stack(np.unravel_index(idx, self.field.shape)[::-1])
        initial = history[0]
        initial[:, :3] = self.origin+(cells+draws[:, 2:])*self.step
        initial[:, [3, 6, 8]] = ((1.3+1.15*draws[:, 1:2])*self.step)**2
        initial[:, [4, 5, 7]] = 0
        initial[:, 9] = mass/budget
        code = fn(self.field, self.n, self.origin, self.step, mass, budget, passes, history)
        if code:
            raise RuntimeError(f'Invalid support during fit ({code})')
        return history

    def check(self, rows):
        assert rows.shape == self.direct.shape and np.isfinite(rows).all()
        assert np.all(rows[:, 9] > 0)
        np.linalg.cholesky(rows[:, COV])
        np.testing.assert_allclose(rows[:, 9].sum(), self.mass, rtol=1e-6, atol=0)


def encode(case, rows):
    """Voxel coordinates, lower Cholesky triangle with logged diagonal, log mass."""
    v = rows.astype(float)
    h = case.step
    lower = np.linalg.cholesky(v[:, COV]/np.outer(h, h))
    s = np.column_stack(((v[:, :3]-case.origin)/h, lower[:, TRI[0], TRI[1]], np.log(v[:, 9])))
    s[:, DIAG] = np.log(s[:, DIAG])
    return s


def features(case, history):
    s1, s2 = [encode(case, p) for p in history[1:3]]
    d = s2-s1
    # No absolute position, recipe, seed, view or lamp inputs.
    x = np.column_stack((np.ones(len(d)), d, d*abs(d), s2[:, 3:9],
                         s2[:, 9]-np.log(case.mass/len(d))))
    return x, s2


def predict(case, history, model):
    if not history.shape[1]:
        return history[-1].astype(float)
    x, s2 = features(case, history)
    state = s2+x@model
    state[:, DIAG] = np.exp(state[:, DIAG])
    factor = np.zeros((len(state), 3, 3))
    factor[:, TRI[0], TRI[1]] = state[:, 3:9]
    factor *= case.step[None, :, None]
    cov = factor@factor.transpose(0, 2, 1)
    weight = np.exp(state[:, 9])
    result = np.column_stack((case.origin+case.step*state[:, :3], cov[:, *np.triu_indices(3)],
                              weight*(case.mass/weight.sum())))
    # Round like an actual 40 byte row before evaluating any paths.
    return result.astype('<f4').astype(float)


def train(fn, files):
    records, inputs, targets = {}, [], []
    start = CLOCK()
    for name in TRAIN:
        case = Case(files[name])
        history = case.fit(fn, 2)
        x, s2 = features(case, history)
        inputs.append(x)
        targets.append(encode(case, case.direct)-s2)
        records[name] = dict(sha256=case.sha256, kernels=len(s2))
    x, y = np.vstack(inputs), np.vstack(targets)
    prep = CLOCK()-start
    start = CLOCK()
    penalty = np.eye(x.shape[1])
    penalty[0, 0] = 0
    w = np.linalg.solve(x.T@x + penalty, x.T@y)
    return w, dict(inputs=records, prepare_ms=1000*prep, solve_ms=1000*(CLOCK()-start),
                   weights=w.size, bytes=w.nbytes)


def beams(case):
    o, h, v = case.origin, case.step, case.volume
    for key, a, b in chords.paths(o, h, v, case.sun):
        if key in ('front', 'sun', 'distributed'):
            yield key, a, b, 1

    # Same receivers in every frame. A plane below the cloud sees a moving
    # solar shadow. A second plane is inside the field near a moving lamp.
    u, w = np.meshgrid((np.arange(12)+.5)/12-.5, (np.arange(12)+.5)/12-.5)
    uv = np.column_stack((u.ravel(), np.zeros(u.size), w.ravel()))
    extent = len(v)*h
    receivers = o+extent*([.5, -.1, .5]+uv)
    angles = np.deg2rad(case.sun+np.linspace(-6, 6, 13))
    a = np.tile(receivers, (len(angles), 1))
    b = a + np.repeat(np.column_stack((-np.cos(angles), np.sin(angles), np.zeros_like(angles))),
                      len(uv), axis=0)*np.linalg.norm(extent)*2
    yield 'solar_sweep', a, b, len(angles)
    if not case.mass:
        return
    # Five consecutive occupied cells around the lamp, chosen from voxels only.
    wet = np.argwhere(np.lib.stride_tricks.sliding_window_view(v>0, 5, axis=0).all(axis=-1))
    if not len(wet):
        raise ValueError('Lamp sweep needs five consecutive occupied X cells')
    centers = wet + [2, 0, 0]
    center = centers[np.argmin(np.linalg.norm(centers+.5-len(v)/2, axis=1))]
    lamp = o+h*(center+.5)
    frames = np.linspace(-2, 2, 13)
    a = np.repeat(lamp+frames[:, None]*[h[0], 0, 0], len(uv), axis=0)
    b = np.tile(lamp+h*([0, 1, 0]+4*uv), (len(frames), 1))
    yield 'lamp_sweep', a, b, len(frames)


def measure(case, candidates):
    results = {}
    for key, a, b, frames in beams(case):
        ref = np.exp(-chords.voxel_depth(case.volume, case.origin, case.step, a, b))
        data = results[key] = dict(rays=len(a), frames=frames, mean_reference=ref.mean())
        for name, rows in candidates.items():
            depth = chords.mixture_depth(rows, a, b)
            assert np.isfinite(depth).all() and (depth >= 0).all()
            subset = slice(None, None, 191)
            np.testing.assert_allclose(depth[subset], chords.mixture_depth(rows, b[subset], a[subset]),
                                       atol=1e-10, rtol=1e-9)
            if key == 'lamp_sweep':
                i = np.argmin(abs(depth-1))
                np.testing.assert_allclose(depth[i], chords.quadrature(rows, a[i], b[i]),
                                           atol=1e-9, rtol=1e-9)
            err = 100*(np.exp(-depth)-ref)
            stats = data[name] = dict(mae=np.mean(abs(err)), p95=np.quantile(abs(err), .95),
                                      worst=np.max(abs(err)), bias=err.mean())
            if frames > 1:
                change = np.diff(err.reshape(frames, -1), axis=0)
                stats['delta_mae'] = np.mean(abs(change))
            if not case.mass:
                assert np.all(depth == 0) and np.all(ref == 1)
    return results


def test(case, fn, model):
    methods = dict(early=lambda: case.fit(fn, 2)[-1].astype(float),
                   learned=lambda: predict(case, case.fit(fn, 2), model),
                   direct=lambda: case.fit(fn, 6)[-1].astype(float))
    candidates = {name: run() for name, run in methods.items()}
    times = {name: [] for name in methods}
    for i in range(6):
        names = list(methods)
        for name in names[i % 3:]+names[:i % 3]:
            start = CLOCK()
            rows = methods[name]()
            times[name].append(1000*(CLOCK()-start))
            np.testing.assert_array_equal(rows, candidates[name])
    replay = candidates['direct']
    np.testing.assert_allclose(replay, case.direct, atol=1e-4, rtol=1e-5)
    candidates['direct'] = case.direct
    for rows in candidates.values():
        case.check(rows)
    return dict(sha256=case.sha256, kernels=len(replay), bytes=len(replay)*40,
                raw_bytes=case.field.nbytes, median_ms={k: np.median(v) for k, v in times.items()},
                times_ms=times, replay_changed=int((replay != case.direct).sum()),
                mass_error={k: abs(r[:, 9].sum()/case.mass-1) if case.mass else 0.
                            for k, r in candidates.items()}, paths=measure(case, candidates))


def summarize(details):
    cloudy = [record['paths'] for record in details.values() if record['kernels']]
    print('Mean absolute transmission error (percentage points)')
    print(f'{"Probe":20} {"Early":>9} {"Learned":>9} {"Direct":>9}')
    for key in cloudy[0]:
        stats = ['mae', 'delta_mae'] if cloudy[0][key]['frames'] > 1 else ['mae']
        for stat in stats:
            label = key + (' change' if stat == 'delta_mae' else '')
            errors = [np.mean([field[key][method][stat] for field in cloudy])
                      for method in ('early', 'learned', 'direct')]
            print(f'{label:20}', ' '.join(f'{error:9.3f}' for error in errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='directory containing NAME/matched.zip for each field')
    parser.add_argument('output', type=Path, help='new output directory or an existing one with --check')
    parser.add_argument('--check', action='store_true',
                        help='compare to existing measurements without overwriting them')
    args = parser.parse_args()
    files = {name: args.archive / name / 'matched.zip' for name in TRAIN+TEST}
    for path in files.values():
        if not path.is_file():
            parser.error(f'missing Atmos packet {path}')
    output = args.output
    if not __debug__:
        parser.error('run without -O to enable the diagnostic assertions')
    if args.check:
        for name in ('results.json', 'model.npy'):
            if not (output / name).is_file():
                parser.error(f'missing previous result {output / name}')
    elif output.exists():
        parser.error(f'choose a new directory or use --check with {output}')
    report = dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                  compiler=subprocess.check_output(['g++', '--version'], text=True).splitlines()[0],
                  diagnostic_sha256=digest(Path(chords.__file__)))
    with tempfile.TemporaryDirectory() as work:
        fn = build(work)
        # Check teacher row order independently of the timed training work.
        for name in TRAIN:
            teacher = Case(files[name])
            np.testing.assert_allclose(teacher.fit(fn, 6)[-1], teacher.direct, atol=1e-4, rtol=1e-5)
        model, report['training'] = train(fn, files)
        print('Training', report['training'], flush=True)
        details = report['testing'] = {}
        for name in TEST:
            print('Testing', name, flush=True)
            details[name] = test(Case(files[name]), fn, model)
    summarize(details)
    if args.check:
        saved = json.loads((output / 'results.json').read_text())
        assert report['diagnostic_sha256'] == saved['diagnostic_sha256']
        assert report['training']['inputs'] == saved['training']['inputs']
        assert digest(output / 'model.npy') == saved['model_sha256']
        np.testing.assert_allclose(model, np.load(output / 'model.npy'), atol=1e-10, rtol=1e-10)
        for name in TEST:
            prior = saved['testing'][name]
            now = details[name]
            assert now['sha256'] == prior['sha256'] and now['kernels'] == prior['kernels']
            assert now['paths'].keys() == prior['paths'].keys()
            for key, paths in now['paths'].items():
                before = prior['paths'][key]
                assert paths['rays'] == before['rays'] and paths['frames'] == before['frames']
                for method in ('early', 'learned', 'direct'):
                    for stat, v in paths[method].items():
                        np.testing.assert_allclose(v, before[method][stat], atol=1e-5, rtol=1e-5)
        print('Fixture digests, model, path counts and errors verified. Timings are machine dependent.')
        return
    output.mkdir(parents=True)
    np.save(output / 'model.npy', model)
    report['model_sha256'] = digest(output / 'model.npy')
    (output / 'results.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
