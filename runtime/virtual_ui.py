"""Record and drive only an application we start inside a fresh Xvfb."""
from contextlib import contextmanager
import json
import os
import subprocess as sp
import time

WIDTH, HEIGHT, FPS = 1440, 960, 10


def viewer_windows(server):
    """Use top-level windows on the private Xwayland server only."""
    from Xlib import X, error
    for window in server.screen().root.query_tree().children:
        try:
            if window.get_attributes().map_state != X.IsViewable:
                continue
            # A Unicode FPS placeholder can leave Xlib's legacy WM_NAME
            # empty. The Qt application class stays stable across frames.
            title = window.get_wm_name() or ''
            classes = {c.lower() for c in window.get_wm_class() or ()}
            if title == 'Navigator' or 'ray_navigator' in classes:
                yield 'Navigator', window
            elif title.startswith('Ray') or 'ray' in classes:
                yield 'Ray', window
        except error.BadWindow:
            continue


def private_display(name, cookie):
    """Authenticate explicitly. Never send input via the default display."""
    from Xlib import display
    if not name.startswith(":") or not cookie:
        raise OSError("Cannot open the private X display")
    old = os.environ.get("XAUTHORITY")
    os.environ["XAUTHORITY"] = cookie
    try:
        return display.Display(name)
    finally:
        if old is None:
            os.environ.pop("XAUTHORITY", None)
        else:
            os.environ["XAUTHORITY"] = old


@contextmanager
def desktop(command, reports):
    from Xlib import X
    # The child receives a private cookie and the virtual display number.
    # Never fall back to the operator's display for synthetic input.
    env = dict(os.environ, QT_QPA_PLATFORM="xcb", QT_SCALE_FACTOR="1", QT_FONT_DPI="96")
    for key in ("DISPLAY", "WAYLAND_DISPLAY", "QT_SCREEN_SCALE_FACTORS"):
        env.pop(key, None)
    launch = ['xvfb-run', '-a', '-s', f'-screen 0 {WIDTH}x{HEIGHT}x24 -nolisten tcp',
              'sh', '-ec', 'printf "%s\\n%s\\n" "$DISPLAY" "$XAUTHORITY"; exec cat']
    with (reports.open('xb') as output, reports.open('rb') as events,
          sp.Popen(launch, env=env, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as keeper):
        name, cookie = keeper.stdout.readline().strip(), keeper.stdout.readline().strip()
        server = private_display(name, cookie)
        env.update(DISPLAY=name, XAUTHORITY=cookie)
        proc = sp.Popen(command, env=env, stdout=output)
        try:
            root = server.screen().root
            deadline = time.monotonic() + 12
            while proc.poll() is None and time.monotonic() < deadline:
                for window in root.query_tree().children:
                    if window.get_wm_name() == 'Navigator' and window.get_attributes().map_state == X.IsViewable:
                        window.configure(x=0, y=0, width=WIDTH, height=HEIGHT)
                        window.set_input_focus(X.RevertToParent, X.CurrentTime)
                        server.sync()
                        yield Desktop(server, events)
                        return
                time.sleep(.1)
            raise TimeoutError("Navigator did not appear")
        finally:
            server.close()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(3)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()


class Input:
    def __init__(self, server):
        self.server = server
        self.root = server.screen().root
        self.pointer = None

    def click(self, x, y):
        from Xlib import X
        from Xlib.ext import xtest
        self.pointer = (x, y)
        xtest.fake_input(self.server, X.MotionNotify, x=x, y=y)
        xtest.fake_input(self.server, X.ButtonPress, 1)
        xtest.fake_input(self.server, X.ButtonRelease, 1)
        self.server.sync()

    def double_click(self, x, y):
        self.click(x, y)
        time.sleep(.06)
        self.click(x, y)

    def key(self, name):
        from Xlib import X, XK
        from Xlib.ext import xtest
        code = self.server.keysym_to_keycode(XK.string_to_keysym(name))
        if not code:
            raise ValueError(f"Unknown key {name}")
        xtest.fake_input(self.server, X.KeyPress, code)
        xtest.fake_input(self.server, X.KeyRelease, code)
        self.server.sync()


class Desktop(Input):
    def __init__(self, server, events):
        super().__init__(server)
        self.events = events
        self.signs = {}
        self.belts = {}
        self.scope = ""
        self.spatial = {}
        self.locate = {}
        self.pane = self.diagram = self.focus = ""
        self.held = ""
        self.ways = {}

    def refresh(self):
        # Geometry reports are hints for aiming real clicks. The session
        # independently reports their effects.
        while True:
            offset = self.events.tell()
            row = self.events.readline()
            if not row.endswith(b'\n'):
                self.events.seek(offset)
                return
            event = json.loads(row)
            if 'locate' in event:
                self.locate = event
            if 'active' in event:
                self.pane = event['active']
            if 'shows' in event:
                self.diagram = event['shows']
            if 'orbits' in event:
                if 'held' in event:
                    self.held = event['held']
                self.focus = event.get('stands', '')
                self.scope = event['orbits']
                self.spatial = {p.get('body') or p.get('word'): p
                                for p in event.get('places', [])
                                if not event.get('moving') and (p.get('word') or p.get('body'))}
                self.belts = {b['belt']: b for b in event.get('belts', []) if not event.get('moving')}
                self.signs = {p['target']: p for p in event.get('posts', [])
                              if p.get('target') and p['seen'] > .2 and not event.get('moving')}
            if 'card' in event:
                self.ways = {w['way']: w for w in event['ways']}

    def aim(self, name):
        self.refresh()
        item = (self.signs.get(name) or self.spatial.get(name)
                if self.pane == 'Orbits' else self.ways.get(name))
        if name == 'Ray at ' + self.locate.get('locate', ''):
            item = self.locate
        if not item or not item.get('screen'):
            raise ValueError(f"No visible target for {name}. See panes.jsonl")
        x, y = map(round, item['screen'])
        if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
            raise ValueError(f"{name} is outside the virtual display")
        return x, y

    def pixels(self):
        from Xlib import X
        from PIL import Image, ImageDraw
        raw = self.root.get_image(0, 0, WIDTH, HEIGHT, X.ZPixmap, 0xffffffff)
        image = Image.frombytes('RGB', (WIDTH, HEIGHT), raw.data, "raw", "BGRX")
        if self.pointer:
            x, y = self.pointer
            ImageDraw.Draw(image).ellipse((x-11, y-11, x+11, y+11), outline='#ff9955', width=2)
        return image.tobytes()


@contextmanager
def recording(ui, folder):
    command = ['ffmpeg', '-nostdin', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
               '-preset', 'veryfast', '-pix_fmt', 'yuv420p', str(folder / 'navigator.mp4')]
    with (folder / 'navigator.jsonl').open('x') as stream, sp.Popen(command, stdin=sp.PIPE) as encoder:
        start = time.monotonic()
        number = 0

        def frame(state, step, expectation, departure):
            nonlocal number
            time.sleep(max(0, start + number / FPS - time.monotonic()))
            pixels = ui.pixels()
            elapsed = time.monotonic() - start
            encoder.stdin.write(pixels)
            row = dict(state, frameNumber=number, timeMs=round(number * 1000 / FPS),
                       elapsedMs=round(elapsed * 1000), interface="Navigator", step=step,
                       expected=expectation, departure=departure)
            if state['loading'] or 'latitudeDeg' not in state['observer']:
                row['posePending'] = True
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            number += 1
            return row

        yield frame
        encoder.stdin.close()
        if encoder.wait():
            raise OSError("Navigator recording failed")
