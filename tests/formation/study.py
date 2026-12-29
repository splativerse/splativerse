"""Build three local, metre-scale outcrops and a matching camera loop."""
import math

import numpy as np

SEED = 4827
AZ, EL = 320, 60
WALK = 1.84
# z=4 is a local test tile edge. The anchor is in the 8 m tile centred at the origin.
TIMES = (0, .8, 5.2, 6.8, 11.2, 12)
STOPS = ('approach', 'approach', 'under', 'under', 'approach', 'approach')
# Position, target, focal length in mm. Stay outside all three solids except at 'under'.
POSES = dict(front=((5, 2.25, 9), (0, 2.1, 0), 35),
             approach=((WALK, 1.6, 4.8), (.5, 2.0, 0), 21),
             retreat=((WALK, 1.6, 20), (0, 2.1, 0), 42),
             under=((WALK, 1.6, .03), (.8, 2.6, -1.2), 20))
PALETTE = dict(cap=(.36, .186, .104), rim=(.52, .29, .16),
               pale=(.70, .414, .246), rust=(.53, .208, .100),
               shale=(.34, .123, .064), buff=(.61, .287, .147))


def xyz(p):
    return ' '.join(f'{x:.6f}' for x in p)


class Mesh:
    """Solid of revolution with matching closed loops and optional angular relief."""
    def __init__(self):
        self.vertices, self.faces, self.materials = [], [], []

    def solid(self, rings, beds):
        base = len(self.vertices)
        n = len(rings[0])
        for ring in rings:
            self.vertices.extend(ring)

        def face(a, b, c, bed):
            self.faces.append((a, b, c))
            self.materials.append(bed)

        for k, bed in enumerate(beds):
            for i in range(n):
                a, b = base + n*k + i, base + n*k + (i+1) % n
                face(a, a+n, b, bed)
                face(b, a+n, b+n, bed)
        top = base + n*(len(rings)-1)
        for ix, ring in enumerate((rings[0], rings[-1])):
            self.vertices.append(np.mean(ring, axis=0))
            centre = len(self.vertices)-1
            for i in range(n):
                j = (i+1)%n
                if ix == 0:
                    face(centre, base+i, base+j, beds[0])
                else:
                    face(centre, top+j, top+i, beds[-1])

    def save(self, folder, name):
        lines = ['mtllib stone.mtl', *('v ' + xyz(p) for p in self.vertices)]
        active = None
        for (a, b, c), bed in zip(self.faces, self.materials):
            if bed != active:
                lines.append('usemtl ' + bed)
                active = bed
            lines.append(f'f {a+1} {b+1} {c+1}')
        data = ('\n'.join(lines) + '\n').encode()
        (folder / (name+'.obj')).write_bytes(data)


def outcrop(wear, height_only=False):
    # Each bed loses a radial thickness proportional to its susceptibility.
    # Keep the resistant cap fixed for the paired tests.
    phase = np.random.default_rng(SEED).uniform(0, math.tau, 6)
    a = np.arange(96)*math.tau/96
    outline = 1 + sum(amp*np.sin(k*a+p) for amp, k, p in
                      zip((.045, .037, .023, .015, .012, .007), (2, 3, 5, 9, 13, 23), phase))
    flutes = .036*np.sin(11*a+phase[4]) + .021*np.sin(17*a+phase[1])
    seam = .078*np.sin(a+phase[3]) + .029*np.cos(4*a+phase[2])
    # y, radius before differential loss, susceptibility, exposed bed up to this ring
    beds = [(-.08, 2.23, .89, 'rust'), (0, 2.21, .89, 'rust'), (.18, 2.17, .95, 'rust'),
            (.46, 2.15, 1.12, 'buff'), (.61, 2.13, 1.19, 'shale'), (.69, 2.13, 1.16, 'rust'),
            (1.02, 2.12, 1.21, 'buff'), (1.08, 2.12, 1.18, 'pale'), (1.32, 2.11, 1.20, 'buff'),
            (1.46, 2.11, 1.29, 'shale'), (1.60, 2.10, 1.32, 'shale'), (1.95, 2.13, 1.31, 'rust'),
            (2.04, 2.14, 1.36, 'shale'), (2.11, 2.13, 1.31, 'buff'), (2.34, 2.14, 1.30, 'buff'),
            (2.50, 2.15, 1.34, 'pale'), (2.74, 2.15, 1.37, 'rust'), (2.82, 2.15, 1.31, 'rust'),
            (3.01, 2.16, 1.20, 'buff'), (3.12, 2.20, 1.06, 'pale'), (3.23, 2.22, .76, 'rust'),
            (3.31, 2.23, .34, 'shale'), (3.37, 2.27, .12, 'cap'), (3.51, 2.39, 0, 'cap')]
    if height_only:
        # Single-valued upper envelope with a 4 cm nominal skirt at the cliff.
        beds = [(-.08, 2.55, 0, 'rust'), (0, 2.54, 0, 'rust')] + [
            (y, 2.54-.04*y/3.66, 0, bed) for y, _, _, bed in beds[2:]]
    beds += [(3.66, 2.50, 0, 'rim'), (3.89, 2.46, 0, 'cap'), (3.98, 2.412, 0, 'cap'),
             (4.05, 2.401, 0, 'rim'), (4.24, 2.30, 0, 'cap'), (4.37, 2.08, 0, 'rim'),
             (4.44, 1.78, 0, 'rim'), (4.51, 1.04, 0, 'pale'), (4.53, .22, 0, 'pale')]
    mesh = Mesh()
    rings = []
    for y, radius, loss, _ in beds:
        r = (radius - wear*loss)*outline + loss*flutes
        h = y + min(1, max(0, y/.7), radius)*seam
        rings.append(np.column_stack((r*np.cos(a), h, r*np.sin(a))))
    mesh.solid(rings, [b[3] for b in beds[1:]])
    return mesh


def scree(wear):
    # More recession releases more clasts. Use the same stable sequence, largest first.
    rng = np.random.default_rng(SEED+1)
    mesh, circles = Mesh(), []
    for i in range(round(35+130*wear)):
        r = .043 + .36*math.exp(-i/21)
        for attempt in range(400):
            # Talus fan beneath exposed facets. The sheltered quadrant is bare.
            a = rng.uniform(math.pi/2, math.tau)
            d = 2.86 + r + min(5, rng.exponential(1.24))
            x, z = d*math.cos(a), d*math.sin(a)
            if all(math.hypot(x-u, z-v) > r+s for u, v, s in circles):
                break
        else:
            raise RuntimeError("talus allocation overflow")
        circles.append((x, z, r))
        n = int(rng.integers(5, 9))
        a = np.arange(n)*math.tau/n + rng.uniform(0, math.tau)
        radius = r*rng.uniform(.76, 1, n)
        aspect = rng.uniform(.55, 1)
        angle = rng.uniform(0, math.tau)
        dx = radius*np.cos(a)
        dz = radius*aspect*np.sin(a)
        u, v = dx*math.cos(angle)-dz*math.sin(angle), dx*math.sin(angle)+dz*math.cos(angle)
        h = r*rng.uniform(.50, 1.23)
        rings = [np.column_stack((x+scale*u, h*y, z+scale*v)) for scale, y in
                 ((.80, np.full(n, -.10)), (1, rng.uniform(.27, .53, n)), (.64, rng.uniform(.78, 1, n)))]
        bed = rng.choice(('rust', 'buff', 'shale', 'cap'))
        mesh.solid(rings, [bed, bed])
    return mesh, len(circles)


def scene(folder, name, loose, travel=False):
    at, target, lens = POSES['front']
    lines = ['(physics off)', '(background .45 .62 .75)',
             f'(sun (azimuth {AZ}) (elevation {EL}) (intensity 1.85) (color 1 .93 .84) (ambient .24))',
             '(material sand (type diffuse) (rgb .48 .30 .184))',
             '(floor (y 0) sand)',
             f'(obj-mesh rock "{name}.obj")', '(instance rock (at 0 0 0) file-materials)',
             f'(obj-mesh scree "{loose}.obj")', '(instance scree (at 0 0 0) file-materials)']
    if travel:
        lines.append('(render (focal-length 21))')
        for index, track in enumerate(('eye', 'look')):
            keys = [f'(key {t} {xyz(POSES[pose][index])})' for t, pose in zip(TIMES, STOPS)]
            lines.append(f'(track {track} (loop on) (ease smooth) ' + ' '.join(keys) + ')')
        lines.append('(camera (at $eye.x $eye.y $eye.z) (target $look.x $look.y $look.z))')
        (folder / 'travel.scene').write_text('\n'.join(lines)+'\n')
        return
    lines += [f'(render (focal-length {lens}))', f'(camera (at {xyz(at)}) (target {xyz(target)}))']
    for key, (label, (at, target, lens)) in zip('hnjk', POSES.items()):
        if label != 'under' or name == 'hoodoo':
            lines.append(f'(viewpoint {label} (at {xyz(at)}) (target {xyz(target)}) (focal-length {lens}) (key {key}))')
    (folder / (name+'.scene')).write_text('\n'.join(lines)+'\n')


def generate(folder):
    (folder / 'stone.mtl').write_text(''.join(f'newmtl {k}\nKd {xyz(v)}\n' for k, v in PALETTE.items()))
    for name, wear in [('blocks', 1), ('few', .18)]:
        talus, _ = scree(wear)
        talus.save(folder, name)
    for label, wear, height_only in [('hoodoo', 1., False), ('height', 1., True), ('resistant', .18, False)]:
        outcrop(wear, height_only).save(folder, label)
        scene(folder, label, 'blocks' if wear == 1 else 'few')
    scene(folder, 'hoodoo', 'blocks', travel=True)
