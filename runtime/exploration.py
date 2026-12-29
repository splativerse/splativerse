"""A recorded trip across two real sessions, with one private observer profile."""
from contextlib import contextmanager
from collections import defaultdict, deque
import json
import math
import shutil
from pathlib import Path
import subprocess as sp
import time

from .program_capture import child, recording_display
from .clock_metrics import _frame
from .virtual_ui import desktop, recording
from .region_metrics import measure_session


class Trip:
    def __init__(self, app, folder, tmp, checks):
        self.app, self.folder, self.tmp, self.checks = app, folder, tmp, checks
        self.start = time.monotonic()

    def check(self, step, passed, **sample):
        elapsed = round(time.monotonic() - self.start, 2)
        print(json.dumps(dict(step=step, seconds=elapsed, passed=passed, **sample)),
              file=self.checks, flush=True)
        if not passed:
            raise ValueError(f'{step} failed. See checks.jsonl')
        print(f'{elapsed:6.2f}s  {step}', flush=True)

    @contextmanager
    def session(self, env, log, leg, *args, gui=False, seed='190', expected_refusal=None):
        events = self.folder / (leg + '.jsonl')
        self.log_frames = bool(env.get('RAY_LOG_FRAMES'))
        self.control = self.tmp + '/control-' + leg
        self.watch = self.tmp + '/watch-' + leg
        windows = [] if gui else ['--terminal']
        source = [] if seed is None else [str(seed)]
        cmd = [self.app, *source, *windows, '--log', events, '--socket', self.control,
               '--watch-socket', self.watch, *args]
        with (self.folder / (leg + '.log')).open('x') as stdout, child(
                cmd, log, env, stdin=sp.PIPE, stdout=stdout) as self.proc, measure_session(
                self.proc.pid, events, enabled=bool(env.get('RAY_LOG_FRAMES'))):
            deadline = time.monotonic() + 18
            while not events.exists() and self.proc.poll() is None and time.monotonic() < deadline:
                time.sleep(.05)
            with events.open('rb') as self.events:
                yield
                self.send('quit yes')
                status = self.proc.wait(timeout=20)
                if expected_refusal:
                    # A piped command refusal is sticky even after a normal quit.
                    failures = [e['refused'] for e in map(json.loads, events.read_bytes().splitlines())
                                if e.get('refused')]
                    if status != 1 or len(failures) != 1 or expected_refusal not in failures[0]:
                        raise OSError(f'Unexpected refusal or exit status {status}. See {leg}.log')
                elif status:
                    raise OSError(f'Session failed. See {leg}.log')

    def send(self, command):
        self.proc.stdin.write((command + '\n').encode())
        self.proc.stdin.flush()

    def wait(self, matches, seconds=15):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and self.proc.poll() is None:
            offset = self.events.tell()
            line = self.events.readline()
            if not line.endswith(b'\n'):
                self.events.seek(offset)
                time.sleep(.05)
                continue
            event = json.loads(line)
            if event.get('refused'):
                raise ValueError(event['refused'])
            if matches(event):
                return event
        raise TimeoutError(f'Missing event. See {self.events.name}')

    def ready(self):
        def showing(event):
            if event.get('from') == 'ray' and event.get('said', '').startswith(
                    ('Ray has ended with code ', 'Ray could not start:')):
                raise ValueError(event['said'])
            return event.get('changed') == 'loading' and event['to'].get('done') == 'shows'

        self.wait(showing, 300)
        self.send('ray hud minimal\nray overlay navigation on')

    def camera(self):
        self.send('whereami')
        return json.loads(self.wait(lambda e: e.get('from') == 'ray'
                                    and e.get('said', '').startswith('{'))['said'])

    def passage(self, state):
        return self.wait(lambda e: e.get('changed') == 'passage' and e['to']['state'] == state, 60)['to']

    @contextmanager
    def film(self, name):
        self.send('ray record ' + name)
        self.wait(lambda e: e.get('said', '').startswith('Recording '))
        time.sleep(.8)
        yield
        time.sleep(.8)
        start = self.events.tell()
        self.send('ray record stop')
        receipt = self.wait(lambda e: e.get('said', '').startswith('Saved '), 30)
        if self.log_frames:
            for clip in self.folder.glob(name + '-*.jsonl'):
                if receipt['said'].endswith(clip.name):
                    self.finish_timing(clip, start)
                    break

    def finish_timing(self, clip, start):
        """Let delayed GPU queries arrive before quitting or replacing the scene."""
        with clip.open() as stream:
            last = deque((row for row in stream if row.strip()), maxlen=1)
        if not last:
            return
        view = json.loads(last[0])
        scene, number = view.get('sceneSerial'), view.get('lastRecordedFrame')
        if scene is None or number is None:
            return
        frames = defaultdict(lambda: defaultdict(dict))
        # Read independently so a later command can still see its own events.
        # A missing query must still fail the journey's exact frame comparison.
        deadline = time.monotonic() + 2
        with Path(self.events.name).open('rb') as events:
            events.seek(start)
            while time.monotonic() < deadline and self.proc.poll() is None:
                pos = events.tell()
                line = events.readline()
                if not line.endswith(b'\n'):
                    events.seek(pos)
                    time.sleep(.02)
                    continue
                text = json.loads(line).get('ray')
                if isinstance(text, str) and text.startswith('frame ') and _frame(frames, text):
                    if 'gpuMs' in frames[scene][number]:
                        return

    def fly(self, command):
        self.send(command)
        deadline = time.monotonic() + 70
        moving = False
        while time.monotonic() < deadline:
            time.sleep(.8)
            pose = self.camera()
            if pose['navigation'] == 'journey':
                moving = True
            elif moving:
                return pose
        raise TimeoutError('No completed flight')

    def settle(self):
        """Changing to walk starts gravity. On a small moon contact can take seconds."""
        previous = self.camera()
        stable = 0
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            time.sleep(.4)
            current = self.camera()
            stopped = (current['navigation'] == 'walk' and same_view(current, previous)
                       and math.dist(current['position'], previous['position']) < .001)
            stable = stable + 1 if stopped else 0
            if stable >= 2:
                return
            previous = current
        raise TimeoutError('The walker did not settle after landing. Inspect the moon recording.')

    def browse(self, orbit):
        with desktop([self.app, 'attach', self.control, '--tell'], self.folder / 'panes.jsonl') as ui, \
                recording(ui, self.folder) as frame:
            def show(step, done):
                deadline = time.monotonic() + 12
                count = 0
                while count < 6:
                    ui.refresh()
                    # The departure reference is fixed. Actual camera samples
                    # are in the concurrent meadow movie, checked below.
                    frame(dict(loading={}, observer={}), step, 'Hold home orbit', orbit)
                    count = count + 1 if done() else 0
                    if time.monotonic() > deadline:
                        raise TimeoutError(f'{step} failed. See panes.jsonl')

            ui.click(100, 16)
            show('Open Spatial', lambda: ui.pane == 'Orbits' and bool(ui.scope))
            if ui.scope != 'star':
                ui.click(178, 52)
            show('Show the star', lambda: 's16-1' in ui.signs)
            ui.click(*ui.aim('s16-1'))
            show('Inspect s16-1', lambda: ui.signs.get('s16-1', {}).get('selected'))
            ui.double_click(*ui.aim('s16-1'))
            self.wait(lambda e: e.get('changed') == 'neighborhood' and e['to'].get('current') == 's16-1')
            show('Browse the new system', lambda: 'p4' in ui.spatial)
            ui.click(*ui.aim('p4'))
            show('Inspect p4', lambda: ui.held == 'p4')
            after = self.camera()
            self.check('Browse s16-1 without moving Ray', same_view(orbit, after)
                       and orbit['scene'] == after['scene'], camera=after)

    def capture(self, name):
        from PIL import Image
        # The observation socket accepts one GPU readback per second.
        # Pace short comparisons without delaying the first frame.
        remaining = getattr(self, '_next_capture', 0) - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        frame = sp.check_output([self.app, 'observe', self.watch, 'frame'], text=True, timeout=22).strip()
        self._next_capture = time.monotonic() + 1
        # Watch replies name a file owned by the temporary session.
        path = self.folder / (name + '.png')
        shutil.copyfile(frame, path)
        with Image.open(path) as image:
            w, h = image.size
            # Exclude both HUD strips. A working camera can still deliver an
            # empty sky when the reference illumination is wrong.
            middle = image.crop((0, h//4, w, 3*h//4)).convert('L')
            return sum(middle.histogram()[64:])

    def depart(self):
        self.send('set follow on\nat p12\ngo p12 meadow')
        self.ready()
        with self.film('meadow'):
            first = self.camera()
            self.check('Start on foot in the meadow box', first['navigation'] == 'walk'
                       and first['address'].startswith('1-plates-sea0.11@')
                       and abs(first['longitudeDeg'] + 21.4902182) < .000002, camera=first)
            time.sleep(1)
            self.send('ray stride 1 0 0 off')
            time.sleep(5)
            self.send('ray stride 0 0 0 off')
            time.sleep(.6)
            outside = self.camera()
            self.check('Walk out through the open side', outside['navigation'] == 'walk'
                       and outside['longitudeDeg'] > -21.49015, camera=outside)
            orbit = self.fly('ray fly-to 1-plates-sea0.11@30.4233796,-21.4900800,5000000,90,-72')
            self.check('Fly to orbit', abs(orbit['heightM'] - 5e6) < 5, camera=orbit)
            self.home_orbit = orbit
            self.browse(orbit)
        return self.cross('s16-1')

    def cross(self, host):
        self.send('cross start 18')
        self.ready()
        with self.film('depart'):
            time.sleep(4)
            moving = self.camera()
            self.send('cross stop')
            held = self.passage('held')
            camera = self.camera()
            time.sleep(.4)
            self.check('See stars away from the HUD', self.capture('held') > 8)
            self.crossing, = (self.folder / 'profile/sessions').glob('*/crossing.json')
            saved = json.loads(self.crossing.read_text())
            self.stopped = saved
            begin, end, here = held['start']['position'], held['end']['position'], camera['position']
            length = math.dist(begin, end)
            self.check('Stop in space and save the live camera',
                       held == dict(saved, state='held') and held['host'] == host
                       and moving['navigation'] == 'journey' and camera['navigation'] != 'journey'
                       and camera.get('cartesian') and same_view(saved['camera'], camera)
                       and .01 < math.dist(begin, here) / length < .95
                       and abs(math.dist(begin, here) + math.dist(here, end) - length) < 1,
                       camera=camera, fraction=math.dist(begin, here) / length)
        return camera

    def arrive(self, held, host='s16-1', moon='p4.m1'):
        self.ready()
        with self.film('resume'):
            restored = self.camera()
            self.check('Restart at the stopped pose', restored.get('cartesian')
                       and same_view(held, restored), camera=restored)
            self.check('Restore the star field', self.capture('restored') > 8)
            self.send('cross continue 9')
            end = self.passage('arrived')
            camera = self.camera()
            self.check('Complete the crossing', same_view(end['end'], camera)
                       and end['host'] == host and end['reality'] == self.stopped['reality']
                       and json.loads(self.crossing.read_text()) == dict(self.stopped, completed=True),
                       camera=camera)
        self.send(f'go {moon} orbit')
        self.ready()
        with self.film('moon'):
            orbit = self.camera()
            self.moon_orbit = orbit
            self.check('Acquire the moon', orbit['heightM'] > 4e6, camera=orbit)
            world = orbit['address'].split('@')[0]
            lat, lon = 22, -132
            if 'epochSeconds' in orbit:
                # The authored landing can be in darkness at a physical epoch.
                # Plan a day-side descent from the observed primary in body axes.
                x, y, z = orbit['terrain']['primaryTowardWorld']
                lat = .7 * math.degrees(math.atan2(y, math.hypot(x, z)))
                lon = (math.degrees(math.atan2(x, z)) - 35 + 180) % 360 - 180
            land = self.fly(f'ray fly-to {world}@{lat:.7f},{lon:.7f},0,100,-10 surface')
            if land['navigation'] == 'flight':
                self.send('ray fly')
            self.settle()
            self.send('survey')
            data = self.wait(lambda e: 'survey' in e)['survey']
            self.radius = data['terrain']['referenceRadiusM']
            at = data['camera']
            self.check('Land and measure the surroundings', data['host'] == host
                       and data['body'] == moon and at['navigation'] == 'walk'
                       and abs(at['latitudeDeg'] - lat) < .001 and abs(at['longitudeDeg'] - lon) < .001
                       and standing(data) and data['terrain']['radiusM'] == 100
                       and Path(data['report']).is_file(), survey=data)
            self.check('Capture the landing as a passenger', self.capture('landing') > 8
                       and same_view(at, self.camera()), frame='landing.png')

        return data

    def verify(self, held, origin='meadow'):
        def samples(name):
            movie, = self.folder.glob(name + '-*.mp4')
            if not movie.stat().st_size:
                raise ValueError(f'Empty movie {movie}')
            with movie.with_suffix('.jsonl').open() as stream:
                return [json.loads(line) for line in stream]

        home = samples(origin)
        settled = [p for p in home if p['lastRecordedFrame'] > self.home_orbit['lastRecordedFrame']]
        self.check('Hold orbit throughout the Navigator visit',
                   bool(settled) and all(same_view(self.home_orbit, p) for p in settled),
                   samples=len(settled))
        # A correct endpoint can hide seconds of empty sky in mid-descent.
        moon = samples('moon')
        descent = [p for p in moon if p['navigation'] == 'journey']
        self.check('Keep the moon under the centre of the view',
                   bool(descent) and all(p['pitchDeg'] < 0 and
                   (self.radius + p['heightM']) * math.cos(math.radians(p['pitchDeg'])) < self.radius
                   for p in descent), samples=len(descent))
        before, after = samples('depart'), samples('resume')
        self.check('Record both sides of the restart',
                   same_view(before[-1], held) and same_view(after[0], held)
                   and all(any(p['navigation'] == 'journey' for p in leg)
                           for leg in (before, after))
                   and (origin != 'meadow' or home[0]['navigation'] == 'walk')
                   and moon[-1]['navigation'] == 'walk')


def standing(report):
    """Measure the collision surface under the walker, independently of the map filter."""
    contact = report['terrain'].get('walkSupport', {})
    return (contact.get('grounded') is True and contact.get('source') in ('mesh', 'object')
            and 1 < contact.get('clearanceM', 0) < 3)


def same_view(a, b):
    return (math.dist(a['position'], b['position']) < .01
            and all(math.dist(a[k], b[k]) < 1e-6 for k in ('forward', 'up'))
            and abs(a['focalLengthMm'] - b['focalLengthMm']) < .0001)


def exploration(app, folder, tmp):
    with (recording_display(folder, tmp) as (env, log, recorder),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(SPLATIVERSE_SETTINGS=str(folder / 'profile'), QT_SCALE_FACTOR='1')
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'outbound'):
            held = trip.depart()
        with trip.session(env, log, 'inbound', '--resume'):
            trip.arrive(held)
        trip.verify(held)
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')
