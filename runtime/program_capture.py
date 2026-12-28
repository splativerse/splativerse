"""Film an installed program across Ray window replacements on Linux."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import select
import signal
import subprocess as sp
import time


@contextmanager
def child(args, log, env, stop=signal.SIGTERM, **kwargs):
    # The compositor has its own bus and descendants. Never signal the
    # operator's display server or session.
    proc = sp.Popen(args, env=env, stderr=log, start_new_session=True, **kwargs)
    try:
        yield proc
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, stop)
                proc.wait(10)
            except ProcessLookupError:
                pass
            except sp.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
        for stream in (proc.stdout, proc.stdin):
            if stream:
                stream.close()


def authorize(env, name, cookie):
    if sp.run(['xauth', '-q', '-f', env['XAUTHORITY']], env=env, text=True,
              input=f'add {name} . {cookie}\n').returncode:
        raise OSError('Cannot authorize the private display')


@contextmanager
def display(tmp, log):
    env = dict(os.environ, XDG_CONFIG_HOME=tmp, XDG_RUNTIME_DIR=tmp,
               XAUTHORITY=tmp + '/auth', QT_FORCE_STDERR_LOGGING='1')
    for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'WAYLAND_SOCKET', 'DBUS_SESSION_BUS_ADDRESS'):
        env.pop(key, None)
    name = 'wayland-ray'
    launch = ['dbus-run-session', '--', 'kwin_wayland', '--virtual', '--width', '1600',
              '--height', '1100', '--no-lockscreen', '--no-global-shortcuts', '--socket', name]
    with child(launch, log, env, stdout=log) as compositor:
        deadline = time.monotonic() + 12
        while not (Path(tmp) / name).is_socket():
            if compositor.poll() is not None or time.monotonic() > deadline:
                raise OSError('No virtual KWin display. See display.log')
            time.sleep(.1)
        env['WAYLAND_DISPLAY'] = name
        cookie = secrets.token_hex(16)
        Path(env['XAUTHORITY']).touch(mode=0o600)
        authorize(env, ':0', cookie)
        launch = ['Xwayland', '-displayfd', '1', '-geometry', '1300x900',
                  '-auth', env['XAUTHORITY'], '-nolisten', 'tcp', '-terminate']
        with child(launch, log, env, stdout=sp.PIPE) as server:
            if not select.select([server.stdout], [], [], 12)[0]:
                raise OSError('Private Xwayland startup timed out')
            number = server.stdout.readline().strip()
            if not number.isdigit():
                raise OSError('No private Xwayland display. See display.log')
            env['DISPLAY'] = ':' + number.decode('ascii')
            authorize(env, env['DISPLAY'], cookie)
            env['QT_QPA_PLATFORM'] = 'xcb'
            yield env


@contextmanager
def recording_display(folder, tmp, cold=False, pointer=False):
    # Raise through the context managers on external termination as on Ctrl+C.
    def interrupted(signum, frame):
        raise SystemExit(128 + signum)

    previous = signal.signal(signal.SIGTERM, interrupted)
    try:
        with _record(folder, tmp, cold, pointer) as run:
            yield run
    finally:
        signal.signal(signal.SIGTERM, previous)


@contextmanager
def _record(folder, tmp, cold, pointer):
    with (folder / 'display.log').open('x') as log, display(tmp, log) as env:
        movie = folder / 'display.mp4'
        record = ['ffmpeg', '-nostdin', '-n', '-v', 'error', '-f', 'x11grab',
                  '-draw_mouse', str(int(pointer)), '-framerate', '6', '-video_size', '1300x900',
                  '-i', env['DISPLAY'], '-c:v', 'libx264', '-threads', '2',
                  '-preset', 'veryfast', '-pix_fmt', 'yuv420p', str(movie)]
        env.update(SPLATIVERSE_OUTPUT=str(folder), SPLATIVERSE_SETTINGS=tmp)
        if cold:
            env.update(XDG_CACHE_HOME=str(folder / 'cache'),
                       MESA_SHADER_CACHE_DIR=str(folder / 'driver'),
                       __GL_SHADER_DISK_CACHE_PATH=str(folder / 'driver'))
            (folder / 'driver').mkdir()
        with child(record, log, env, signal.SIGINT) as recorder:
            deadline = time.monotonic() + 10
            while not movie.exists():
                if recorder.poll() is not None or time.monotonic() > deadline:
                    raise OSError('Display recording did not start. See display.log')
                time.sleep(.1)
            yield env, log, recorder
        if recorder.returncode not in (0, 255) or movie.stat().st_size < 256:
            raise OSError('Cannot finalize display.mp4. See display.log')


def capture(app, folder, tmp, program, cold):
    with recording_display(folder, tmp, cold) as (env, log, recorder):
        command = [app, '190', '--terminal', '--run', program, '--exit-after',
                   '--log', folder / 'events.jsonl']
        start = time.monotonic()
        with (folder / 'session.log').open('x') as output, child(
                command, log, env, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as session:
            for line in session.stdout:
                elapsed = time.monotonic() - start
                print(f'{elapsed:9.3f} {line}', end='', file=output, flush=True)
                if line.startswith(('> go ', 'Ray shows ', 'Saved ')):
                    print(f'{elapsed:9.3f} {line.strip()}', flush=True)
                if recorder.poll() is not None:
                    raise OSError('Display recording stopped early. See display.log')
            if session.wait():
                raise OSError('Program failed. See session.log and display.log')
