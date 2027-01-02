"""Measure terrain replay using ordinary Splat --log events and RAY_LOG_FRAMES=1."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import math
from pathlib import Path
import re
import threading
import time


@contextmanager
def observe_loads(path):
    """Time Navigator's flushed loading events even while Ray's frame clock is idle."""
    stopped = threading.Event()
    loads = []

    def follow():
        while not path.exists():
            if stopped.wait(.01):
                return
        start = None
        with path.open("rb") as stream:
            partial = b""
            while True:
                partial += stream.readline()
                if not partial.endswith(b"\n"):
                    if stopped.wait(.005):
                        return
                    continue
                if b'"changed":"loading"' in partial:
                    now = time.monotonic()
                    state = json.loads(partial)["to"]
                    if "for" in state and start is None:
                        start = now
                    elif "done" in state and start is not None:
                        loads.append(dict(state, elapsedMs=round(1000 * (now - start), 1)))
                        start = None
                partial = b""

    with ThreadPoolExecutor(max_workers=1) as executor:
        reader = executor.submit(follow)
        try:
            yield loads
        finally:
            stopped.set()
            reader.result()


def tails(values):
    if not values:
        return None
    ordered = sorted(values)
    return dict(count=len(values), **{
        f"p{q}": ordered[math.ceil(len(ordered) * q / 100) - 1] for q in (50, 95, 99, 100)
    })


def compare(a, b):
    return {
        "positionM": math.dist(a["position"], b["position"]),
        "forwardDelta": math.dist(a["forward"], b["forward"]),
        "upDelta": math.dist(a["up"], b["up"]),
        "sameLens": a["focalLengthMm"] == b["focalLengthMm"],
        "sameEpoch": a.get("epochSeconds") == b.get("epochSeconds"),
    }


def measure(events, since=None, until=None, *, windows=None):
    """The interval logged by Ray resets on idle. Never subtract across an idle gap."""
    intervals, gpu = [], []
    serials, sources, changes = set(), {}, []
    resets = 0
    first_frame = None
    for event in events:
        line = event.get("ray", "")
        if line.startswith("frame ") and " | at " in line:
            serial = int(re.search(r" scene-serial (\d+)", line)[1])
            at = int(re.search(r" handoff-ns (\d+)", line)[1]) / 1e9
            if first_frame is None:
                first_frame = at
            if (since is not None and at < since) or (until is not None and at > until):
                continue
            if windows is not None and not any(a <= at < b for a, b in windows):
                continue
            args = line.split()
            interval, cost = float(args[1]), float(args[5])
            if interval > 0:
                intervals.append(interval)
            else:
                resets += 1
            if cost > 0:
                gpu.append(cost)
            serials.add(serial)
        if event.get("changed") != "session":
            continue
        pose = event["to"].get("pose", {})
        digest = pose.get("terrain", {}).get("heightSource")
        if not digest:
            continue
        serial = pose["sceneSerial"]
        if sources.setdefault(serial, digest) != digest:
            raise ValueError(f"Mixed terrain within scene serial {serial}")
        if changes and changes[-1][0] == serial:
            changes[-1][2] = pose
        else:
            changes.append([serial, pose, pose])
    if first_frame is None or not intervals:
        raise ValueError("No active frame intervals. Enable RAY_LOG_FRAMES=1 and --log.")
    return dict(firstHandoff=first_frame, frameMs=tails(intervals), gpuMs=tails(gpu),
                resets=resets, sources=sources,
                changes=[dict(previous=a, current=b, **compare(before, after))
                         for (a, _, before), (b, after, _) in zip(changes, changes[1:])
                         if a in serials and b in serials and b == a + 1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path)
    parser.add_argument("--since", type=float, help="First monotonic handoff time in seconds")
    parser.add_argument("--until", type=float, help="Last monotonic handoff time in seconds")
    args = parser.parse_args()
    with args.events.open() as data:
        print(json.dumps(measure(map(json.loads, data), args.since, args.until), indent=2))
