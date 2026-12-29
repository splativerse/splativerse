"""Evaluate a bounded physical teacher and sparse sampling on the regional pilot."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import time

import numpy as np
from scipy.ndimage import map_coordinates, maximum_filter

from run import HERE, routes, downstream, generate
from charts import WEST
from catchments import WORLDS
from train_sites import position, sample
from denoiser import forward
from transport import infer, CASES, UNSEEN, transfer, fit, predict, conserve, inputs


def interpolate(parent, order):
    coords = np.indices((31, 31)) * .5
    out = np.stack([map_coordinates(grid, coords, order=order, mode="nearest") for grid in parent])
    out[:, ::2, ::2] = parent
    return out


def linear(parent):
    return interpolate(parent, 1)


def cubic(parent):
    return interpolate(parent, 3)


def rmse(a, b):
    return float(np.sqrt(np.mean((a-b)**2)))


def latency(function):
    times = []
    function()
    for _ in range(17):
        start = time.perf_counter()
        function()
        times.append(1000*(time.perf_counter()-start))
    return round(float(np.median(times)), 4)


def controls():
    y,x = np.indices((31,31))
    ramp = x * 64*.34
    for layer in (CASES["fixed"], CASES["steep"]):
        assert not transfer(ramp,layer).any()
    assert not transfer(np.zeros_like(ramp),UNSEEN).any()
    spike = np.zeros_like(ramp)
    spike[10,20] = 4000.
    delta = transfer(spike, UNSEEN, 1)
    assert abs(delta[10,20] + UNSEEN.depth) < 1e-10
    assert np.allclose(delta, transfer(spike.T, UNSEEN, 1).T)
    assert np.array_equal(conserve(np.zeros_like(ramp), 0),np.zeros_like(ramp))
    assert np.allclose(conserve(delta,UNSEEN.depth),delta)


def physical(output, model, tests):
    fixed = CASES["fixed"]
    parent = tests[:,::2,::2]
    start = predict(model,parent,fixed)[0]
    assert np.array_equal(start[:,::2,::2],parent)
    surface = {"linear":linear(parent), "cubic":cubic(parent), "network":start}
    data = {"initialRmseM":{k:rmse(tests,v) for k,v in surface.items()}}
    for key,case in {**CASES, "unseen":UNSEEN}.items():
        target = transfer(tests,case)
        initial, delta = predict(model,parent,case)
        assert np.array_equal(initial,start)
        choices = {k:(v,transfer(v,case)) for k,v in surface.items()}
        choices["joint"] = start,delta
        # Test the cost of computing one chart, including upsampling.
        record = {k:dict(deltaRmseM=rmse(d,target), reliefRmseM=rmse(z+d,tests+target))
                  for k,(z,d) in choices.items()}
        record["unmovedRmseM"] = rmse(0,target)
        data[key] = record
        if key=="unseen":
            i = np.argmax(np.mean(abs(target), axis=(1,2)))
            np.savez(output/'transport.npz', chart=64+i, source=tests[i], truth=target[i],
                     **{k:d[i] for k,(z,d) in choices.items()})
    one = parent[:1]
    data["medianMs"] = {"joint": latency(lambda: predict(model,one,UNSEEN)),
                        "linear":latency(lambda: transfer(linear(one),UNSEEN)),
                        "cubic":latency(lambda: transfer(cubic(one),UNSEEN)),
                        "network":latency(lambda: transfer(predict(model,one,fixed)[0],UNSEEN))}
    return data


def corridor(output, proposed, start, probe, budget=96, rounds=5):
    """Request unseen cells around the proposed route. No supplied path or sea mask."""
    z = proposed.copy()
    known = np.zeros(z.shape,bool)
    known[:,::2,::2] = True
    log = [[] for _ in z]
    status = [None]*len(z)
    for step in range(rounds+1):
        flow = routes(output,z)
        paths = [downstream(r,start) for r in flow]
        if step==0:
            first = paths
        for i,path in enumerate(paths):
            if status[i]:
                continue
            mask = np.zeros((31,31),bool)
            mask.flat[path] = True
            requested = np.flatnonzero(maximum_filter(mask,3) & ~known[i])
            if not len(requested):
                status[i]="covered"
            elif step==rounds:
                status[i]="round limit"
            elif len(requested)+sum(map(len,log[i]))>budget:
                status[i]="budget"
            else:
                log[i].append(requested.tolist())
                z[i].flat[requested] = probe(requested)
                known[i].flat[requested] = True
        if all(status):
            break
    return first, paths, z, log, status


def descent(output, z, start, budget=96):
    def check(field):
        query = f"{start} {budget} " + " ".join(map(str, field.ravel()))
        answer = subprocess.check_output([output / "descent"], input=query, text=True)
        ok, n, *data = map(int, answer.split())
        assert 0 <= n <= budget and len(set(data[:n])) == n
        return dict(certified=bool(ok), reads=data[:n], path=data[n:])

    result = check(z)
    # Destroy every unrequested value, including parents. The sparse result
    # and query order must still be identical, even over a different basin.
    masked = np.full_like(z, -1234.)
    masked.flat[result["reads"]] = z.ravel()[result["reads"]]
    assert check(masked) == result
    return result


def generalization(output, tests, model, diffusion):
    """Fixed starts selected without seeing their catchments. One draw per chart."""
    result = []
    for index, z in enumerate(tests, 64):
        parent = z[None, ::2, ::2].copy()
        methods = {"cubic": cubic(parent),
                   "network": predict(model, parent, CASES["fixed"])[0],
                   "diffusion": generate(diffusion, inputs(parent, CASES["fixed"])[1][0], index)[None]}
        for x in (10, 20):
            for y in (10, 20):
                start = 31*y+x
                record = score(output, z, start, methods, 96)
                record.update(chart=index, start=start, sea=bool(z.flat[start] <= 0))
                result.append(record)
    dry = [r for r in result if not r["sea"]]
    print("Fixed starts on held-out charts", len(dry), "dry of", len(result))
    for method in methods:
        rows = [r["methods"][method] for r in dry]
        print(method, "raw, revised, covered but wrong", *(sum(r[k] for r in rows)
              for k in ("originalPath", "path", "coveredWrong")),
              "median extra", np.median([r["extra"][0] for r in rows]))
    print("Sparse certified", sum(r["descent"]["certified"] for r in dry),
          "median probes", np.median([len(r["descent"]["reads"]) for r in dry]))
    return result


def score(output, reference, start, methods, budget):
    true = downstream(routes(output,[reference])[0],start)
    def probe(indices):
        return reference.ravel()[indices]
    results = {}
    for method,proposals in methods.items():
        raw, paths, fields, requests, state = corridor(output,proposals,start,probe,budget)
        assert np.array_equal(proposals[:,::2,::2],fields[:,::2,::2])
        assert all(sum(map(len,log))<=budget for log in requests)
        results[method] = dict(
            n=len(paths), originalOutlet=sum(p[-1]==true[-1] for p in raw),
            originalPath=sum(p==true for p in raw), outlet=sum(p[-1]==true[-1] for p in paths),
            path=sum(p==true for p in paths), status=dict(Counter(state)),
            coveredWrong=sum(s=="covered" and p!=true for s,p in zip(state,paths)),
            extra=[sum(map(len,l)) for l in requests], rawRmseM=rmse(proposals,reference),
            sample=dict(original=raw[0], revised=paths[0], probes=requests[0]),
        )
    sparse = descent(output, reference, start, budget)
    if sparse["certified"]:
        assert sparse["path"] == true
    return {"truth":true, "methods":results, "descent":sparse}


def evaluate(folder, output, bodies, params, probe):
    controls()
    grid = np.load(folder/"training.npz")["height"]
    assert grid.shape==(80,31,31)
    if params:
        with np.load(params) as archive:
            model = [archive[f'arr_{i}'] for i in range(6)]
    else:
        model = fit(grid[:64])
    np.savez(output/'predictor.npz',*model)
    x = inputs(grid[64:65, ::2, ::2], UNSEEN)[0]
    np.testing.assert_allclose(infer(model, x), forward(model, x)[-1], atol=1e-12)
    data = {"physical":physical(output,model,grid[64:]),"routing":{}}
    denoise = np.load(folder/"learned.npz")
    diffusion = [denoise[f'arr_{i}'] for i in range(6)], float(denoise['factor'])
    for name in ("route", "descent"):
        subprocess.run(["c++", "-O2", "-std=c++17", "-I", bodies, HERE/(name+".cpp"),
                        "-o", output/name], check=True)
    data["heldOut"] = generalization(output, grid[64:], model, diffusion)
    studies = json.loads((folder/"stats.json").read_text())
    centers = {str(seed): (lat, lon) for seed, _, lat, lon, _ in WORLDS}
    centers["seam"] = WEST[:2]
    terrain = {"5158": "1-plates-sea0.5", "17305": "1-plates-sea0.34", "seam": "1-plates-sea0.5"}
    for name in terrain:
        z = np.load(folder/(name+".npz"))["Original"]
        parent = z[None,::2,::2].copy()
        base = inputs(parent, CASES["fixed"])[1]
        methods = {"linear":linear(parent), "cubic":cubic(parent),
                   "network":predict(model,parent,CASES["fixed"])[0],
                   "diffusion":np.stack([generate(diffusion,base[0],i) for i in range(32)])}
        assert all(np.array_equal(a[:,::2,::2],np.broadcast_to(parent,a[:,::2,::2].shape)) for a in methods.values())
        # Hold out all non-parent elevations, including the previous locked water band.
        record = score(output,z,studies[name]["head"],methods,96)
        assert record["truth"] == studies[name]["samples"][0]["path"]
        # Independently replay the exact query list on Ray. Only the centre
        # of each footprint is used, not its four ancillary measurements.
        sparse = record["descent"]
        indices = sparse["reads"]
        points = [position(centers[name], i%31-15, i//31-15) for i in indices]
        measured = sample(probe, points, time.monotonic()+30, terrain[name])
        fresh = np.full_like(z, -1234.)
        fresh.flat[indices] = measured
        assert sparse["certified"] and descent(output, fresh, record["truth"][0]) == sparse
        error = float(np.max(abs(z.ravel()[indices]-measured)))
        assert error < 1e-6
        record.update(terrain=terrain[name], maxProbeDifferenceM=error)
        data["routing"][name] = record
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--bodies",type=Path,default=HERE.parents[2]/"bodies")
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--probe", type=Path, default=HERE.parents[2]/"ray/build/wind_fetch")
    args=parser.parse_args()
    args.output.mkdir(parents=True)
    data=evaluate(args.pilot,args.output,args.bodies,args.weights,args.probe)
    (args.output/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    print("Held-out initial terrain RMSE (m)",data["physical"]["initialRmseM"])
    for name,row in data["routing"].items():
        print(name,{k:[s["originalPath"],s["path"],s["n"]] for k,s in row["methods"].items()})
