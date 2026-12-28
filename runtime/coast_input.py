"""Replay a measured mouse sweep and walk on home's private display.

Set RAY_LOG_FRAMES=1 before starting the session for pointer and GPU timings.
Qt may coalesce X events. Compare the final displacement separately from the
number of pointer deltas Ray accepted. Neither timestamp measures scanout.
"""
from contextlib import closing
import json
import math
from pathlib import Path
from statistics import median
import time

from .exploration import standing
from .recovery import rendered
from .virtual_ui import private_display, viewer_windows


def _stats(values):
    if values:
        return dict(n=len(values), median=median(values), p95=sorted(values)[math.ceil(.95*len(values))-1])


def _timing(path, offset, begin, end):
    """Pair accepted batches to delayed GPU results by scene incarnation and frame."""
    frames, gpu, swap = {}, {}, {}
    with path.open('rb') as stream:
        stream.seek(offset)
        for raw in stream:
            if not raw.endswith(b'\n'):
                break  # the session is still writing
            line = json.loads(raw).get('ray', '')
            if not isinstance(line, str) or not line.startswith('frame '):
                continue
            words = line.rsplit('|', 1)[-1].split()
            row = dict(zip(words[::2], words[1::2]))
            if row.get('scene-serial') != str(begin['sceneSerial']) or 'recorded-frame' not in row:
                continue
            if 'gpu-frame' in row and 'gpu-us' in row:
                gpu[int(row['gpu-frame'])] = float(row['gpu-us']) / 1000
            if 'gpu-mark-frame' in row and ' gpu-present ' in line:
                swap[int(row['gpu-mark-frame'])] = float(line.split(' gpu-present ')[1].split()[0])
            n = int(row['recorded-frame'])
            if begin['lastRecordedFrame'] < n <= end['lastRecordedFrame']:
                frames[n] = row
    batches = {n: r for n, r in frames.items() if 'pointer-events' in r}

    def delay(a, b):
        return _stats([(int(r[b+'-ns'])-int(r[a+'-ns']))/1e6 for r in batches.values()])

    return dict(frames=len(frames), batches=len(batches), presentation='unavailable on private X11',
                pointerEvents=sum(int(r['pointer-events']) for r in batches.values()),
                firstToSampleMs=delay('pointer-first', 'pointer-sample'),
                lastToSampleMs=delay('pointer-last', 'pointer-sample'),
                sampleToHandoffMs=delay('pointer-sample', 'handoff'),
                gpuSwapchainPassMs=_stats([swap[n] for n in batches if n in swap]),
                gpuRenderMs=_stats([gpu[n] for n in batches if n in gpu]))


def input_replay(trip, env, report):
    """Return a settled, paused survey for the normal home restart checks."""
    from Xlib import X, XK
    from Xlib.ext import xtest

    if env.get('XAUTHORITY') != str(Path(trip.tmp) / 'auth') or env.get('QT_QPA_PLATFORM') != 'xcb':
        raise ValueError('Synthetic input requires the private journey display')
    original = report['clock']
    patch = report['terrain']['scatter']['id']
    log = Path(trip.events.name)
    trip.send('clock set 0')
    trip.ready()
    trip.settle()

    def sample(speed):
        if not speed:
            return rendered(trip)
        # During preview the session blocks Ray commands. Read a new,
        # confirmed endpoint, never a queued receipt from before the input.
        boundary = log.stat().st_size
        motion = trip.wait(lambda e: trip.events.tell() > boundary and e.get('changed') == 'motion'
                           and 'applied' in e['to'] and e['to']['clock'].get('speed') == speed)['to']
        view = motion['applied']
        if view['epochSeconds'] != motion['clock']['seconds']:
            raise ValueError('Clock receipt and rendered epoch differ')
        return view

    with closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server:
        if not server.has_extension('XTEST'):
            raise ValueError('The private display requires XTEST')
        window, = [w for name, w in viewer_windows(server) if name == 'Ray']
        window.configure(stack_mode=X.Above)
        window.set_input_focus(X.RevertToParent, X.CurrentTime)
        server.sync()

        def turn(rate, direction):
            # Stay inside Ray's recenter threshold. Target absolute positions
            # so coalescing the X events still preserves the entire sweep.
            pointer = server.screen().root.query_pointer()
            start = time.monotonic()
            stamps = []
            for i in range(1, int(.4*rate)+1):
                time.sleep(max(0, start+i/rate-time.monotonic()))
                x = pointer.root_x + direction*round(240*i/rate)
                xtest.fake_input(server, X.MotionNotify, x=x, y=pointer.root_y)
                server.flush()
                stamps.append(time.monotonic()-start)
            server.sync()
            return stamps

        def walk(key):
            code = server.keysym_to_keycode(XK.string_to_keysym(key))
            window.set_input_focus(X.RevertToParent, X.CurrentTime)
            server.sync()
            start = time.monotonic()
            try:
                xtest.fake_input(server, X.KeyPress, code)
                server.flush()
                time.sleep(.4)
            finally:
                xtest.fake_input(server, X.KeyRelease, code)
                server.sync()
            return time.monotonic()-start

        for speed in (0, 60, 600, 3600, -3600):
            if speed:
                trip.send(f'clock speed {speed}' + ('\nclock play' if speed == 60 else ''))
            for rate in (40, 240):
                offset = trip.events.tell()
                begin = sample(speed)
                outward = turn(rate, 1)
                forward = walk('Up')
                time.sleep(.45)
                peak = sample(speed)
                backward = walk('Down')
                inward = turn(rate, -1)
                time.sleep(.75)
                stop = sample(speed)
                time.sleep(.3)
                held = sample(speed)
                angle = math.remainder(peak['headingDeg'] - begin['headingDeg'], 360)
                error = math.remainder(held['headingDeg'] - begin['headingDeg'], 360)
                distance = math.dist(begin['position'], peak['position'])
                back = math.dist(begin['position'], held['position'])
                drift = math.dist(stop['position'], held['position'])
                timing = _timing(log, offset, begin, held)
                views = (begin, peak, stop, held)
                trip.check(f'Walk, reverse and stop at {speed}x with {rate} Hz input',
                           all(v['sceneSerial'] == begin['sceneSerial'] and v['terrain']['scatter']['id'] == patch
                               and v['navigation'] == 'walk' and v['pointer'] == 'look'
                               for v in views)
                           and abs(angle-math.degrees(.24)) < .35 and abs(error) < .35
                           and .25 < distance < 1.8 and back < .20 and drift < .01
                           and (not speed or (held['epochSeconds']-begin['epochSeconds'])*speed > 0),
                           speed=speed, rateHz=rate, forwardS=forward, backwardS=backward,
                           outwardS=outward, inwardS=inward, headingDeg=angle, headingErrorDeg=error,
                           distanceM=distance, returnErrorM=back, driftM=drift, timing=timing,
                           frames=[v['lastRecordedFrame'] for v in views],
                           sceneSerial=begin['sceneSerial'])

    trip.send('clock pause')
    trip.ready()
    trip.settle()
    trip.send('clock speed 1')
    trip.send(f"clock set {original['seconds']}" if original.get('explicit') else 'clock reset')
    trip.ready()
    trip.settle()
    trip.send('survey')
    final = trip.wait(lambda e: 'survey' in e, 60)['survey']
    trip.check('Restore the paused planted coast after replay',
               final['clock'] == original and standing(final) and final['terrain']['scatter']['id'] == patch
               and trip.capture('coast-stopped') > 8, survey=final)
    return final
