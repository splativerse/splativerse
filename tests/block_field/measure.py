"""Compare three provider requests over the same L0 terrain, including wet taps."""
import base64
import csv
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np

APP = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(APP))
from runtime.installations import body_tools

HERE = Path(os.environ['BLOCK_FIELD_OUTPUT'])
BODIES, BIN = body_tools(APP.parent)
LOOKS = BIN / 'looks'
SITES = {
    'Sterile': ('190', 'p12', .11, 1, 63796, 8041),
    'Inland': ('5158', 'p3', .5, 5, 53156, 24544),
    'Hillside': ('5158', 'p3', .5, 5, 53157, 14309),
    'Coast': ('5158', 'p3', .5, 5, 53584, 14223),
}
N = 5  # L0 pages along each chart axis
WIDTH = 8*N
EDGES = slice(7,11)  # Four edge heights after the seven base fields.
PROFILE = slice(11,23)  # Three intermediate heights per edge.
FORMS = ('planet bare ice air scatter-v1 scatter-sample scatter-layered '
         'scatter-prototypes scatter-stream scatter-solid-stream\nsun toward')


def manifest(seed, body, binaries=None):
    looks = binaries/'looks' if binaries else LOOKS
    system = binaries/'system' if binaries else BIN/'system'
    kept = seed == '190'
    cat = subprocess.check_output([system, '-' if kept else seed,
                                   '--with', 'climate', '--with', 'biosphere'],
                                  input=(BODIES/'system/kept-190.jsonl').read_bytes() if kept else b'')
    scene = json.loads(subprocess.check_output([looks, body, '--scenes', BODIES/'looks/scenes',
                                                '--ray-forms', FORMS], input=cat,
                                               env=dict(os.environ, SPLATIVERSE_REGION_WORKER=str(looks))))
    data = scene['files']['surface.json']
    assert json.loads(data)['plateFragments'] == 1
    return data


def landscape(sea, face, x, z):
    # The additional page on each side supplies the mixed population's halo.
    assert min(x,z) >= N//2+1 and max(x,z)+N//2+1 < 65536
    side = range(-N//2, N//2+2)
    pages = ''.join(f'{face} {x+i} {z+j}\n' for j in side for i in side)
    rows = subprocess.check_output([HERE/'terrain', str(sea)], input=pages, text=True)
    lattice = np.loadtxt(rows.splitlines()).reshape(N+2,N+2,8,8,PROFILE.stop).transpose(0,2,1,3,4)
    return lattice.reshape(WIDTH+16, WIDTH+16, PROFILE.stop)


def bank(row):
    """Highest uninterrupted rise from centre, breaking ties by nominal span."""
    best = (0., 0)
    for taps, edge in zip(row[PROFILE].reshape(4,3), row[EDGES], strict=True):
        previous = row[3]
        for step, height in enumerate((*taps, edge), start=1):
            if height <= previous:
                break
            best = max(best, (height-row[3], 2*step))
            previous = height
    return best


def survey(resource, terrain, origin, mode, root_halo):
    face, x, z = origin
    terrain = terrain[7:-7,7:-7]
    pages = []
    for j in range(N):
        for i in range(N):
            cells = terrain[j*8:j*8+10,i*8:i*8+10]
            inner = cells[1:9,1:9].reshape(64,PROFILE.stop)
            home = [face, x+i-N//2, z+j-N//2]
            req = dict(home=home, cells=inner[:,:7].tolist(), radiusM=6371000, facts=True, woodyOnly=False)
            if root_halo:
                rim = np.ones((10,10),bool)
                rim[1:9,1:9] = False
                req['halo'] = cells[rim,:7].tolist()
            if mode in ('relief', 'source'):
                req['reliefM'] = inner[:,EDGES].tolist()
            if mode == 'source':
                req['profileM'] = inner[:,PROFILE].tolist()
            pages.append(req)
    results = subprocess.check_output([LOOKS,'--surface-worker',resource], text=True, timeout=90,
                                      input=''.join(json.dumps(r)+'\n' for r in pages))
    counts = np.zeros((2,WIDTH,WIDTH),int)
    points, plant_counts, ids = [], [], set()
    for request, raw in zip(pages, results.splitlines(), strict=True):
        page = json.loads(raw)
        assert request['home'] == page.get('home'), page.get('error')
        _, tx, tz = page['home']
        records = base64.b64decode(page['records'],validate=True)
        count, = struct.unpack_from('<I',records)
        pos, plants = 4, 0
        for _ in range(count):
            end = pos+1+records[pos]
            key = records[pos+1:end].decode()
            model, chip, east, south, scale, turn = struct.unpack_from('<BBffff',records,end)
            pos = end+18
            if not key.startswith('fragment-'):
                plants += 1
                continue
            assert key not in ids and page['models'][model][0].startswith('mineral-')
            ids.add(key)
            assert 0<=east<128 and 0<=south<128 and chip in (0,1)
            u,v = 128*(tx-x+N//2)+east,128*(tz-z+N//2)+south
            counts[chip,int(v/16),int(u/16)] += 1
            if not chip:
                points.append((u,v,scale,key))
        assert pos == len(records)
        plant_counts.append(plants)
    return counts, points, plant_counts


def stats(name, mode, cells, counts):
    dry = cells[:,:,6] == 0
    grade = cells[:,:,5]
    relief = cells[:,:,EDGES].mean(axis=2)-cells[:,:,3]
    blocks, chips = counts
    assert blocks.max() <= 2 and chips.max() <= 8 and not counts[:,~dry].any()
    # Adjacent occupied dry cells across all page boundaries. Permute the
    # same dry cells within each site, preserving wet geography and density.
    indices = np.full(dry.shape,-1)
    indices[dry] = np.arange(dry.sum())
    edges = np.concatenate([np.stack((a[:-1],a[1:]),axis=-1).reshape(-1,2)
                            for a in [indices,indices.T]])
    u,v = edges[(edges>=0).all(axis=1)].T
    occupied = blocks[dry]>0
    observed = int(np.sum(occupied[u]&occupied[v]))
    rng = np.random.default_rng(2743)
    shuffled = rng.permuted(np.tile(occupied,(1000,1)),axis=1)
    trial = np.sum(shuffled[:,u]&shuffled[:,v],axis=1)
    q1,q3 = np.quantile(relief[dry],[.25,.75])
    low,high = dry & (relief<=q1), dry & (relief>=q3)
    core = np.s_[16:24,16:24]
    return dict(site=name,mode=mode,dry=int(dry.sum()),wet=int((~dry).sum()),
                blocks=int(blocks.sum()),chips=int(chips.sum()),emptyDryPct=round(100*(~occupied).mean(),2),
                centralBlocks=int(blocks[core].sum()), centralChips=int(chips[core].sum()),
                dryEdges=len(u),adjacent=observed,shuffled=round(float(trial.mean()),2),
                shuffled025=int(np.quantile(trial,.025)),shuffled975=int(np.quantile(trial,.975)),
                adjacentRatio=round(observed/float(trial.mean()),3) if trial.any() else None,
                lowQuartileM=round(float(q1),4),highQuartileM=round(float(q3),4),
                lowBlocksPerDry=round(float(blocks[low].mean()),3),
                highBlocksPerDry=round(float(blocks[high].mean()),3),
                gradeMedian=round(float(np.median(grade[dry])),4))


def save(path, rows):
    with path.open('w') as stream:
        out=csv.DictWriter(stream, fieldnames=rows[0].keys())
        out.writeheader()
        out.writerows(rows)


def run():
    summary, table, markers = [],[],[]
    for name,(seed,body,sea,*home) in SITES.items():
        data = manifest(seed,body)
        props = json.loads(data)
        if props.get('reliefStencil') != 1:
            raise RuntimeError('Rebuild the provider with reliefStencil 1')
        if props.get('blockProfile') != 1:
            raise RuntimeError('Rebuild the provider with blockProfile 1')
        land = landscape(sea,*home)
        cells = land[8:-8,8:-8]
        outcomes = {}
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            resource = Path(temp)/'surface.json'
            resource.write_text(data)
            for mode in ('original', 'relief', 'source'):
                counts, points, plants = survey(resource,land,home,mode,'key' in props)
                if mode=='original':
                    initial=plants
                else:
                    assert initial==plants
                summary.append(stats(name,mode,cells,counts))
                row = summary[-1]
                print(f"{name} {mode}: {row['blocks']} blocks, {row['emptyDryPct']}% empty dry cells")
                outcomes[mode]=counts
                for x,z,scale,key in points:
                    markers.append(dict(site=name,mode=mode,x=x,z=z,scale=scale,id=key))
        for (j,i),r in np.ndenumerate(cells[:,:,3]):
            row=cells[j,i]
            rise,span = bank(row)
            table.append(dict(site=name,x=i,z=j,heightM=r,grade=row[5],wet=row[6],
                              offsetM=row[EDGES].mean()-r,**{m:a[0,j,i] for m,a in outcomes.items()},
                              bankRiseM=rise,bankSpanM=span))
    save(HERE/'summary.csv',summary)
    save(HERE/'cells.csv',table)
    save(HERE/'blocks.csv',markers)


if __name__ == '__main__':
    run()
