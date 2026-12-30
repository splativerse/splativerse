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


def location(pose):
    # Browsing can move the live camera outside the inspected system.
    return {k: v for k, v in pose.items() if k != "outsideScope"}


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
                    self.state["host"] = event["now"]["neighborhood"].get("current", "home")
                key = event.get("changed")
                if key == "neighborhood":
                    self.state["host"] = event["to"].get("current", "home")
                if key in FIELDS:
                    if key == "observer" and location(self.state[key]) != location(event["to"]):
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
                with desktop([APP, 'attach', control, '--tell'], folder / 'panes.jsonl') as ui:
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


def exercise(route, ui, feed, frame, checks):
    initial = feed.read()['observer']
    revision = feed.pose_changes
    if not initial or initial.get('heightM', 0) < 4_000_000:
        raise ValueError("Lost orbital camera before the first action")

    def check(name, action, expectation, matches, commit=None):
        before = feed.read()
        start = time.monotonic()
        if commit and (before["spot"] != commit or before["selection"] != "p12"
                         or feed.pose_changes != revision):
            raise ValueError("The observer or selected destination changed before Jump here")
        if action:
            getattr(ui, action[0])(*action[1:])
        problem = None
        stable = None
        while True:
            ui.refresh()
            after = feed.read()
            row = frame(after, name, expectation, initial)
            now = time.monotonic()
            if not commit and (feed.pose_changes != revision or after['loading'] or not after['running']):
                problem = 'Browsing moved or lost the observer'
                break
            if matches(after):
                if stable is None:
                    stable = now
                elif now - stable >= 1:
                    break
            else:
                stable = None
            if now - start > (45 if commit else 6):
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
    if route == "contexts":
        # Compare two planets while holding orbit. The observer invariant
        # in check() applies to every step, including Up and Back.
        check("Choose a point", ("click", 585, 310), "Select a site on p12",
              lambda s: s["selection"] == "p12" and s["spot"] and "Spatial view" in ui.ways)
        check("Spatial view", ("click", *ui.aim("Spatial view")), "Frame p12 in Spatial",
              lambda s: ui.pane == "Orbits" and s["at"] == ui.focus == "p12")
        check("Up to system", ("click", 178, 52), "Expose p4 in the containing system",
              lambda s: s["at"] == ui.focus == "star" and "p4" in ui.spatial)
        check("Select p4", ("click", *ui.aim("p4")), "Keep the system open and offer p4 actions",
              lambda s: s["at"] == "star" and s["selection"] == "p4" and "System view" in ui.spatial)
        check("System view", ("click", *ui.aim("System view")), "Show the diagram of p4",
              lambda s: ui.pane == "Figure" and s["at"] == ui.diagram == "p4")
        check("Up from p4", ("click", 178, 52), "Show the parent diagram",
              lambda s: s["at"] == ui.diagram == "star")
        check("Back to p4", ("click", 40, 52), "Return to p4 with Ray still at p12",
              lambda s: s["at"] == ui.diagram == "p4" and s["shown"] == "p12")
        check("Locate Ray", ("click", *ui.aim("Ray at p12")), "Return Navigator to the observer's body",
              lambda s: s["at"] == ui.diagram == s["shown"] == "p12")
        check("Recover p4", ("click", 40, 52), "Restore the diagram left by Locate Ray",
              lambda s: s["at"] == ui.diagram == "p4" and s["shown"] == "p12")
        return None
    if route == "signposts":
        check("Spatial", ("click", 100, 16), "Keep the current body", lambda s: s['at'] == 'p12')
        check("Up", ("click", 178, 52), "Open the star", lambda s: s['at'] == 'star' and "s16-1" in ui.signs)
        check("Inspect sign", ("click", *ui.aim("s16-1")), "Stay in the original system",
              lambda s: (s['host'] == "home" and s['shown'] == "p12"
                         and ui.signs.get("s16-1", {}).get("selected")))
        check("Open peer", ("double_click", *ui.aim("s16-1")), "Browse s16-1 and hold the original orbit",
              lambda s: s['host'] == "s16-1" and s['observer'].get('outsideScope') and not s['shown'])
        check("Back", ("click", 40, 54), "Restore the departure system and observer link",
              lambda s: (s['host'] == "home" and s['at'] == "star" and s['shown'] == "p12"
                         and s['observer'] == initial and ui.signs.get("s16-1", {}).get("selected")))
        return None
    first = check("Inspect a point", ("click", 585, 310), "Pick a point and hold orbit",
                  lambda s: s['selection'] == 'p12' and s['spot'])
    check("Dismiss the card", ("key", "Escape"), "Clear the candidate and hold orbit",
          lambda s: s['at'] == 'p12' and not s['spot'])
    chosen = check("Choose another point", ("click", 665, 320), "Change the candidate and hold orbit",
                   lambda s: s['selection'] == 'p12' and s['spot'] and s['spot'] != first['spot'])
    point = target(chosen['spot'])
    check("Jump here", ("click", *ui.aim("Jump here")), f"Reach p12 at {chosen['spot']} near the surface",
          lambda s: (not s['loading'] and s['observer'].get('body') == 'p12'
                     and arrived(s['observer'], point)), commit=chosen["spot"])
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
            if point is None and last['address'] != first['address']:
                raise ValueError("Browsing changed Ray's address")
    if point is None:
        if first.get("heightM", 0) < 4_000_000 or last["timeMs"] < 4000:
            raise ValueError("Ray's recording did not cover the orbital visit")
        print(f"Ray held {first['address']} throughout the recording")
        return
    if (first.get('heightM', 0) < 4_000_000 or last.get("navigation") != "walk"
            or not last.get("scene", "").endswith("/p12.scene") or not arrived(last, point)):
        raise ValueError("Ray's own camera log does not confirm the journey")
    print(f"Ray confirmed landing at {last['address']}")


# This table is the allowlist for diagnostic routes that search systems.
# Resolve lazily so other routes work without the optional image libraries.
SEARCH_ROUTES = {
    'attachment': ('attachment', [334, 406]),
    'atmosphere': ('atmosphere', [16, 5]),
    'binary': ('binary', [406, 16]),
    'debris': ('debris', [3, 7]),
    'discovery': ('discover', [847291, 685713]),
    'envelope': ('envelope', [334, 406]),
    'flotation': ('flotation', [66, 10]),
    'shoreline': ('shoreline', [10, 707]),
    'thermal': ('thermal', [109, 23]),
}


# A coast activity receives an already surveyed landing. The common
# journey owns the search, pin, restart and independent contact checks.
HOME_ROUTES = {
    'home': None,
    'coast': ('coast_walk', 'walk'),
    'coast-cycle': ('coast_clock', 'cycle'),
    'regions': ('surface_regions', 'regions'),
    'revisit': ('surface_regions', 'revisit'),
    'coast-grass': ('coast_grass', 'grass'),
    'coast-clock': ('coast_clock', 'clock'),
    'coast-input': ('coast_input', 'input_replay'),
    'coast-orbit': ('coast_orbit', 'excursion'),
}
PRIVATE_ROUTES = ('carrier', 'deck', 'flight-input', 'flow', 'frame-step', 'fragments', 'haze', 'layers', 'particles', 'shear', 'slip', 'sterile', 'woodland', 'recovery')


def journey(args):
    parser = argparse.ArgumentParser(prog='splat journey', description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('route', nargs='?', choices=[*SEARCH_ROUTES, 'atlas', 'epoch', 'reference', 'standpoint', 'signposts', 'contexts', 'controls', 'expedition', 'exploration', *HOME_ROUTES, *PRIVATE_ROUTES, 'startup', 'prompt'])
    source.add_argument('--program', metavar='NAME', help='Record an installed program on a private virtual display')
    parser.add_argument('--cold', action='store_true', help='Use fresh cache directories for --program or startup')
    parser.add_argument('--taper', type=float, metavar='FRACTION',
                        help='deck only, contract thin columns by up to this fraction (0 to 0.75)')
    parser.add_argument('--wind-source', choices=('ascent',),
                        help='deck only, estimate drift from ascent instead of prescribing 150 m/s')
    parser.add_argument('--generation-delay', type=int, choices=range(1, 11), metavar='SECONDS',
                        help='Hold the first generator call for 1 to 10 seconds in the startup journey')
    parser.add_argument('--seed', type=int, metavar='SEED', help='Generated system for expedition or a search match for home, regions or revisit')
    visit = parser.add_mutually_exclusive_group()
    visit.add_argument('--walk-regions', action='store_true',
                        help='Walk across two boundaries in regions or inspect both sides of a western boundary in revisit')
    parser.add_argument('--landing', type=float, nargs=2, metavar=('LAT', 'LON'),
                        help='Extra stop for regions or the occupied contact for revisit')
    visit.add_argument('--gap', type=float, nargs=3, metavar=('LAT', 'LON', 'RADIUS'),
                        help='Revisit a nearby gap before and after orbit, radius in nominal metres (up to 16)')
    parser.add_argument('--epoch', type=float, metavar='SECONDS',
                        help='Hold expedition at a physical epoch across both restarts')
    parser.add_argument('--seeds', nargs='+', type=int, metavar='SEED',
                        help='Search 2 to 12 systems. Available for ' + ', '.join(SEARCH_ROUTES))
    parser.add_argument('--output', type=Path, help='create a new directory for this run')
    opt = parser.parse_args(args)
    if opt.walk_regions and opt.route not in ("regions", "revisit"):
        parser.error("--walk-regions requires regions or revisit")
    if opt.route == 'revisit' and not (opt.landing and opt.seed):
        parser.error("revisit requires --seed and --landing LAT LON")
    if opt.landing and (opt.route not in ('regions', 'revisit') or not -90 <= opt.landing[0] <= 90 or not -180 <= opt.landing[1] <= 180):
        parser.error("--landing requires regions or revisit and valid latitude and longitude in degrees")
    if opt.gap and (opt.route != 'revisit' or not -90 <= opt.gap[0] <= 90
                    or not -180 <= opt.gap[1] <= 180 or not 0 < opt.gap[2] <= 16):
        parser.error("--gap requires revisit, valid latitude and longitude and a radius above 0 through 16")
    if opt.epoch is not None and (opt.route != 'expedition' or not abs(opt.epoch) <= 1e12):
        parser.error("--epoch requires expedition and finite seconds within ±10^12")
    if opt.seed is not None and ((opt.route not in ('expedition', 'regions', 'revisit', 'home')) or not 0 < opt.seed < 2**53
                                 or opt.seed in (190, 278, 1797)):
        parser.error("--seed requires expedition, regions, revisit or home and a generated positive seed below 2^53")
    if opt.seeds is not None:
        if opt.route not in SEARCH_ROUTES:
            parser.error("--seeds requires one of " + ", ".join(SEARCH_ROUTES))
        if (not 2 <= len(set(opt.seeds)) == len(opt.seeds) <= 12 or
                any(s <= 0 or s >= 2**53 or s in (190, 278, 1797) for s in opt.seeds)):
            parser.error("Choose 2 to 12 distinct positive seeds below 2^53, excluding the saved systems 190, 278 and 1797")
    if opt.taper is not None and (opt.route != 'deck' or not 0 <= opt.taper <= .75):
        parser.error("--taper requires deck and a fraction from 0 to 0.75")
    if opt.wind_source and opt.route != 'deck':
        parser.error("--wind-source requires deck")
    if opt.generation_delay and opt.route != 'startup':
        parser.error("--generation-delay requires startup")
    if opt.cold and not opt.program and opt.route != 'startup':
        parser.error("--cold requires --program or startup")
    private = opt.program or opt.route in (*SEARCH_ROUTES, "atlas", "epoch", "reference", "controls", "expedition", "exploration", *HOME_ROUTES, *PRIVATE_ROUTES, "startup")
    tools = ("kwin_wayland", "dbus-run-session", "Xwayland") if private else ("xvfb-run",)
    if opt.route in ("atlas", "controls", "expedition", "exploration"):
        tools += ("xvfb-run",)
    for command in (*tools, "xauth", "ffmpeg"):
        if not shutil.which(command):
            parser.error(f"install {command} to run this journey")
    root = Path(os.environ.get('SPLATIVERSE_OUTPUT', APP.parent / 'output'))
    folder = (opt.output or root / time.strftime((opt.route or 'program') + '-%Y%m%d-%H%M%S')).resolve()
    if opt.program:
        from .program_capture import capture
        folder.mkdir(mode=0o700, parents=True)
        print(f"Journey evidence in {folder}", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            return capture(APP, folder, tmp, opt.program, opt.cold)
    try:
        import Xlib.ext.xtest
        import PIL.Image
    except ImportError:
        parser.error("install Python Xlib and Pillow to run this journey")
    folder.mkdir(mode=0o700, parents=True)
    print(f"Journey evidence in {folder}", flush=True)
    if opt.route in SEARCH_ROUTES:
        from importlib import import_module
        function, seeds = SEARCH_ROUTES[opt.route]
        run = getattr(import_module('.' + opt.route, __package__), function)
        with tempfile.TemporaryDirectory() as tmp:
            return run(APP, folder, tmp, opt.seeds or seeds)
    if opt.route == "atlas":
        from .atlas import atlas
        with tempfile.TemporaryDirectory() as tmp:
            return atlas(APP, folder, tmp)
    if opt.route == "epoch":
        from .epoch import epoch
        with tempfile.TemporaryDirectory() as tmp:
            return epoch(APP, folder, tmp)
    if opt.route == "reference":
        from .reference_views import reference_views
        with tempfile.TemporaryDirectory() as tmp:
            return reference_views(APP, folder, tmp)
    if opt.route == "prompt":
        from .navigator_prompt import prompt
        with tempfile.TemporaryDirectory() as tmp:
            return prompt(APP, folder, tmp)
    if opt.route == "expedition":
        from .expedition import expedition
        with tempfile.TemporaryDirectory() as tmp:
            return expedition(APP, folder, tmp, opt.seed or 2612097, opt.epoch)
    if opt.route in PRIVATE_ROUTES:
        from importlib import import_module
        name = opt.route.replace('-', '_')
        run = getattr(import_module('.' + name, __package__), name)
        with tempfile.TemporaryDirectory() as tmp:
            if opt.route == 'deck':
                return run(APP, folder, tmp, taper=opt.taper, wind_source=opt.wind_source)
            return run(APP, folder, tmp)
    if opt.route in HOME_ROUTES:
        from importlib import import_module
        from .home import home
        activity = None
        if spec := HOME_ROUTES[opt.route]:
            module, function = spec
            activity = getattr(import_module('.' + module, __package__), function)
            if opt.route in ("regions", "revisit"):
                from functools import partial
                activity = partial(activity, landing=opt.landing, walk_regions=opt.walk_regions)
                if opt.gap:
                    activity = partial(activity, gap=opt.gap)
        with tempfile.TemporaryDirectory() as tmp:
            return home(APP, folder, tmp, activity, selected_seed=opt.seed,
                        log_selection=bool(opt.gap),
                        check_nearby=opt.route == "revisit" and opt.walk_regions,
                        log_frames=opt.route in ("coast-input", "coast-grass", "regions", "revisit", "coast-cycle"))
    if opt.route == "startup":
        from .startup import startup
        with tempfile.TemporaryDirectory() as tmp:
            return startup(APP, folder, tmp, opt.generation_delay, opt.cold)
    if opt.route == "exploration":
        from .exploration import exploration
        with tempfile.TemporaryDirectory() as tmp:
            return exploration(APP, folder, tmp)
    if opt.route == "controls":
        from .ray_controls import controls
        with tempfile.TemporaryDirectory() as tmp:
            return controls(APP, folder, tmp)
    with tempfile.TemporaryDirectory() as tmp, session(folder, tmp) as (ui, feed):
        with recording(ui, folder) as frame, (folder / 'checks.jsonl').open('x') as checks:
            point = exercise(opt.route, ui, feed, frame, checks)
    verify_viewpoint(folder, point)
