"""Drive the real Ray window and compare the terminal with the recorded camera."""
from contextlib import closing, contextmanager
import json
import math
import os
from pathlib import Path
import select
import time

from .program_capture import child, recording_display
from .virtual_ui import Input, desktop, private_display, recording


@contextmanager
def terminal(command, log, env, path, *, answer_probe=False):
    """A pipe would bypass interactive safeguards including quit confirmation."""
    master, slave = os.openpty()
    try:
        with path.open('xb') as output:
            pending = b''

            def drain():
                nonlocal pending, answer_probe
                while select.select([master], [], [], 0)[0]:
                    data = os.read(master, 65536)
                    output.write(data)
                    # A PTY alone has no emulator. Answer the device query as
                    # a text terminal so startup timing excludes probe timeout.
                    if answer_probe:
                        data = pending + data
                        if b'\x1b[c' in data:
                            os.write(master, b'\x1b[?1;2c')
                            answer_probe = False
                        pending = data[-2:]
                output.flush()

            def send(text):
                os.write(master, (text + '\r').encode())

            with child(command, log, env, stdin=slave, stdout=slave) as proc:
                yield proc, send, drain
            drain()
    finally:
        os.close(slave)
        os.close(master)


def palette(ui, send, wait, checks):
    """Check the two clients against session events, including their origin."""
    from Xlib import X, XK
    from Xlib.ext import xtest

    def confirm(step, matches):
        event = wait(matches)
        print(json.dumps(dict(step=step, event=event, passed=True)), file=checks, flush=True)
        print(f'Passed {step}', flush=True)

    def type_keys(word):
        for key in word:
            ui.key(key)

    ui.key('grave')
    # The private X server has no window manager to focus the tool dialog.
    deadline = time.monotonic() + 3
    while True:
        panel = next((w for w in ui.root.query_tree().children
                      if w.get_attributes().map_state == X.IsViewable
                      and w.get_wm_transient_for()), None)
        if panel:
            panel.set_input_focus(X.RevertToParent, X.CurrentTime)
            ui.server.sync()
            break
        if time.monotonic() > deadline:
            raise TimeoutError('Ray command panel did not appear')
        time.sleep(.05)

    send('quit')
    confirm('Guard terminal quit', lambda e: e.get('confirm') and e['from'] == 'terminal')
    send('state')
    wait(lambda e: e.get('prompt'))
    type_keys('p8')
    ctrl = ui.server.keysym_to_keycode(XK.string_to_keysym('Control_L'))
    xtest.fake_input(ui.server, X.KeyPress, ctrl)
    try:
        ui.key('c')
    finally:
        xtest.fake_input(ui.server, X.KeyRelease, ctrl)
        ui.server.sync()
    confirm('Cancel the question in Ray', lambda e: e.get('from') == 'ray-viewer'
            and 'nothing changed' in e.get('said', ''))
    type_keys('quit')
    ui.key('Return')
    confirm('Guard palette quit', lambda e: e.get('confirm') and e['from'] == 'ray-viewer')
    send('where')
    wait(lambda e: e.get('line') == 'where')
    time.sleep(.3)
    type_keys('sta')
    ui.key('Up')
    ui.key('Return')
    confirm('Recall terminal command in Ray', lambda e: e.get('from') == 'ray-viewer'
            and e.get('line') == 'where')
    type_keys('qui')
    ui.key('Up')
    ui.key('Down')
    ui.key('Tab')
    time.sleep(.4)
    ui.key('Return')
    confirm('Restore draft and complete quit', lambda e: e.get('confirm') and e['from'] == 'ray-viewer')
    time.sleep(.5)
    ui.key('Escape')


def radius(pose):
    return math.dist(pose['position'], pose['bodyCenter'])


def on_target(first, pose):
    distance = radius(pose)
    direction = [(c - x) / distance for c, x in zip(pose['bodyCenter'], pose['position'])]
    return (first['body'] == pose['body'] == 'p8' and first['bodyCenter'] == pose['bodyCenter']
            and abs(radius(first) - distance) < 5 and math.dist(direction, pose['forward']) < .001)


def orbited(before, after):
    # Positions are expressed in scene units, not metres. A head turn alone
    # cannot change the eye position. Straight flight cannot hold the radius.
    return (on_target(before, after)
            and math.dist(before['position'], after['position']) > radius(before) * .01
            and math.dist(before['forward'], after['forward']) > .01)


def verify(folder, final):
    movie, = folder.glob('controls-*.mp4')
    with movie.with_suffix('.jsonl').open() as stream:
        first = last = json.loads(stream.readline())
        held = False
        for line in stream:
            last = json.loads(line)
            if not on_target(first, last):
                raise ValueError(f"Lost the orbit at frame {last['frameNumber']}")
            held |= last['pointer'] == 'look' and orbited(first, last)
    if (not movie.stat().st_size or not held or not orbited(first, last)
            or first['pointer'] != 'picker' or last['pointer'] != 'picker'
            or last['address'] != final['address']):
        raise ValueError("Ray's recording does not confirm the orbit and pointer release")
    print(f"Recorded radius {radius(first):.2f} → {radius(last):.2f} scene units", flush=True)


def selections(attach, folder, pick, send, wait, checks, final):
    # The command target is always shared. Ask each window independently
    # which highlight it retained, using its own display and report.
    with desktop(attach, folder / 'panes.jsonl') as nav, recording(nav, folder) as frame:
        def sample(step):
            nav.refresh()
            frame(dict(loading={}, observer={}, held=nav.held), step, 'Hold orbit', final)

        nav.click(100, 16)
        deadline = time.monotonic() + 8
        while nav.pane != 'Orbits' or 'p4' not in nav.spatial:
            sample('Open Spatial')
            if time.monotonic() > deadline:
                raise TimeoutError('Spatial did not offer p4')

        def check(step, source, target, sync, expected):
            changed = wait(lambda e: e.get('changed') == 'selection' and e.get('origin') == source)
            if changed.get('sync') != sync or changed.get('to') != target:
                raise ValueError(f'{step} received {changed}')
            for _ in range(6):
                sample(step)
            send('whereami')
            event = wait(lambda e: e.get('from') == 'ray' and e.get('said', '').startswith('{'))
            pose = json.loads(event['said'])
            ok = (nav.held == expected and pose.get('picked') == 'p8'
                  and pose['address'] == final['address'])
            print(json.dumps(dict(step=step, event=changed, navigator=nav.held, after=pose,
                                  passed=ok)), file=checks, flush=True)
            if not ok:
                raise ValueError(f'{step} failed. See checks.jsonl')
            print(f'Passed {step} · Navigator {nav.held} · Ray p8', flush=True)

        nav.click(*nav.aim('p4'))
        check('Keep Ray selection', 'navigator', 'p4', False, 'p4')
        pick()
        check('Keep Navigator selection', 'ray', 'p8', False, 'p4')
        send('set sync on')
        check('Link the highlights', 'navigator', 'p8', True, 'p8')


def drive(server, send, wait, checks, attach, folder):
    from Xlib import X
    from Xlib.ext import xtest

    ui = Input(server)
    window, = [w for w in ui.root.query_tree().children if w.get_attributes().map_state == X.IsViewable
               and (w.get_wm_name() or '').startswith('Ray')]
    window.configure(x=0, y=0)
    geometry = window.get_geometry()
    x, y = geometry.width // 2, geometry.height // 2
    target = window
    while True:
        children = [w for w in target.query_tree().children if w.get_attributes().map_state == X.IsViewable
                    and w.get_geometry().width > x]
        if not children:
            break
        target = children[0]
    target.set_input_focus(X.RevertToParent, X.CurrentTime)
    server.sync()

    def check(step, pointer, before=None):
        time.sleep(.75)
        send('whereami')
        event = wait(lambda e: e.get('from') == 'ray' and e.get('said', '').startswith('{'))
        pose = json.loads(event['said'])
        ok = (pose.get('body') == 'p8' and pose.get('pointer') == pointer
              and (before is None or orbited(before, pose)))
        print(json.dumps(dict(step=step, expected=pointer, after=pose, passed=ok,
                              radius=radius(pose) if 'bodyCenter' in pose else None)), file=checks, flush=True)
        if not ok:
            raise ValueError(f"{step} failed. See checks.jsonl")
        print(f"Passed {step} · {pointer} · {pose['address']}", flush=True)
        return pose

    check('Observe p8', 'picker')
    ui.click(x, y)
    pick = wait(lambda e: e.get('changed') == 'selection' and e.get('origin') == 'ray')
    if pick.get('to') != 'p8' or pick.get('sync') is not False:
        raise ValueError(f"Expected a p8 selection with sync off. Received {pick}")
    check('Pick p8', 'picker')
    ui.click(x // 12, y // 4)
    before = check('Click empty sky', 'look')
    xtest.fake_input(server, X.ButtonPress, 3)
    try:
        for i in range(1, 11):
            xtest.fake_input(server, X.MotionNotify, x=x + 6*i, y=y + 2*i)
            server.sync()
            time.sleep(.08)
    finally:
        xtest.fake_input(server, X.ButtonRelease, 3)
        server.sync()
    check('Orbit p8 with right drag', 'look', before)
    ui.key('Escape')
    final = check('Release with Esc', 'picker', before)
    selections(attach, folder, lambda: ui.click(x, y), send, wait, checks, final)
    palette(ui, send, wait, checks)
    return final


def controls(app, folder, tmp):
    events = folder / 'events.jsonl'
    with recording_display(folder, tmp, pointer=True) as (env, log, recorder):
        env['QT_SCALE_FACTOR'] = '1'
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        Path(tmp, 'config.json').write_text('{"ray":{"pointer":{"start":"picker"}}}')
        control = tmp + '/control'
        command = [app, '190', '--terminal', '--log', events, '--socket', control]
        with (closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server,
              (folder / 'checks.jsonl').open('x') as checks,
              terminal(command, log, env, folder / 'session.log') as (proc, send, drain)):
            def wait(matches, seconds=10):
                deadline = time.monotonic() + seconds
                while time.monotonic() < deadline and proc.poll() is None and recorder.poll() is None:
                    drain()
                    offset = stream.tell()
                    line = stream.readline()
                    if not line.endswith(b'\n'):
                        stream.seek(offset)
                        time.sleep(.05)
                        continue
                    event = json.loads(line)
                    if event.get('refused'):
                        raise ValueError(event['refused'])
                    if matches(event):
                        return event
                raise TimeoutError("Expected session event missing. See events.jsonl and session.log")

            deadline = time.monotonic() + 12
            while not events.exists() and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(.05)
            with events.open('rb') as stream:
                send('go p8 globe')
                wait(lambda e: e.get('changed') == 'loading' and e.get('to', {}).get('done') == 'shows', 150)
                send('ray hud minimal\nray overlay navigation on\nray record controls')
                wait(lambda e: e.get('said', '').startswith('Recording '))
                try:
                    final = drive(server, send, wait, checks, [app, 'attach', control, '--tell'], folder)
                finally:
                    send('ray record stop')
                    wait(lambda e: e.get('said', '').startswith('Saved '), 30)
                    send('quit yes')
                    if proc.wait(timeout=15):
                        raise OSError('Session failed. See session.log')
    verify(folder, final)
