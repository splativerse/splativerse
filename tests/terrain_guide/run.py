"""Offline regional terrain study. Requires NumPy, SciPy, a compiler and the ordinary survey builds."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
from scipy.ndimage import binary_dilation, maximum_filter
from denoiser import train, generate, condition
from train_sites import training_charts, sample, position

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from charts import load_charts  # noqa: E402

shape = (31, 31)
mask = np.ones(shape, bool)
mask[::2, ::2] = False


def read(chart):
    target = chart["targets"][0]
    grid = target["bodies.landscape-spacing"]["grid"]
    depths = np.array(grid["groundM"]).reshape(shape) - grid["seaLevelM"]
    return depths, np.array(target["bodies.catchment-area"]["route"]["receivers"])


def routes(output, series):
    data = "".join(" ".join(map(str, z.ravel())) + "\n" for z in series)
    ans = subprocess.check_output([output / "route"], input=data, text=True)
    return np.fromstring(ans, sep=" ", dtype=int).reshape(len(series), -1)


def downstream(r, start):
    out = [start]
    while r[out[-1]] >= 0:
        out.append(int(r[out[-1]]))
        assert len(out) <= 961
    return out


def terrain_tests(output, model, name, z, ref, path, area):
    coarse = condition(z[None])[0][0]
    # Fix sea nodes, the first inland band and all parent samples.
    protect = binary_dilation(z <= 0, structure=np.ones((3, 3))) | ~mask

    def safe(v):
        return np.where(protect, z, np.maximum(0.001, v))

    active = ~protect
    source = safe(coarse)
    assert np.any(active)
    stats_list = []
    test = [("Original", z), ("Linear", source)]
    times = []
    for seed in range(32):
        start = time.perf_counter()
        pred = generate(model, z, seed)
        times.append(time.perf_counter() - start)
        noise = np.random.default_rng(seed).normal(size=shape)
        noise = coarse + noise * (
            np.linalg.norm((pred - coarse)[active]) / np.linalg.norm(noise[active])
        )
        test.extend([("Noise", safe(noise)), ("Learned", safe(pred))])
    # Repeat in reverse request order, including a different fine input with the same parents.
    proposals = [v for k, v in test if k == "Learned"]
    for j in reversed(range(32)):
        assert np.array_equal(safe(generate(model, coarse, j)), proposals[j])
    assert np.array_equal(routes(output, [z])[0], ref)
    # Upper bound using the full native height field as a constraint oracle.
    # Every altered link backs off all samples in a single 3x3 neighbourhood.
    # Re-run the authoritative flood each round to catch flat and spill effects.
    proposed = np.stack(proposals)
    start = time.perf_counter()
    corrected = proposed.copy()
    moved = []
    for it in range(12):
        bad = (routes(output, corrected) != ref).reshape(corrected.shape)
        moved.append(int(bad.sum()))
        if not bad.any():
            break
        edit = maximum_filter(bad, size=(1, 3, 3))
        corrected[edit] = (0.5 * (corrected + z) if it < 8 else np.broadcast_to(z, corrected.shape))[
            edit
        ]
    final = (routes(output, corrected) != ref).any(axis=1)
    corrected[final] = z
    guardMs = 1000 * (time.perf_counter() - start) / len(corrected)

    test.extend(("Constrained", v) for v in corrected)
    r = routes(output, [v for _, v in test])
    assert path == downstream(ref, path[0])
    for (kind, v), flow in zip(test, r, strict=True):
        assert np.array_equal(z <= 0, v <= 0)
        assert np.array_equal(z[::2, ::2], v[::2, ::2])
        segment = downstream(flow, path[0])
        dryEdge = bool(v.ravel()[segment[-1]] > 0)
        if dryEdge:
            assert any(x in (0, 30) for x in divmod(segment[-1], 31))
        if kind == "Constrained":
            assert np.array_equal(flow, ref)
        rise = np.hypot(*np.gradient(v, 64))
        changes = np.abs(v - z)
        stats_list.append(
            dict(
                kind=kind,
                outlet=segment[-1],
                dryEdge=dryEdge,
                samePath=segment == path,
                sameOutlet=segment[-1] == path[-1],
                correct=int(sum(flow[area] == ref[area])),
                rmseM=float(np.sqrt(np.mean(changes[active] ** 2))),
                maxChangeM=float(np.max(changes[area // 31, area % 31])),
                gradeP95=float(np.percentile(rise[z > 0], 95)),
                residual=float(np.std((v - coarse)[active])),
                path=segment,
            )
        )
    times = np.array(times)
    result = dict(
        guardMs=guardMs,
        fallback=int(final.sum()),
        conflicts=moved,
        head=path[0],
        outlet=path[-1],
        medianMs=1000 * float(np.median(times)),
        p95Ms=1000 * float(np.percentile(times, 95)),
        active=int(active.sum()),
        nodes=len(area),
        samples=stats_list,
        summary={},
    )
    for kind in ("Original", "Linear", "Noise", "Learned", "Constrained"):
        selected = [row for row in stats_list if row["kind"] == kind]
        summary = {
            key: round(float(np.mean([d[key] for d in selected])), 4)
            for key in ("correct", "rmseM", "maxChangeM", "gradeP95", "residual")
        }
        summary.update(
            total=len(selected),
            dryEdges=sum(d["dryEdge"] for d in selected),
            samePath=sum(d["samePath"] for d in selected),
            sameOutlet=sum(d["sameOutlet"] for d in selected),
        )
        result["summary"][kind] = summary

    result["retainedRms"] = float(np.linalg.norm(corrected - z) / np.linalg.norm(proposed - z))
    np.savez(
        output / (name + ".npz"),
        **{kind: next(v for k, v in test if k == kind) for kind in result["summary"]},
    )
    print(name, result["summary"]["Learned"], flush=True)
    return result


def window_test(model, probe, chart, record, translated):
    z, ref = read(chart)
    other = read(translated)[0]

    def candidate(land, seed):
        exclude = binary_dilation(land <= 0, structure=np.ones((3, 3))) | ~mask
        return np.where(exclude, land, np.maximum(0.001, generate(model, land, seed)))

    indices = np.array(record)

    # The independent chart moves east and south by a cell.
    def error(a, b):
        return float(np.max(np.abs(a.ravel()[indices] - b.ravel()[indices + 30])))

    out = {
        "referenceShiftM": error(z, other),
        "maxShiftM": [error(candidate(z, i), candidate(other, i)) for i in range(32)],
    }
    origin = tuple(chart["anchor"][k + "Deg"] for k in ["latitude", "longitude"])
    pts = [position(origin, x - 15, y - 15) for y in range(-24, 57, 2) for x in range(-24, 57, 2)]
    heights = np.concatenate(
        [sample(probe, pts[i : i + 900], time.monotonic() + 30) for i in range(0, len(pts), 900)]
    )
    coarse = heights.reshape(41, 41)
    scale = condition(z[None])[1].item()

    def noise(seed, x0, y0, width):
        # Deterministic row generators. Skip from fixed left extent, independent of request order.
        return np.array(
            [
                np.random.default_rng([seed, y + 24]).normal(size=x0 + 24 + width)[x0 + 24 :]
                for y in range(y0, y0 + width)
            ]
        )

    def request(x, y, border, seed, shared=True):
        # Round the requested rectangle out to parent nodes.
        i, j = x // 2 - border // 2, y // 2 - border // 2
        width = 33 + border * 2
        w = width // 2 + 1
        z0 = np.zeros((width, width))
        z0[::2, ::2] = coarse[j + 12 : j + 12 + w, i + 12 : i + 12 + w]
        rough = noise(seed, i * 2, j * 2, width)
        start = time.perf_counter()
        tile = generate(model, z0, seed, rough, scale if shared else None)
        ms = (time.perf_counter() - start) * 1000
        tx, ty = x - 2 * i, y - 2 * j
        return tile[ty : ty + 31, tx : tx + 31].copy(), ms

    wet = binary_dilation(z <= 0, structure=np.ones((3, 3)))
    keep = np.zeros(z.shape, bool)
    keep[::2, ::2] = True

    def lock(v):
        return np.where(wet, z, np.maximum(0.001, v))

    for b, shared in [(0, False), (0, True), (6, True), (20, True)]:
        samples = []
        ms = []
        errors = []
        slopes = []
        for seed in range(8):
            offsets = [(0, 0), (3, -3)]
            if seed % 2:
                offsets.reverse()
            tiles = {}
            for xy in offsets:
                tiles[xy], t = request(*xy, b, seed, shared)
                ms.append(t)
            a = tiles[(0, 0)]
            c = tiles[(3, -3)]
            assert np.max(np.abs(z[keep] - a[keep])) < 0.001
            dif = a[:28, 3:] - c[3:, :28]
            errors.append(np.abs(dif).max().item())
            slopes.append(float(np.hypot(*np.gradient(dif, 64)).max()))
            samples.append(lock(a))

        results = dict(
            maxM=max(errors),
            medianMaxM=float(np.median(errors)),
            maxGradeChange=max(slopes),
            medianMs=float(np.median(ms)),
            parentGrid=(17 + b) ** 2,
        )
        out[str(b) + ("-local" if not shared else "-fixed")] = results
        print(b, shared, results, flush=True)
        if b == 20:
            assert max(errors) < 1e-9
            assert np.array_equal(samples[0], lock(request(0, 0, b, 0)[0]))

    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for the study")
    parser.add_argument("--bodies", type=Path, default=HERE.parents[2] / "bodies")
    parser.add_argument("--probe", type=Path, default=HERE.parents[2] / "ray/build/wind_fetch")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O2",
            "-I",
            str(args.bodies),
            str(HERE / "route.cpp"),
            "-o",
            str(output / "route"),
        ],
        check=True,
    )
    os.environ["SPLATIVERSE_TERRAIN_PROBE"] = str(args.probe.resolve(strict=True))
    charts, translated = load_charts()
    heights, coords = training_charts(args.probe)
    np.savez_compressed(output / "training.npz", height=heights, coords=coords)
    model, stats = train(heights)
    np.savez(output / "learned.npz", *model[0], factor=model[1])
    for name, (chart, path, area) in charts.items():
        z, ref = read(chart)
        stats[name] = terrain_tests(output, model, name, z, ref, path, np.array(area))
    chart, _, members = charts["seam"]
    stats["windows"] = window_test(model, args.probe, chart, members, translated)
    (output / "stats.json").write_text(json.dumps(stats, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
