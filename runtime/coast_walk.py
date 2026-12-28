"""Walk inland on the private display while recording Ray and its camera."""
from contextlib import closing
import math
from pathlib import Path
import time

from .exploration import same_view, standing
from .recovery import rendered
from .virtual_ui import private_display, viewer_windows


def walk(trip, env, report):
    from Xlib import X, XK
    from Xlib.ext import xtest

    if env.get('XAUTHORITY') != str(Path(trip.tmp) / 'auth') or env.get('QT_QPA_PLATFORM') != 'xcb':
        raise ValueError('The coastal walk needs the private journey display')
    start = report['camera']
    scatter = report['terrain']['scatter']
    trip.check('Start on foot beside the planted coast',
               standing(report) and start['navigation'] == 'walk' and start['pointer'] == 'look'
               and scatter['id'] and scatter['trees'] > 0 and scatter['small'] > 0, scatter=scatter)

    with (closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server,
          trip.film('coast-walk')):
        window, = [w for name, w in viewer_windows(server) if name == 'Ray']
        window.configure(stack_mode=X.Above)
        window.set_input_focus(X.RevertToParent, X.CurrentTime)
        server.sync()
        # The surveyed openings face the water to the east. Sweep left and
        # down, reading the cursor each time because Ray recentres it.
        for _ in range(30):
            pointer = server.screen().root.query_pointer()
            xtest.fake_input(server, X.MotionNotify, x=pointer.root_x - 31, y=pointer.root_y + 3)
            server.sync()
            time.sleep(.05)
        time.sleep(.3)
        turned = rendered(trip)
        trip.check('Turn inland with mouse look', math.dist(start['forward'], turned['forward']) > 1
                   and math.sin(math.radians(turned['headingDeg'])) < -.3, camera=turned)

        # Real press/release pairs use the same key sampling as a human
        # walker. Release inside the display context even after a failure.
        for key, seconds in [('Up', 2.6), ('Left', .9)]:
            # Pointer capture may transfer focus to a Qt child. Target the
            # top-level Ray window again before pressing each key.
            window.set_input_focus(X.RevertToParent, X.CurrentTime)
            code = server.keysym_to_keycode(XK.string_to_keysym(key))
            try:
                xtest.fake_input(server, X.KeyPress, code)
                server.sync()
                time.sleep(seconds)
            finally:
                xtest.fake_input(server, X.KeyRelease, code)
                server.sync()
        time.sleep(2.7)  # allow the final step and sideways lean to settle
        stopped = rendered(trip)
        time.sleep(.7)
        held = rendered(trip)
        distance = math.dist(start['position'], stopped['position'])
        trip.check('Walk inland and stop when the keys are released',
                   1 < distance < 15 and stopped['longitudeDeg'] < start['longitudeDeg']
                   and stopped['navigation'] == 'walk' and same_view(stopped, held),
                   distanceM=distance, stopped=stopped, held=held)
    trip.send('survey')
    final = trip.wait(lambda e: 'survey' in e, 60)['survey']
    trip.check('Survey the same planted patch after the walk',
               standing(final) and same_view(held, final['camera'])
               and final['system'] == report['system'] and final['body'] == report['body']
               and final['terrain']['scatter']['id'] == scatter['id'] and trip.capture('inland') > 8,
               survey=final)
    return final
