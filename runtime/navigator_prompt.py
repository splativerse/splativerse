"""Drive Navigator's entry against an interactive session on a private X display."""
import json
import os
from pathlib import Path
import socket
import time

from .ray_controls import terminal
from .virtual_ui import HEIGHT, WIDTH, desktop, recording


def cancel(ui):
    from Xlib import X, XK
    from Xlib.ext import xtest
    ctrl = ui.server.keysym_to_keycode(XK.string_to_keysym('Control_L'))
    xtest.fake_input(ui.server, X.KeyPress, ctrl)
    try:
        ui.key('c')
    finally:
        xtest.fake_input(ui.server, X.KeyRelease, ctrl)
        ui.server.sync()


def prompt(app, folder, tmp):
    control, watch = tmp + '/control', tmp + '/watch'
    events = folder / 'events.jsonl'
    command = [app, '190', '--terminal', '--socket', control, '--watch-socket', watch, '--log', events]
    env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=str(folder))
    with ((folder / 'session-errors.log').open('x') as log,
          (folder / 'checks.jsonl').open('x') as checks,
          terminal(command, log, env, folder / 'session.log', answer_probe=True) as (proc, send, drain)):
        deadline = time.monotonic() + 15
        while not (Path(control).exists() and events.exists()):
            drain()
            if proc.poll() is not None or time.monotonic() > deadline:
                raise TimeoutError('Session unavailable. See session-errors.log and session.log')
            time.sleep(.05)
        with (desktop([app, 'attach', control, '--tell'], folder / 'panes.jsonl') as ui,
              recording(ui, folder) as frame, events.open('rb') as stream):
            state = dict(observer={}, loading={})

            def check(label, shot, event, passed):
                print(json.dumps(dict(step=label, frame=shot['frameNumber'], passed=passed,
                                      event=event)), file=checks, flush=True)
                if not passed:
                    raise ValueError(f'{label} failed. See events.jsonl and navigator.mp4')
                print('Passed', label, flush=True)

            def question(label, shot, expected):
                # Ask a newly connected, read-only client. An acknowledgement
                # in the event log could belong to an earlier cancellation.
                with socket.socket(socket.AF_UNIX) as link:
                    link.settimeout(5)
                    link.connect(watch)
                    with link.makefile('rb') as reader:
                        now = json.loads(reader.readline())['now']
                check(label, shot, dict(asks=now.get('asks'), prompt=now.get('prompt')),
                      now.get('asks') == expected and bool(now.get('prompt')) == bool(expected))

            def step(label, matches=None, frames=4):
                # Retain the action and a short view of its result. A session
                # acknowledgement with the expected origin is the actual test.
                deadline = time.monotonic() + 8
                result = None
                while True:
                    drain()
                    if proc.poll() is not None:
                        raise OSError(f'Session closed during {label}. See session.log')
                    while True:
                        offset = stream.tell()
                        line = stream.readline()
                        if not line.endswith(b'\n'):
                            stream.seek(offset)
                            break
                        event = json.loads(line)
                        if event.get('refused'):
                            raise ValueError(event['refused'])
                        if event.get('changed') in ('at', 'loading', 'observer'):
                            state[event['changed']] = event['to']
                        if 'prompt' in event:
                            state['prompt'] = event['prompt']
                        if matches and matches(event):
                            result = event
                    shot = frame(state, label, label, {})
                    if (not matches or result) and frames <= 1:
                        break
                    frames -= 1
                    if time.monotonic() > deadline:
                        break
                if matches:
                    evidence = {k: v for k, v in (result or {}).items() if k not in ('to', 'options')}
                    check(label, shot, evidence, bool(result))
                return shot

            def keys(*names):
                for key in names:
                    ui.key(key)

            step('System ready', lambda e: e.get('changed') == 'bodies' and bool(e.get('to')), frames=8)
            ui.click(300, HEIGHT - 14)
            send('state')
            step('Terminal asks for a body', lambda e: e.get('asks') == 'body')
            keys('p', '8')
            # Resizing sends a delayed layout save. Check the live question
            # immediately before Ctrl+C so an earlier cancellation cannot pass.
            window = next(w for w in ui.root.query_tree().children if w.get_wm_name() == 'Navigator')
            window.configure(width=WIDTH - 48)
            ui.server.sync()
            resized = step('Save resized layout', lambda e: e.get('changed') == 'settings'
                           and 'arrangement' in e['to'], frames=8)
            question('Retain the question across a resize', resized, 'body')
            cancel(ui)
            cleared = step('Cancel from Navigator', lambda e: e.get('from') == 'navigator'
                           and 'nothing changed' in e.get('said', ''))
            question('Clear the shared question', cleared, '')

            send('where')
            step('Terminal history entry', lambda e: e.get('from') == 'terminal' and e.get('line') == 'where')
            # An empty line can repeat the previous command. A guarded quit
            # clears repeat while leaving the shared history intact.
            send('quit')
            step('Guard terminal quit', lambda e: e.get('from') == 'terminal' and e.get('confirm'))
            keys('s', 't', 'a', 'Up')
            step('Recall the terminal command')
            ui.key('Return')
            step('Submit recalled command in Navigator', lambda e: e.get('from') == 'navigator'
                 and e.get('line') == 'where')
            keys('q', 'u', 'i')
            step('Leave a draft')
            ui.key('Up')
            step('Visit history')
            ui.key('Down')
            step('Return to the draft')
            ui.key('Tab')
            step('Complete the word')
            ui.key('Return')
            step('Restore draft, complete and guard quit', lambda e: e.get('from') == 'navigator'
                 and e.get('confirm'), frames=8)
            send('where')
            step('Terminal still responds', lambda e: e.get('from') == 'terminal'
                 and e.get('entry', {}).get('command') == 'where' and e['entry'].get('done'))
        send('quit yes')
        if proc.wait(timeout=12):
            raise OSError('Session failed. See session-errors.log and session.log')
