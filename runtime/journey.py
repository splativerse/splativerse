"""Exercise Navigator and Ray together in a fresh session, retaining both movies."""
import argparse
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import socket
import shutil
import subprocess as sp
import tempfile
import time

from .virtual_ui import desktop, recording

APP = Path(__file__).resolve().parents[1] / "splat"
FIELDS = ("at", "selection", "spot", "shown", "running", "loading", "observer")


class Watch:
    """Only read the observation socket. Input goes to the UI or session stdin."""
    def __init__(self, link):
        self.link = link
        self.pending = b""
        self.state = {}
        self.pose_changes = 0
        link.setblocking(False)

    def read(self):
        while True:
            try:
                data = self.link.recv(65536)
            except BlockingIOError:
                return self.state.copy()
            if not data:
                raise OSError("Session closed during observation")
            self.pending += data
            while b"\n" in self.pending:
                row, self.pending = self.pending.split(b"\n", 1)
                event = json.loads(row)
                if "now" in event:
                    self.state = {k: event["now"][k] for k in FIELDS}
                key = event.get("changed")
                if key in FIELDS:
                    if key == "observer" and self.state.get(key) != event["to"]:
                        self.pose_changes += 1
                    self.state[key] = event["to"]
                    if key == "loading" and event["to"].get("done") == "shows":
                        self.state["loading"] = {}
                    if key == "selection":
                        self.state["spot"] = event.get("spot", "")


@contextmanager
def session(folder, tmp):
    control, watch = tmp + '/control', tmp + '/watch'
    env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=str(folder),
               QT_FORCE_STDERR_LOGGING='1')
    args = [APP, '190', '--terminal', '--socket', control, '--watch-socket', watch]
    with (folder / "session.log").open('x') as log, sp.Popen(
            args, stdin=sp.PIPE, stdout=log, stderr=sp.STDOUT, env=env, text=True) as proc:
        def send(line):
            proc.stdin.write(line + '\n')
            proc.stdin.flush()

        try:
            with socket.socket(socket.AF_UNIX) as sock:
                deadline = time.monotonic() + 120
                while not Path(watch).exists():
                    if time.monotonic() > deadline or proc.poll() is not None:
                        raise TimeoutError("Session unavailable. See session.log")
                    time.sleep(.1)
                sock.connect(watch)
                feed = Watch(sock)
                send('set follow on\nset night on\nat p12\ngo p12 orbit')
                while True:
                    state = feed.read()
                    pose = state.get("observer", {})
                    if (state.get("shown") == pose.get("body") == "p12" and not state["loading"]
                            and pose.get("heightM", 0) > 4_000_000 and "latitudeDeg" in pose):
                        break
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"No settled orbital view. See session.log. {state}")
                    time.sleep(.1)
                with desktop([APP, 'attach', control]) as ui:
                    send('ray record viewpoint')
                    try:
                        yield ui, feed
                    finally:
                        send('ray record stop')
        finally:
            if proc.poll() is None:
                try:
                    send("quit yes")
                    proc.wait(12)
                except (BrokenPipeError, sp.TimeoutExpired):
                    proc.terminate()
                    try:
                        proc.wait(3)
                    except sp.TimeoutExpired:
                        proc.kill()


def target(spot):
    lat, ns, lon, ew = spot.split()
    return float(lat) * (-1 if ns == 'S' else 1), float(lon) * (-1 if ew == 'W' else 1)


def arrived(pose, point):
    if 'latitudeDeg' not in pose or 'longitudeDeg' not in pose:
        return False
    return (abs(pose['latitudeDeg'] - point[0]) < .001
            and abs(math.remainder(pose['longitudeDeg'] - point[1], 360)) < .001
            and pose.get('heightM', math.inf) < 100_000)


def standpoint(ui, feed, frame, checks):
    initial = feed.read()['observer']
    revision = feed.pose_changes
    if not initial or initial.get('heightM', 0) < 4_000_000:
        raise ValueError("Lost orbital camera before the first action")

    def check(name, action, expectation, matches, hold=True):
        before = feed.read()
        start = time.monotonic()
        if not hold and (before["spot"] != chosen["spot"] or before["selection"] != "p12"
                         or feed.pose_changes != revision):
            raise ValueError("The observer or selected destination changed before Jump here")
        if action:
            getattr(ui, action[0])(*action[1:])
        problem = None
        stable = None
        while True:
            after = feed.read()
            row = frame(after, name, expectation, initial)
            now = time.monotonic()
            if hold and (feed.pose_changes != revision or after['loading'] or after['shown'] != "p12"):
                problem = 'Browsing moved or lost the observer'
                break
            if matches(after):
                if stable is None:
                    stable = now
                elif now - stable >= 1:
                    break
            else:
                stable = None
            if now - start > (6 if hold else 45):
                problem = "Expected state did not settle"
                break
        result = dict(step=name, input=action, expected=expectation, before=before, after=after,
                      frameNumber=row["frameNumber"], timeMs=row["timeMs"], error=problem)
        checks.write(json.dumps(result) + '\n')
        checks.flush()
        if problem:
            raise ValueError(f"{name} failed. {problem}. See checks.jsonl")
        print(f"Passed {name} at {row['timeMs']/1000:.1f}s", flush=True)
        return after

    check("Observe p12", None, "Orbit with no selection", lambda s: s['at'] == 'p12' and not s['spot'])
    first = check("Inspect a point", ("click", 585, 310), "Pick a point and hold orbit",
                  lambda s: s['selection'] == 'p12' and s['spot'])
    check("Dismiss the card", ("key", "Escape"), "Clear the candidate and hold orbit",
          lambda s: s['at'] == 'p12' and not s['spot'])
    chosen = check("Choose another point", ("click", 665, 320), "Change the candidate and hold orbit",
                   lambda s: s['selection'] == 'p12' and s['spot'] and s['spot'] != first['spot'])
    point = target(chosen['spot'])
    check("Jump here", ("click", 192, 700), f"Reach p12 at {chosen['spot']} near the surface",
          lambda s: (not s['loading'] and s['observer'].get('body') == 'p12'
                     and arrived(s['observer'], point)), hold=False)
    return point


def verify_viewpoint(folder, point):
    movies = list(folder.glob('viewpoint-*.mp4'))
    if len(movies) != 1 or not movies[0].stat().st_size:
        raise OSError('Ray recording missing. See session.log')
    with movies[0].with_suffix('.jsonl').open() as stream:
        first = json.loads(stream.readline())
        last = first
        for line in stream:
            last = json.loads(line)
    if (first.get('heightM', 0) < 4_000_000 or last.get("navigation") != "walk"
            or not last.get("scene", "").endswith("/p12.scene") or not arrived(last, point)):
        raise ValueError("Ray's own camera log does not confirm the journey")
    print(f"Ray confirmed landing at {last['address']}")


def journey(args):
    parser = argparse.ArgumentParser(prog='splat journey', description=__doc__)
    parser.add_argument('route', choices=['standpoint'])
    parser.add_argument('--output', type=Path, help='create a new directory for this run')
    opt = parser.parse_args(args)
    for command in ("xvfb-run", "xauth", "ffmpeg"):
        if not shutil.which(command):
            parser.error(f"install {command} to run this journey")
    try:
        import Xlib.ext.xtest
        import PIL.Image
    except ImportError:
        parser.error("install Python Xlib and Pillow to run this journey")
    root = Path(os.environ.get('SPLATIVERSE_OUTPUT', APP.parent / 'output'))
    folder = (opt.output or root / time.strftime('standpoint-%Y%m%d-%H%M%S')).resolve()
    folder.mkdir(mode=0o700, parents=True)
    print(f"Journey evidence in {folder}", flush=True)
    with tempfile.TemporaryDirectory() as tmp, session(folder, tmp) as (ui, feed):
        with recording(ui, folder) as frame, (folder / 'checks.jsonl').open('x') as checks:
            point = standpoint(ui, feed, frame, checks)
    verify_viewpoint(folder, point)
