"""Time the default GUI launch and retain its desktop, PTY and Ray evidence."""
from contextlib import closing
import json
import os
from pathlib import Path
import shlex
import shutil
import time

from .program_capture import recording_display
from .ray_controls import terminal
from .virtual_ui import Input, private_display


def delayed_generator(app, tmp, delay):
    """Slow only the first generation, forwarding real inputs and outputs."""
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    generator = (parts / 'bodies/build/bin/system').resolve()
    wrapper = Path(tmp, 'generator')
    wrapper.write_text(
        '#!/bin/sh\nset -eu\n'
        'if mkdir "$0.waiting" 2>/dev/null; then\n'
        f'    sleep {int(delay)}\n'
        '    touch "$0.released"\n'
        'fi\n'
        f'exec {shlex.quote(str(generator))} "$@"\n')
    wrapper.chmod(0o700)
    return wrapper


def windows(server):
    """Use top-level windows on the private Xwayland server only."""
    from Xlib import X, error
    for window in server.screen().root.query_tree().children:
        try:
            if window.get_attributes().map_state != X.IsViewable:
                continue
            title = window.get_wm_name() or ''
            classes = {c.lower() for c in window.get_wm_class() or ()}
            if title == 'Navigator' or 'ray_navigator' in classes:
                yield 'Navigator', window
            elif title.startswith('Ray') or 'ray' in classes:
                yield 'Ray', window
        except error.BadWindow:
            continue


def screen(server):
    from Xlib import X
    from PIL import Image
    root = server.screen().root
    size = root.get_geometry()
    raw = root.get_image(0, 0, size.width, size.height, X.ZPixmap, 0xffffffff)
    return Image.frombytes('RGB', (size.width, size.height), raw.data, 'raw', 'BGRX')


def browse(server, navigator):
    """Use the exposed Navigator prompt on the private, unmanaged X display."""
    from Xlib import X
    bounds = navigator.get_geometry()
    navigator.configure(stack_mode=X.Above)
    navigator.set_input_focus(X.RevertToParent, X.CurrentTime)
    ui = Input(server)
    ui.click(bounds.x + 65, bounds.y + bounds.height - 12)
    for key in ('a', 't', 'space', 'p', '8', 'Return'):
        ui.key(key)


def startup(app, folder, tmp, delay, cold):
    from Xlib import X
    from PIL import Image
    events = folder / 'events.jsonl'
    cmd = [app, '190', '--log', events]
    if delay:
        cmd.extend(['--generator', delayed_generator(app, tmp, delay)])
    with recording_display(folder, tmp, cold) as (env, log, recorder):
        env['QT_SCALE_FACTOR'] = '1'
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        with (closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server,
              (folder / 'checks.jsonl').open('x') as checks):
            start = time.monotonic()
            seen = set()
            mapped = {}
            return_at = None

            def mark(step, ok=True, **data):
                elapsed = round(time.monotonic() - start, 3)
                print(json.dumps(dict(seconds=elapsed, step=step, passed=ok, **data)), file=checks, flush=True)
                print(f'{elapsed:6.2f}s  {step}', flush=True)
                if not ok:
                    raise ValueError(f'{step} failed. See checks.jsonl and events.jsonl')
                seen.add(step)

            def pending():
                return Path(tmp, 'generator.waiting').exists() and not Path(tmp, 'generator.released').exists()

            with terminal(cmd, log, env, folder / 'session.log', answer_probe=True) as (proc, send, drain):
                def tick():
                    drain()
                    if proc.poll() is not None or recorder.poll() is not None:
                        raise OSError('Startup stopped early. See session.log and display.log')
                    if time.monotonic() > start + 240:
                        raise TimeoutError('Startup timed out. See checks.jsonl and events.jsonl')

                while not events.exists():
                    tick()
                    time.sleep(.025)
                with events.open('rb') as stream:
                    while True:
                        tick()
                        if 'Ask terminal for help' not in seen and (not delay or pending()):
                            send('help')
                            mark('Ask terminal for help', delaySeconds=delay or 0, cold=cold)
                        if 'Ray mapped' not in seen or 'Navigator mapped' not in seen:
                            for name, window in windows(server):
                                mapped[name] = window
                                if name + ' mapped' not in seen:
                                    mark(name + ' mapped', duringDelay=pending())
                        if delay and len(mapped) == 2 and 'Browse during load' not in seen:
                            browse(server, mapped['Navigator'])
                            mark('Browse during load')
                            return_at = time.monotonic() + 1
                        if return_at and time.monotonic() >= return_at:
                            mapped['Ray'].configure(stack_mode=X.Above)
                            server.sync()
                            return_at = None
                        if 'Navigator mapped' in seen and 'Navigator painted' not in seen:
                            image = screen(server)
                            low, high = image.convert('L').getextrema()
                            if high - low > 20 and 'Ray mapped' not in seen:
                                during = pending()
                                mark('Navigator painted', not delay or during, duringDelay=during)
                                image.save(folder / 'navigator.png')
                        offset = stream.tell()
                        line = stream.readline()
                        if not line.endswith(b'\n'):
                            stream.seek(offset)
                            time.sleep(.025)
                            continue
                        event = json.loads(line)
                        if event.get('refused'):
                            raise ValueError(event['refused'])
                        if event.get('changed') == 'loading' and (event.get('to') or {}).get('done') not in (None, '', 'shows'):
                            raise ValueError('Ray startup failed: ' + event['to']['done'])
                        if event.get('from') == 'navigator' and 'crashed' in event.get('said', ''):
                            raise ValueError(event['said'])
                        entry = event.get('entry', {})
                        if event.get('from') == 'terminal' and entry.get('command') == 'help' and entry.get('done'):
                            during = pending()
                            mark('Terminal answered', not delay or during, duringDelay=during)
                        if event.get('changed') == 'startup':
                            mark('Startup ' + (event.get('to') or {}).get('phase', 'finished'), startup=event.get('to'))
                        if event.get('changed') == 'bodies' and 'System available' not in seen:
                            mark('System available', any(b.get('id') == 'p12' for b in event['to']))
                        if event.get('from') == 'navigator' and entry.get('command') == 'at p8' and not entry.get('done'):
                            mark('Navigator input')
                        if event.get('changed') == 'at' and event.get('to') == 'p8':
                            mark('Navigator browsed p8', 'Ray acknowledged orbit' not in seen)
                        if event.get('changed') == 'loading' and (event.get('to') or {}).get('done') == 'shows':
                            mark('Ray acknowledged orbit', event['to'].get('of') == 'p12')
                            send('whereami')
                        if event.get('from') == 'ray' and event.get('said', '').startswith('{'):
                            pose = json.loads(event['said'])
                            mark('Camera in orbit', bool(pose.get('address')) and pose.get('heightM', 0) > 4_000_000, camera=pose)
                            send('frame')
                        if event.get('rendered') and event.get('from') == 'ray':
                            shutil.copyfile(event['picture'], folder / 'frame.png')
                            with Image.open(folder / 'frame.png') as frame:
                                low, high = frame.convert('L').getextrema()
                                mark('Ray framebuffer', high - low > 20, pixels=frame.size)
                            break
                expected = {'Terminal answered', 'Navigator painted', 'System available',
                            'Ray mapped', 'Ray acknowledged orbit', 'Camera in orbit'}
                if delay:
                    expected.update(('Navigator input', 'Navigator browsed p8'))
                mark('Default launch', expected <= seen, missing=sorted(expected - seen))
                time.sleep(1)
                screen(server).save(folder / 'desktop.png')
                send('quit yes')
                if proc.wait(timeout=20):
                    raise OSError('Session failed. See session.log')
