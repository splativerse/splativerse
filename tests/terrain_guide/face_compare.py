"""Compare independent GPU replays with CPU samples, drainage and dry seam normals."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.ndimage import binary_dilation

from denoiser import condition, generate
from face_guide import SIDE, SITES, DRAWS, LIMIT, context, field, model_from
from run import downstream, routes


def gpu(folder, name):
    def load(order):
        binary = folder/(name+'-'+order+'.bin')
        x = np.fromfile(binary, '<f4').reshape(len(SITES), DRAWS, SIDE, SIDE)
        assert np.isfinite(x).all() and not x[:, :, ::2, ::2].any()
        return x.astype(float)
    a = load('forward')
    np.testing.assert_array_equal(a, load('reverse')[::-1])
    return a


def heights(folder, name, model, hardware):
    coarse, crop = context(folder, name)
    base, scale, _ = condition(coarse[None])
    b = base[0][crop]
    start = perf_counter()
    cpu = np.array([generate(model, coarse, i, field(name, i))[crop] for i in range(DRAWS)])
    cpu_ms = (perf_counter()-start)*1000/DRAWS
    methods = {'cpu':cpu}
    for key, values in hardware.items():
        plane = values[SITES.index(name)][:, crop[0], crop[1]]
        methods[key] = b + plane * scale.item() * model[1]
        np.testing.assert_allclose(methods[key], cpu, atol=.001, rtol=0)
    return b, methods, cpu_ms


def compare_site(folder, name, model, hardware):
    with np.load(folder/(name+'.npz')) as data:
        z, flow, path = data['height'], data['flow'], data['path'].tolist()
        cells, (y, x) = data['cells'], data['crop']
    base, methods, ms = heights(folder, name, model, hardware)
    parent = np.zeros_like(z, bool)
    parent[y%2::2, x%2::2] = True
    assert abs(base[parent]-z[parent]).max() < .001
    lock = parent | binary_dilation(z <= 0, structure=np.ones((3,3)))
    anchors = [path[0], path[-1]]
    if name != 'control':
        anchors.extend(path[9:11])  # adjacent land samples on opposite faces
    lock.ravel()[anchors] = True
    assert downstream(flow, path[0]) == path
    np.testing.assert_array_equal(routes(folder, [z])[0], flow)

    # The same coarse lattice, shore, anchors and minimum dry height in all draws.
    def replace(v):
        return np.where(lock, z, np.maximum(.001, v))

    versions = {'native':z[None], 'linear':replace(base)[None]}
    tiles = {}
    for key, pred in methods.items():
        versions[key] = replace(pred)
        # Full native heights supply this more expensive upper bound on safety.
        # A cache may store these signed mm offsets in an int16 plane.
        mm = np.rint(1000*np.clip(pred-base, -LIMIT, LIMIT))
        modifications = np.where(lock | (z <= LIMIT), 0., mm).astype('<i2')
        assert np.all(abs(modifications) <= LIMIT*1000)
        versions[key+'Detail'] = z + modifications/1000
        tiles[key] = modifications
    info = dict(cpuMsPerChart=ms, path=path, anchors=anchors, eligible=int((~lock).sum()),
                maxParentGapM=float(abs(base[parent]-z[parent]).max()), methods={})
    # Time only reconstruction from a resident quantized tile plus the
    # existing height array. Exclude storage I/O and any renderer work.
    tile = tiles['cpu'][0]
    cached = []
    for _ in range(101):
        start = perf_counter()
        warm = z + tile/1000
        cached.append((perf_counter()-start)*1e6)
    np.testing.assert_array_equal(warm, versions['cpuDetail'][0])
    info.update(residentBytes=tile.nbytes, medianReconstructUs=float(np.median(cached[1:])))
    for key, v in versions.items():
        assert np.all(v[:,lock] == z[lock]) and np.all((v <= 0) == (z <= 0))
        receivers = routes(folder, v)
        travel = [downstream(r, path[0]) for r in receivers]
        count = int(np.sum(receivers[:,cells] != flow[cells]))
        # Check incoming area too, including links from outside the original group.
        membership = []
        for r in receivers:
            basin = {int(i) for i in np.flatnonzero(z > 0) if downstream(r,i)[-1] == path[-1]}
            membership.append(len(basin.symmetric_difference(cells.tolist())))
        info['methods'][key] = dict(
            paths=sum(p == path for p in travel), outlets=sum(p[-1] == path[-1] for p in travel),
            draws=len(v), alteredLinks=count, membershipDiff=membership,
            changed=int((v != z).sum()),
            newGradeP95=float(np.percentile(np.hypot(*np.gradient(v, 64, axis=(-2,-1)))[:,z>0],95)),
            rmsM=float(np.sqrt(np.mean((v[:,~lock]-z[~lock])**2))),
            maxM=float(abs(v-z).max()), pathsByDraw=travel)
    np.savez(folder/(name+'-views.npz'), **versions)
    return versions, info


def normal(h):
    dy, dx = np.gradient(h, 64, axis=(-2,-1))
    v = np.stack([-dx, -dy, np.ones_like(h)], axis=-1)
    return v/np.linalg.norm(v, axis=-1, keepdims=True)


def summarize(guide, folder, devices):
    assert len(set([*devices, 'native', 'cpu', 'linear'])) == 5
    model = model_from(guide)
    hardware = {d:gpu(folder,d) for d in devices}
    charts, metrics = {}, {}
    for name in SITES:
        charts[name], metrics[name] = compare_site(folder, name, model, hardware)
    x, y = devices
    report = dict(sites=metrics, seam={}, backend={})
    for name, versions in charts.items():
        delta = abs(versions[x]-versions[y])
        mm_diff = np.rint(versions[x]*1000) != np.rint(versions[y]*1000)
        report['backend'][name] = dict(maxM=float(delta.max()), differentRoundedMm=int(mm_diff.sum()),
                                      differentDetail=int((versions[x+'Detail'] != versions[y+'Detail']).sum()))
    # Match the 22 original dry cells. A one-cell recentering gives close,
    # slightly different physical coordinates. Compare native discrepancies too.
    with np.load(folder/'west.npz') as data:
        cells = data['cells']
    for key, w in charts['west'].items():
        e = charts['east'][key]
        diff = abs(w.reshape(len(w),-1)[:,cells]-e.reshape(len(e),-1)[:,cells+30])
        wn, en = [normal(h).reshape(len(h),-1,3) for h in (w,e)]
        direction = np.linalg.norm(wn[:,cells]-en[:,cells+30], axis=-1)
        report['seam'][key] = dict(maxM=float(diff.max()), overMm=int((diff > .001).sum()),
                maxLocalNormalDeg=float(np.degrees(2*np.arcsin(.5*direction.max()))))
    report['sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                        (guide/'learned.npz', folder/'forward.bin', folder/'reverse.bin',
                         Path(__file__).with_name('replay.comp'))}
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('guide', type=Path)
    parser.add_argument('folder', type=Path)
    parser.add_argument('devices', nargs=2)
    args = parser.parse_args()
    report = summarize(args.guide, args.folder, args.devices)
    (args.folder/'comparison.json').write_text(json.dumps(report, allow_nan=False, indent=2)+'\n')
    for key, stats in report['seam'].items():
        print(key, stats)
    print('Between devices', report['backend'])
