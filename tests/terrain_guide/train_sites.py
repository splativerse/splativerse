"""Bounded offline sampling for the terrain guide experiment on one Ray terrain."""

from concurrent.futures import ThreadPoolExecutor
import json
import math
import random
import subprocess
import time

import numpy as np


TERRAIN = "1-plates-sea0.5"
RADIUS = 6371000.0
SPACING = 64.0
HALF = 15
# The corners lie 0.0123 degrees from centre. Leave margin on every exclusion.
MARGIN = math.radians(3.05)
COASTS = ((22.0, -151.0), (39.0, -71.0), (22.6957669, -151.4135428), (39.2745271, -70.9218431))


def _vector(site):
    lat, lon = map(math.radians, site)
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def _away(site, others):
    v = _vector(site)
    return all(math.dist(v, _vector(p)) > 2 * math.sin(MARGIN / 2) for p in others)


def _seam_distance(site):
    # Angular distance to the closest cube-face bisector on the unit sphere.
    a, b, _ = sorted(map(abs, _vector(site)), reverse=True)
    return math.asin((a - b) / math.sqrt(2))


def position(centre, x, y):
    """Return latitude and longitude in degrees for offsets in 64 m cells east and north."""
    lat, lon = map(math.radians, centre)
    a, b = math.hypot(x, y) * SPACING / RADIUS, math.atan2(x, y)
    phi = math.asin(math.sin(lat) * math.cos(a) + math.cos(lat) * math.sin(a) * math.cos(b))
    delta = math.atan2(
        math.sin(b) * math.sin(a) * math.cos(lat), math.cos(a) - math.sin(lat) * math.sin(phi)
    )
    return math.degrees(phi), (math.degrees(lon + delta) + 180) % 360 - 180


def sample(probe, sites, deadline, terrain=TERRAIN):
    """Read metres above sea level in request order before an absolute monotonic deadline."""
    if not 1 <= len(sites) <= 1024:
        raise ValueError("wind_fetch expects 1 to 1024 sites per batch")
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Terrain sampling budget exhausted")
    data = json.loads(
        subprocess.check_output(
            [probe, "--footprints", terrain, "2", "2"],
            input=json.dumps(sites, allow_nan=False),
            text=True,
            timeout=min(20, remaining),
        )
    )
    values = []
    for record, expected in zip(data, sites, strict=True):
        centre = record["points"][0]
        actual = centre["latitudeDeg"], centre["longitudeDeg"]
        if (
            centre["name"] != "center"
            or centre["referenceRadiusM"] != RADIUS
            or centre["cellM"] != 2
            or centre["terrain"] != terrain
            or not math.dist(actual, expected) < 1e-8
        ):
            raise ValueError(f"Unexpected terrain probe response for {expected}")
        values.append(centre["groundM"] - centre["seaLevelM"])
    if not np.isfinite(values).all():
        raise ValueError("Non-finite terrain elevation")
    return np.array(values)


def _select(probe, deadline):
    # Uniform in sin(latitude) and longitude. Screen 24 centres per equal-area bin.
    rng = random.Random(6117)
    bins = [[] for _ in range(40)]
    for i, group in enumerate(bins):
        for _ in range(512):
            lat = math.degrees(math.asin((i // 8 + rng.random()) * 0.4 - 1))
            lon = (i % 8 + rng.random()) * 45 - 180
            site = (lat, lon)
            if _seam_distance(site) > MARGIN and _away(site, COASTS):
                group.append(site)
                if len(group) == 24:
                    break
        else:
            raise RuntimeError(f"Not enough candidates in bin {i}")
    heights = sample(probe, [p for group in bins for p in group], deadline).reshape(40, 24)
    # Alternate low, high and ordinary exposed terrain. A water-only bin
    # supplies no chart. Draw additional sites from the remaining bins.
    land = [[(p, h) for p, h in zip(group, row) if h > 0] for group, row in zip(bins, heights)]
    chosen = []
    for turn in range(24):
        for i, group in enumerate(land):
            eligible = [(p, h) for p, h in group if _away(p, chosen)]
            if not eligible:
                continue
            mode = (turn + i) % 3
            site, _ = (
                min(eligible, key=lambda v: v[1])
                if mode == 0
                else max(eligible, key=lambda v: v[1])
                if mode == 1
                else eligible[0]
            )
            chosen.append(site)
            if len(chosen) == 80:
                return chosen
    raise RuntimeError("Not enough exposed sites")


def training_charts(probe):
    """Return (80,31,31) metres above sea, increasing north by row, and (80,2) lat/lon degrees."""
    deadline = time.monotonic() + 115
    coords = _select(probe, deadline)
    indices = range(-HALF, HALF + 1)

    def chart(centre):
        sites = [position(centre, x, y) for y in indices for x in indices]
        height = sample(probe, sites, deadline).reshape(len(indices), len(indices))
        if height[HALF, HALF] <= 0:
            raise ValueError(f"Dry centre changed on resampling {centre}")
        return height

    with ThreadPoolExecutor(max_workers=4) as workers:
        height = np.stack(list(workers.map(chart, coords)))
    return height, np.array(coords)
