"""Compare real right drags and free flight on a private, recorded display.

Pointer easing is optional. Keyboard flight always has its own acceleration
and braking. Use the confirmed rotating basis for each sample so movement of
the focus itself cannot masquerade as input.
"""
from contextlib import closing
import json
import math
import os
from pathlib import Path
import time

from .attachment import center_brightness, read_frame, reference, relative
from .coast_input import _timing
from .discovery import provider
from .exploration import Trip
from .frame_step import switch
from .program_capture import recording_display
from .recovery import rendered
from .virtual_ui import private_display, viewer_windows


def _angle(a, b):
    """Degrees between two vectors, including near coincident directions."""
    na, nb = math.hypot(*a), math.hypot(*b)
    chord = math.dist([x / na for x in a], [x / nb for x in b])
    return math.degrees(2 * math.asin(min(1, chord / 2)))


def _tails(path, offset, begin, end):
    """Count frames with a pending rotation but no new input."""
    with path.open('rb') as stream:
        stream.seek(offset)
        total = 0
        for raw in stream:
            if not raw.endswith(b'\n'):
                break
            line = json.loads(raw).get('ray', '')
            if isinstance(line, str) and line.startswith('pointer frame ') and ' events 0 turns 1 ' in line:
                total += begin['lastRecordedFrame'] < int(line.split()[2]) <= end['lastRecordedFrame']
        return total


def _exercise(trip, server, ref, initial, ease, speed):
    from Xlib import X, XK
    from Xlib.ext import xtest

    log = Path(trip.events.name)
    if speed:
        trip.send(f'clock speed {speed}\nclock play')

    def sample():
        if speed:
            boundary = log.stat().st_size
            motion = trip.wait(lambda e: trip.events.tell() > boundary and e.get('changed') == 'motion'
                               and 'applied' in e['to'] and e['to']['clock'].get('speed') == speed)['to']
            view, basis = motion['applied'], motion['focusFrame']
            if motion['clock']['seconds'] != basis['epochSeconds'] or motion['clock']['frame'] != 'focus':
                raise ValueError('Expected a confirmed focus preview')
        else:
            view, basis = rendered(trip), ref
        if not (view['sceneSerial'] == initial['sceneSerial'] and view['epochSeconds'] == basis['epochSeconds']
                and view['navigation'] == 'flight' and view['pointer'] == 'look'
                and view['distant']['focusId'] == basis['id'] == ref['id']):
            raise ValueError('Lost the target, clock, scene or input mode during flight')
        return dict(sceneSerial=view['sceneSerial'], lastRecordedFrame=view['lastRecordedFrame'],
                    epochSeconds=view['epochSeconds'], **relative(view, basis))

    def drag(rate, direction):
        pointer = server.screen().root.query_pointer()
        stamps = []
        try:
            xtest.fake_input(server, X.ButtonPress, 3)
            server.sync()
            start = time.monotonic()
            # 96 pixels in .4 s. Stay inside the pointer recenter threshold.
            for i in range(1, int(.4*rate) + 1):
                time.sleep(max(0, start+i/rate-time.monotonic()))
                x = pointer.root_x + direction*round(240*i/rate)
                xtest.fake_input(server, X.MotionNotify, x=x, y=pointer.root_y)
                server.flush()
                stamps.append(time.monotonic()-start)
            time.sleep(.12)  # allow one deferred turn before button release
        finally:
            xtest.fake_input(server, X.ButtonRelease, 3)
            server.sync()
        return stamps

    def fly(key):
        code = server.keysym_to_keycode(XK.string_to_keysym(key))
        start = time.monotonic()
        try:
            xtest.fake_input(server, X.KeyPress, code)
            server.flush()
            time.sleep(.4)
        finally:
            xtest.fake_input(server, X.KeyRelease, code)
            server.sync()
        return time.monotonic()-start

    label = f'{speed}x, {ease} ms pointer easing'
    tails = 0
    for rate in (40, 240):
        offset = trip.events.tell()
        begin = sample()
        outward = drag(rate, 1)
        peak = sample()
        inward = drag(rate, -1)
        end = sample()
        poses = (begin, peak, end)
        angle = _angle(begin['position'], peak['position'])
        x, y, z = begin['forward']
        u, v, w = begin['up']
        right = (y*w-z*v, z*u-x*w, x*v-y*u)
        heading = math.copysign(_angle(begin['forward'], peak['forward']),
                                sum(r*f for r, f in zip(right, peak['forward'])))
        back = _angle(begin['position'], end['position'])
        radii = [math.hypot(*v['position']) for v in poses]
        aim = max(_angle(v['forward'], [-x for x in v['position']]) for v in poses)
        timing = _timing(log, offset, begin, end)
        tail = _tails(log, offset, begin, end)
        tails += tail
        trip.check(f'Orbit and reverse at {rate} Hz, ' + label,
                   abs(angle - math.degrees(.24)) < .35 and abs(heading - angle) < .05
                   and back < .35 and aim < .05 and max(radii) / min(radii) < 1.00002
                   and timing['batches'] > 0 and (not speed or end['epochSeconds'] < begin['epochSeconds']),
                   speed=speed, rateHz=rate, easeMs=ease, outwardS=outward, inwardS=inward,
                   orbitDeg=angle, headingDeg=heading, aimErrorDeg=aim, returnErrorDeg=back,
                   radiiM=radii, poses=poses, timing=timing, deferredFrames=tail)
    trip.check('Confirm pointer easing mode at ' + label, bool(tails) == bool(ease), deferredFrames=tails)

    begin = sample()
    forward = fly('Up')
    # Seven time constants of the flight controller, independently of the
    # simulation speed. Measure drift after braking rather than during it.
    time.sleep(2.5)
    peak = sample()
    backward = fly('Down')
    time.sleep(2.5)
    stop = sample()
    time.sleep(.35)
    held = sample()
    poses = (begin, peak, stop, held)
    radii = [math.hypot(*v['position']) for v in poses]
    distance = math.dist(begin['position'], peak['position'])
    back = math.dist(begin['position'], held['position'])
    drift = math.dist(stop['position'], held['position'])
    trip.check('Approach, reverse and brake at ' + label,
               distance > .01*radii[0] and radii[0] - radii[1] > .99*distance and back < .05*distance
               and drift < .001*distance and (not speed or held['epochSeconds'] < begin['epochSeconds']),
               speed=speed, easeMs=ease, forwardS=forward, backwardS=backward, poses=poses,
               radiiM=radii, distanceM=distance, returnErrorM=back, driftM=drift)
    if speed:
        trip.send('clock pause')
        trip.ready()
        paused = rendered(trip)
        trip.check('Settle the reverse clock at ' + label,
                   paused['epochSeconds'] <= held['epochSeconds'] and paused['navigation'] == 'flight'
                   and paused['distant']['focusId'] == ref['id'], camera=paused)
    return distance / forward


def flight_input(app, folder, tmp):
    from Xlib import X

    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, name = 334, 'p3'
    provider(parts, folder, [seed])
    ref = reference(parts, folder, seed, name, 0, 'orbit')
    results = []
    with (recording_display(folder, tmp, pointer=True) as (env, log, recorder),
          (folder / 'checks.jsonl').open('x') as checks):
        if env.get('XAUTHORITY') != str(Path(tmp) / 'auth') or env.get('QT_QPA_PLATFORM') != 'xcb':
            raise ValueError('Synthetic input requires the private journey display')
        env.update(RAY_LOG_FRAMES='1', QT_SCALE_FACTOR='1')
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        trip = Trip(app, folder, tmp, checks)
        for ease in (0, 12):
            leg = f'ease-{ease}'
            profile = folder / leg
            profile.mkdir()
            (profile / 'config.json').write_text(json.dumps({'ray': {'pointer': {'start': 'look', 'easeMs': ease}}}))
            env.update(SPLATIVERSE_SETTINGS=str(profile))
            with trip.session(env, log, leg, '--browse', gui=True, seed=seed):
                trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
                trip.send(f'set exposure eye 0\nclock set 0\nat {name}\ngo {name} orbit')
                trip.ready()
                trip.send('ray lens 24 25 0')
                camera = read_frame(trip, ref, leg + '-start')
                switch(trip, name, 'focus', camera)
                with closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server:
                    if not server.has_extension('XTEST'):
                        raise ValueError('The private display requires XTEST')
                    window, = [w for title, w in viewer_windows(server) if title == 'Ray']
                    window.configure(stack_mode=X.Above)
                    window.set_input_focus(X.RevertToParent, X.CurrentTime)
                    server.sync()
                    for speed in (0, -120):
                        results.append(_exercise(trip, server, ref, camera, ease, speed))
                trip.capture(leg + '-stop')
                trip.check('Visible focus at start and stop for ' + leg,
                           all(center_brightness(folder, leg + suffix) > 8 for suffix in ('-start', '-stop')))
        trip.check('Compare flight distances per second of key input', max(results) < 1.10 * min(results),
                   metresPerKeySecond=results)
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')
