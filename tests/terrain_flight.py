"""Fly one M7.8 control through ordinary Splat. Use a fresh output directory."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import time

from terrain_frames import measure, compare, observe_loads


SITES = {
    "fir": (704, "p2", "30,-68"),
    "wash": (704, "p2", "35.75657858,-68.01558495"),
    "coast": (9354, "p6", "-5.6371012,67.4764364"),
    "wet": (704, "p2", "37.56491188446,-129.72430336"),
}


class Flight:
    def __init__(self, process, folder, start, motion):
        self.process = process
        self.folder = folder
        self.start = start
        self.marks = {}
        self.motion = motion

    def mark(self, phase):
        self.marks[phase] = time.monotonic() - self.start

    def request(self, command, prefix, timeout=30):
        # Read only subsequent replies. In particular, never treat the last
        # successful sample as the answer to a cancelled travel command.
        with (self.folder / "session.log").open(errors="replace") as replies:
            replies.seek(0, 2)
            print(command, file=self.process.stdin, flush=True)
            end = time.monotonic() + timeout
            partial = ""
            while time.monotonic() < end:
                partial += replies.readline()
                if not partial.endswith("\n"):
                    if self.process.poll() is not None:
                        raise RuntimeError(f"Splat exited during {command}")
                    time.sleep(.05)
                    continue
                if partial.startswith(("Cannot read ", "Rejected scene command", "looks does not answer")):
                    raise RuntimeError(partial.rstrip())
                if partial.startswith(prefix):
                    return partial.rstrip()
                partial = ""
        raise TimeoutError(f"No reply to {command} in {timeout} s")

    def pose(self):
        view = json.loads(self.request("whereami", '{"address"'))
        grid = view["terrain"].get("weatherGrid", {})
        if grid.get("currentSpans", 0) and grid.get("currentHeight") != view["terrain"]["heightSource"]:
            raise RuntimeError("Current geometry belongs to a different terrain revision")
        return view

    def survey(self, before, timeout):
        end = time.monotonic() + timeout
        pending = False
        while time.monotonic() < end:
            line = self.request("tool terrain-status", "Last approach selected")
            if " failed " in line or " deferred " in line:
                raise RuntimeError(line)
            if "selected joined" not in line:
                pending = True
            elif " ready." in line:
                current = self.pose()
                if not pending or current["sceneSerial"] != before["sceneSerial"]:
                    return current
            time.sleep(2)
        raise TimeoutError("No joined survey")

    def capture(self, phase):
        self.mark(phase)
        self.request("ray screenshot", "Saved screenshot ")
        time.sleep(1)

    def leg(self, orbit, position, descend, height=None):
        phase = "down" if descend else "up"
        planet = orbit["address"].split("@")[0]
        self.mark(phase)
        address = "0,130,-12 surface" if descend else "5000000,0,-90"
        if descend and height is not None:
            address = f"{height},130,-12"
        print(f"ray fly-to {planet}@{position},{address}", file=self.process.stdin, flush=True)
        time.sleep(1)
        end = time.monotonic() + 60
        captured = set()
        while time.monotonic() < end:
            view = self.pose()
            if (view["sceneSerial"] != orbit["sceneSerial"] or
                    view["terrain"]["heightSource"] != orbit["terrain"]["heightSource"]):
                raise RuntimeError(f"Terrain changed on the way {phase}")
            if self.motion and view["navigation"] == "journey":
                band = int(math.log10(max(1, view["heightM"])))
                if 3 <= band <= 5 and band not in captured:
                    self.mark(f"{phase}-1e{band}")
                    self.request("ray screenshot", "Saved screenshot ")
                    captured.add(band)
            if view["navigation"] != "journey" and (
                view["heightM"] < 50000 if descend else view["heightM"] > 4800000
            ):
                time.sleep(1.5)
                return self.pose()
            time.sleep(.5)
        raise TimeoutError(f"Did not finish {phase}")

    def replay(self, site, online, timeout, epoch, height):
        _, body, position = SITES[site]
        command = f"clock set {epoch}; at {body}; go {body} {position.replace(',', ' ')} orbit"
        self.request(command, "Ray shows ", 90)
        self.mark("loaded")
        print("ray resolution 960 600", file=self.process.stdin, flush=True)
        time.sleep(2)
        initial = self.pose()
        orbit = self.survey(initial, timeout) if online else initial
        delta = compare(initial, orbit)
        if (delta["positionM"] > .05 or delta["forwardDelta"] > 1e-6 or
                delta["upDelta"] > 1e-6 or not delta["sameLens"] or not delta["sameEpoch"]):
            raise RuntimeError(f"Camera changed during preparation {delta}")
        self.capture("orbit")
        ground = self.leg(orbit, position, True, height)
        if height is not None and abs(ground["heightM"] - height) > .25:
            raise RuntimeError(f"Missed requested height {height}")
        self.capture("ground")
        back = self.leg(orbit, position, False)
        self.capture("return")
        for view in (orbit, ground, back):
            if (view["pixels"] != [960, 600] or view["epochSeconds"] != epoch or
                    view["exposureMode"] != initial["exposureMode"] or
                    view["exposureStops"] != initial["exposureStops"] or
                    view["sceneSerial"] != orbit["sceneSerial"] or
                    view["terrain"]["heightSource"] != orbit["terrain"]["heightSource"]):
                raise RuntimeError("Changed resolution, lighting, exposure or survey during replay")
        if math.dist(back["position"], orbit["position"]) > 1:
            raise RuntimeError("Camera missed the return position")
        grid = ground["terrain"].get("weatherGrid", {})
        return dict(marks=self.marks, transfer=delta, height=orbit["terrain"]["heightSource"],
                    currentSpans=grid.get("currentSpans", 0), currentMotion=grid.get("currentMotion", False),
                    ground=ground["address"], epoch=epoch, exposure=orbit["exposureMode"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", choices=SITES)
    parser.add_argument("output", type=Path)
    parser.add_argument("--app", type=Path, default=Path(__file__).resolve().parents[1] / "splat")
    parser.add_argument("--studies", type=Path)
    parser.add_argument("--gpu", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--timeout", type=float, default=1200)
    parser.add_argument("--height", type=float, help="Absolute destination in metres above the reference radius")
    parser.add_argument("--epoch", type=int, default=18000, help="Hold the physical clock at this second")
    parser.add_argument("--motion", action="store_true", help="Capture extra frames during travel. Exclude from timings.")
    args = parser.parse_args()
    if args.gpu and not args.studies:
        parser.error("--gpu requires --studies")
    folder = args.output.resolve()
    folder.mkdir(parents=True)
    settings = folder / "settings"
    settings.mkdir()
    (folder / "pixels").mkdir()
    (settings / "config.json").write_text(json.dumps({"ray": {"screenshotDirectory": str(folder / "pixels")}}))
    env = dict(os.environ, RAY_LOG_FRAMES="1", SPLATIVERSE_SETTINGS=str(settings),
               SPLATIVERSE_OUTPUT=str(folder / "output"))
    if args.cache:
        env["SPLATIVERSE_TERRAIN_CACHE"] = str(args.cache.resolve())
    elif args.studies:
        env["SPLATIVERSE_TERRAIN_CACHE"] = str(folder / "cache")
    events = folder / "events.jsonl"
    command = [args.app.absolute(), str(SITES[args.site][0]), "--with",
               "biosphere", "--terminal", "--no-session", "--log", events]
    if args.studies:
        command.extend(["--online-terrain", args.studies])
    if args.gpu:
        command.extend(["--terrain-gpu", args.gpu])
    start = time.monotonic()
    with observe_loads(events) as loads, (folder / "session.log").open("w") as log, subprocess.Popen(
            command, env=env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True) as p:
        try:
            result = Flight(p, folder, start, args.motion).replay(args.site, bool(args.studies), args.timeout, args.epoch, args.height)
        finally:
            if p.poll() is None:
                print("quit yes", file=p.stdin, flush=True)
                try:
                    p.wait(30)
                except subprocess.TimeoutExpired:
                    p.terminate()
    if p.returncode:
        raise RuntimeError(f"Splat exited with code {p.returncode}")
    # The synchronous screenshot writer can add over 100 ms on a hold.
    # Include the settling frames on each leg, ending before its capture.
    marks = result["marks"]
    legs = [(start + marks[a], start + marks[b]) for a, b in (("down", "ground"), ("up", "return"))]
    with events.open() as data:
        stats = measure(map(json.loads, data), windows=legs)
    result["firstFrameSeconds"] = stats.pop("firstHandoff") - start
    result["loads"] = loads
    result["motionCaptures"] = args.motion
    result["flight"] = stats
    (folder / "results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
