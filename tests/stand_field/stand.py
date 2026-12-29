"""Measure empty disks against complete mixed worker pages before Ray selection."""
import base64
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'block_field'))
import measure

# Two previously inspected primary roots and the 9354 coast landing.
SITES = {
    '5158': ('p3', .5, (5, 53582, 14218), (123.901, 125.736), 'growth-1-3516140522879324627'),
    '17305': ('p2', .34, (1, 46637, 3005), (112.633, 55.114), 'growth-1-6472101788535306738'),
    '9354': ('p6', .12, (1, 43824, 12527), (28.217, 85.842), None),
}
RADIUS = 2.5
ORIGIN = 8*(measure.N//2 + 1)  # landscape() includes an extra page on each side.


def latitude_longitude(home, point):
    """Invert Ray's two equiangular face charts used here."""
    face, tx, tz = home
    u, v = (math.tan((tile + offset/128 - 32768)*math.pi/131072)
            for tile, offset in zip((tx, tz), point, strict=True))
    x, y, z = {1: (-1, -v, u), 5: (-u, -v, -1)}[face]
    return math.degrees(math.atan2(y, math.hypot(x, z))), math.degrees(math.atan2(x, z))


def requests(home, lattice, living):
    face, tx, tz = home
    rim = np.ones((10, 10), bool)
    rim[1:9, 1:9] = False
    for dz in range(-1, 2):
        for dx in range(-1, 2):
            i, j = ORIGIN+8*dx, ORIGIN+8*dz
            cells = lattice[j-1:j+9, i-1:i+9]
            inner = cells[1:9, 1:9].reshape(64, -1)
            page = dict(home=[face, tx+dx, tz+dz], facts=True, woodyOnly=False, radiusM=6371000,
                        cells=inner[:, :7].tolist(), reliefM=inner[:, measure.EDGES].tolist(),
                        profileM=inner[:, measure.PROFILE].tolist())
            if living:
                page['halo'] = cells[rim, :7].tolist()
            yield page


def decode(page, pool):
    """Decode placement and label rows together, including remote parents."""
    facts = page['facts']
    assert facts['version'] == 1 and not page.get('omitted', 0)
    records = base64.b64decode(page['records'], validate=True)
    rows = base64.b64decode(facts['rows'], validate=True)
    grid = base64.b64decode(page['rg8'], validate=True)
    models = json.dumps(page['models'], separators=(',', ':')).encode()
    digest = hashlib.sha256(grid + models + records).hexdigest()
    dims = struct.Struct('<' + 'f'*len(facts['measurements']))
    count, = struct.unpack_from('<I', records)
    labels = facts['labels']
    counts = Counter()
    remote = set()
    items = []
    pos, row, secondaries = 4, 0, 0
    for _ in range(count):
        end = pos + 1 + records[pos]
        key = records[pos+1:end].decode()
        _, secondary, x, z, _, _ = struct.unpack_from('<BBffff', records, end)
        pos = end + 18
        label, parent = struct.unpack_from('<BH', rows, row)
        row += 3
        item = dict(id=key, home=page['home'], nominalXZ=[x, z])
        if parent == 65534:
            end = row + 1 + rows[row]
            item['parentId'] = rows[row+1:end].decode()
            remote.add(item['parentId'])
            row = end
        elif parent != 65535:
            item['parentId'] = items[parent]['id']
        properties = dict(labels[label], **dict(zip(facts['measurements'], dims.unpack_from(rows, row))))
        row += dims.size
        assert 0 <= x < 128 and 0 <= z < 128 and secondary in (0, 1)
        if 'lineageId' in properties:
            assert bool(secondary) == ('parentId' in item)
        else:
            assert properties['material'] == 'mineral' and 'parentId' not in item
        counts[label] += 1
        secondaries += secondary
        item['properties'] = properties
        items.append(item)
    assert pos == len(records) and row == len(rows)
    groups = [dict(properties=labels[k], supplied=n) for k, n in sorted(counts.items())]
    plants = sum(n for k, n in counts.items() if 'lineageId' in labels[k])
    census = facts.get('population')
    if pool:
        assert census['provider'] == 'life.population' and census['pool'] == pool
        assert census['count'] == plants and census['externalParents'] == len(remote)
    else:
        assert census is None and plants == 0
    return dict(supplied=count, secondarySupplied=secondaries, omitted=page.get('omitted', 0), limited=page['limited'],
                groups=groups, population=plants if pool else None, digest=digest), items


def coverage(at, radius, land, pages):
    """Include cells touching the closed disk, even when they have no records."""
    cells = wet = 0
    owners = set()
    x, z = at
    for i in range(math.floor(x/16)-2, math.floor(x/16)+3):
        for j in range(math.floor(z/16)-2, math.floor(z/16)+3):
            dx = max(0, abs(16*i+8-x)-8)
            dz = max(0, abs(16*j+8-z)-8)
            if math.hypot(dx, dz) <= radius:
                cells += 1
                wet += int(land[ORIGIN+j, ORIGIN+i, 6] > 0)
                owners.add((i//8, j//8))
    assert owners <= pages.keys()
    return dict(cells=cells, cellsWithWetTaps=wet, pages=len(owners))


def compare(seed, body, sea, home, start, flower):
    data = measure.manifest(seed, body)
    manifest = json.loads(data)
    host, = (r for r in manifest['catalogue'] if r.get('id') == body)
    biosphere = host['biosphere']['value']
    assert biosphere == ('established' if flower else 'sterile')
    pool = manifest.get('pool')
    assert bool(pool) == bool(flower)
    if pool:
        assert manifest['rootContactRevision'] == 1
    else:
        assert 'rootContactRevision' not in manifest
    assert manifest['terrainRevision'] == f'1-plates-sea{sea}' and manifest['seconds'] == 0
    assert manifest['blockProfile'] == manifest['reliefStencil'] == 1
    land = measure.landscape(sea, *home)
    queries = list(requests(home, land, pool))
    with tempfile.TemporaryDirectory(dir=measure.HERE) as tmp:
        resource = Path(tmp)/'surface.json'
        resource.write_text(data)
        replies = subprocess.check_output([measure.LOOKS, '--surface-worker', resource],
                                          input=''.join(json.dumps(q)+'\n' for q in queries),
                                          text=True, timeout=90)
    pages, records, points = {}, [], []
    for req, page in zip(queries, map(json.loads, replies.splitlines()), strict=True):
        assert page.get('home') == req['home'], page.get('error')
        _, x, z = page['home']
        dx, dz = x-home[1], z-home[2]
        summary, items = decode(page, pool)
        pages[dx, dz] = summary
        records.extend(items)
        points.extend((128*dx+u, 128*dz+v) for u, v in (item['nominalXZ'] for item in items))
    assert len({r['id'] for r in records}) == len(records)
    points = np.array(points)
    plants = np.array(['lineageId' in r['properties'] for r in records])
    flowers = np.array([r['properties'].get('morphology') == 'flowering-herb' for r in records])
    shoots = np.array(['parentId' in r for r in records])
    assert not np.any(shoots & flowers)

    def inspect(at):
        # A search up to 32 m from the centre page plus Ray's 16 m radius
        # fits inside the decoded 3 by 3 pages, even at a page corner.
        assert all(-32 <= v <= 160 for v in at)
        latitude, longitude = latitude_longitude(home, at)
        tile = tuple(math.floor(v/128) for v in at)
        local = [float(v - 128*t) for v, t in zip(at, tile)]
        distance = np.linalg.norm(points - at, axis=1)
        nearest = int(np.argmin(distance))
        assert distance[nearest] <= 16
        disks, support = {}, {}
        for radius in (RADIUS, 16):
            support[str(radius)] = coverage(at, radius, land, pages)
            inside = distance <= radius
            disks[str(radius)] = dict(roots=int(np.count_nonzero(plants & ~shoots & inside)),
                                      shoots=int(np.count_nonzero(shoots & inside)),
                                      flowers=int(np.count_nonzero(flowers & inside)),
                                      fragments=int(np.count_nonzero(~plants & inside)))
        return dict(latitude=latitude, longitude=longitude, nominalXZ=local,
                    home=[home[0], home[1]+tile[0], home[2]+tile[1]], page=pages[tile],
                    nearest=dict(records[nearest], distanceNominalM=float(distance[nearest])),
                    disks=disks, coverage=support)

    result = dict(body=body, pool=pool, biosphere=biosphere, pages=len(pages))
    if not flower:
        result['sterile'] = inspect(start)
        return result
    # Test the delivered positions independently of the provider's
    # competition pass. The nine pages share one chart at unit scale.
    # Allow for float32 offsets near the end of a 128 m page.
    primary = points[plants & ~shoots]
    tree = cKDTree(primary)
    nearest = float(tree.query(primary, k=2)[0][:, 1].min())
    assert nearest >= .10 - 2e-5, (seed, nearest)
    pairs = tree.query_pairs(.5, output_type='ndarray')
    across = np.any(primary[pairs[:, 0]]//128 != primary[pairs[:, 1]]//128, axis=1)
    assert across.any(), 'no nearby primary pair spans a page boundary'
    result['stemSpacing'] = dict(roots=len(primary), minimumNominalM=nearest,
                                 crossPagePairsWithinHalfMetre=int(across.sum()))
    root = result['flower'] = inspect(start)
    assert root['nearest']['id'] == flower and root['nearest']['properties']['morphology'] == 'flowering-herb'
    # Dry centres on the nominal metre lattice. Search the combined field
    # including shoots from neighbouring cells and page owners.
    grid = np.mgrid[-32:161, -32:161].reshape(2, -1).T
    grid = grid[np.linalg.norm(grid - start, axis=1) <= 32]
    i, j = (grid//16 + ORIGIN).T
    grid = grid[land[j, i, 6] == 0]
    clearance, _ = cKDTree(points[plants]).query(grid)
    gap = result['gap'] = inspect(grid[clearance.argmax()])
    gap['radiusNominalM'] = RADIUS
    assert not any(gap['disks'][str(RADIUS)].values())
    assert gap['coverage'][str(RADIUS)]['cellsWithWetTaps'] == 0
    assert gap['disks']['16']['roots'] > 0
    return result


if __name__ == '__main__':
    study = {seed: compare(seed, *site) for seed, site in SITES.items()}
    with (measure.HERE/'stand.json').open('x') as out:
        json.dump(study, out, indent=2, allow_nan=False)
        out.write('\n')
