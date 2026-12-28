"""Verify that the saved observer follows direct Ray input, independent of selection."""
from contextlib import closing
import json
import math
import socket
import time

from .exploration import Trip, same_view
from .program_capture import recording_display
from .virtual_ui import private_display


def steer(server):
    from Xlib import X, XK
    from Xlib.ext import xtest
    window, = [w for w in server.screen().root.query_tree().children
               if w.get_attributes().map_state == X.IsViewable
               and (w.get_wm_name() or '').startswith('Ray')]
    window.set_input_focus(X.RevertToParent, X.CurrentTime)
    keys = [server.keysym_to_keycode(XK.string_to_keysym(key)) for key in ('w', 'q')]
    try:
        for code in keys:
            xtest.fake_input(server, X.KeyPress, code)
        server.sync()
        time.sleep(.42)
    finally:
        for code in keys:
            xtest.fake_input(server, X.KeyRelease, code)
        server.sync()
    time.sleep(1.1)


def rendered(trip):
    trip.send('ray view-sample')
    return json.loads(trip.wait(lambda e: e.get('from') == 'ray'
                                and e.get('said', '').startswith('{'))['said'])


def recovery(app, folder, tmp):
    profile = folder / 'profile'
    with (recording_display(folder, tmp) as (env, log, recorder),
          closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server,
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(SPLATIVERSE_SETTINGS=str(profile), QT_SCALE_FACTOR='1')
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'pilot', gui=True):
            trip.ready()
            time.sleep(.65)
            before = rendered(trip)
            steer(server)
            moved = rendered(trip)
            trip.check('Fly and roll with Ray keys', moved['sample'] == 'rendered'
                       and moved['lastRecordedFrame'] > before['lastRecordedFrame']
                       and math.dist(moved['position'], before['position']) > .01
                       and abs(moved['rollDeg'] - before['rollDeg']) > 1, start=before, camera=moved)
            with socket.socket(socket.AF_UNIX) as control:
                control.connect(trip.control)
                control.sendall(b'hello inspector\n@selection p4\n')
                trip.wait(lambda e: e.get('changed') == 'selection' and e['to'] == 'p4')
            trip.send('at p8')
            trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == 'p8')
            trip.check('Inspect another body without steering', trip.capture('before') > 8)
        file, = profile.glob('sessions/*/session.json')
        original = file.read_bytes()
        saved = json.loads(original)
        view = saved['camera']
        trip.check('Checkpoint the completed p12 view', saved['anchor']['body'] == 'p12'
                   and 'scene' not in view and view['sample'] == 'rendered'
                   and view['lastRecordedFrame'] >= moved['lastRecordedFrame']
                   and saved['clock']['seconds'] == view['timeSeconds']
                   and saved['clock']['paused'] == view['paused']
                   and bool(saved['revision'] and saved['reality'])
                   and file.stat().st_mode & 0o077 == 0, checkpoint=saved)
        with trip.session(env, log, 'restart', gui=True):
            trip.wait(lambda e: e.get('changed') == 'checkpoint' and e['to']['status'] == 'restored', 240)
            after = rendered(trip)
            trip.check('Restore position, lens and roll in a new renderer',
                       after['scene'] != moved['scene'] and same_view(view, after)
                       and after['navigation'] == view['navigation']
                       and after['paused'] == view['paused'] and after['timeSeconds'] == view['timeSeconds']
                       and abs(after['rollDeg']-view['rollDeg']) < .001, camera=after)
            trip.check('Read back the restored picture', trip.capture('after') > 8)
            # Quit during a replacement load. An unfinished view must
            # leave the acknowledged checkpoint untouched.
            trip.send('go p4 orbit')
            trip.wait(lambda e: e.get('changed') == 'loading' and e['to'].get('of') == 'p4'
                      and not e['to'].get('done'))
            trip.check('Interrupt a load', trip.proc.poll() is None)
        trip.check('Retain the last good file', file.read_bytes() == original)
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')
