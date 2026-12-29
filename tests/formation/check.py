"""Check actual exported faces. No renderer, graph or GPU required."""
from collections import Counter
import hashlib
import math
import re

import numpy as np

from study import AZ, EL, SEED, WALK, outcrop, scree


def read(folder, records, name, source, expected=1):
    data = (folder / (name+'.obj')).read_bytes()
    lines = data.splitlines()
    v = np.array([s.split()[1:] for s in lines if s.startswith(b'v ')], float)
    f = np.array([s.split()[1:] for s in lines if s.startswith(b'f ')], int)-1
    # Rebuild independently and allow for rounding to the nearest micrometre.
    assert np.allclose(v, source.vertices, atol=5.01e-7, rtol=0) and np.array_equal(f, source.faces)
    edges = Counter((a, b) for row in f for a, b in zip(row, np.roll(row, -1)))
    assert all(n == edges[b, a] == 1 for (a, b), n in edges.items())
    neighbors = [set() for _ in v]
    for i, j in edges:
        neighbors[i].add(j)
    pending = set(range(len(v)))
    components = 0
    while pending:
        component = [pending.pop()]
        for i in component:
            for j in neighbors[i] & pending:
                component.append(j)
                pending.remove(j)
        y = v[component, 1]
        assert y.min() < 0 < y.max()  # every clast intersects grade
        components += 1
    assert components == expected
    tri = v[f]
    a, b, c = tri.transpose(1, 0, 2)
    area = np.cross(b-a, c-a)
    assert np.isfinite(tri).all() and np.min(np.linalg.norm(area, axis=1)) > 1e-9
    volume = (a*area).sum()/6
    assert volume > 0
    records[name] = dict(faces=len(f), volumeM3=round(volume, 5), sha256=hashlib.sha256(data).hexdigest())
    return tri


def hits(tri, point, direction=(0, 1, 0)):
    """Forward distance in ray parameters. Both face orientations count."""
    a, b, c = tri.transpose(1, 0, 2)
    e, f, q = b-a, c-a, point-a
    p, r = np.cross(direction, f), np.cross(q, e)

    def dot(x, y):
        return (x*y).sum(axis=1)

    d = dot(e, p)
    with np.errstate(divide='ignore', invalid='ignore'):
        u, v, t = dot(q, p)/d, dot(r, direction)/d, dot(f, r)/d
    ok = (abs(d) > 1e-11) & (t > 1e-7) & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9)
    return np.unique(t[ok].round(6)).tolist()


def crossing_times(folder):
    raw = (folder / 'travel.scene').read_text().split('(track eye ')[1].split('(track look')[0]
    keys = np.array([s.split() for s in re.findall(r'\(key ([^)]+)\)', raw)], float)
    assert '(ease smooth)' in raw and '(loop on)' in raw
    assert np.all(keys[:, 1:3] == [WALK, 1.6])
    assert keys[:, 3].tolist() == [4.8, 4.8, .03, .03, 4.8, 4.8]
    assert keys[0, 0] == 0 and keys[-1, 0] == 12
    for p, q in zip(keys, keys[1:]):
        if (p[3]-4)*(q[3]-4) >= 0:
            continue
        roots = np.roots([-2, 3, 0, -(4-p[3])/(q[3]-p[3])])
        u, = [t for t in roots if 0 < t < 1]
        yield round(float(p[0]+(q[0]-p[0])*u), 6)


def inspect(folder):
    records = {}
    hoodoo = read(folder, records, 'hoodoo', outcrop(1))
    height = read(folder, records, 'height', outcrop(1, True))
    resistant = read(folder, records, 'resistant', outcrop(.18))
    talus, count = scree(1)
    blocks = read(folder, records, 'blocks', talus, count)
    mild, fewer = scree(.18)
    few = read(folder, records, 'few', mild, fewer)
    assert len(few) < len(blocks) and fewer < count
    assert records['hoodoo']['volumeM3'] < records['resistant']['volumeM3']
    # All upper surfaces of the control have positive projected area above the ground.
    fa, fb, fc = height[height[:, :, 1].max(axis=1) > 0].transpose(1, 0, 2)
    assert (np.cross(fb-fa, fc-fa)[:, 1] > 0).all()
    # The underside is present at the final pose, the floor is visible below.
    floor = (WALK, 0, .03)
    cavity = hits(hoodoo, floor)
    top, = hits(height, floor)
    high, = hits(resistant, floor)
    assert len(cavity) == 2 and 2 < cavity[0] < cavity[1] == top == high
    for solid in (hoodoo, height, resistant):
        # Positive interior at the floor under the pedestal, including the buried joint.
        assert len(hits(solid, (.16, 0, .22))) == 1 and len(hits(solid, (.16, 0, .22), (0, -1, 0))) == 1
    # Check the full corridor. No triangle bounding box touches
    # this 56 cm wide, 2 m high swept box. Start point is outside both solids.
    scene = np.concatenate([hoodoo, blocks])
    lo, hi = scene.min(axis=1), scene.max(axis=1)
    assert not np.any(np.all((hi >= [WALK-.28, 0, .03-.28]) & (lo <= [WALK+.28, 2, 4.8+.28]), axis=1))
    assert not hits(scene, (WALK, 0, 4.8))
    # Trace the same sun used by the standalone scene and compare nearby open sand.
    az, el = map(math.radians, (AZ, EL))
    sun = [math.sin(az)*math.cos(el), math.sin(el), math.cos(az)*math.cos(el)]
    shadow = hits(scene, floor, sun)
    assert shadow and shadow[0]*sun[1] > 3 and not hits(scene, (WALK, 0, 4.8), sun)
    times = list(crossing_times(folder))
    assert len(times) == 2 and abs(sum(times)-12) < 1e-5
    result = dict(seed=SEED, meshes=records, talusCount=count, resistantCount=fewer,
                  shelteredColumnY_M=cavity, heightControlY_M=top, resistantY_M=high,
                  clearWidthM=.56, clearHeightM=2, firstSunBlockM=shadow[0], tileCrossingsS=times)
    return result, {'hoodoo': hoodoo, 'height': height, 'resistant': resistant}
