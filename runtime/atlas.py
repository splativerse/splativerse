"""Inspect a body on the map and globe while Ray holds a physical orbit."""
from base64 import b64decode
from contextlib import closing
import json
import math
from pathlib import Path
import time

from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered
from .virtual_ui import desktop, recording, private_display, viewer_windows, WIDTH, HEIGHT


def pixels(server, path):
    # The observer framebuffer excludes presentation overlays. Read the
    # composited client on the isolated display, including HUD guide lines.
    from PIL import Image
    from Xlib import X
    window, = [w for name, w in viewer_windows(server) if name == 'Ray']
    size = window.get_geometry()
    raw = window.get_image(0, 0, size.width, size.height, X.ZPixmap, 0xffffffff)
    image = Image.frombytes('RGB', (size.width, size.height), raw.data, "raw", "BGRX")
    image.save(path)
    return image


def changed(before, after, box):
    from PIL import ImageChops
    return sum(ImageChops.difference(before.crop(box), after.crop(box)).convert('L').histogram()[6:])


def match(trip, site, guide, source):
    cell, point = site['mapCell'], site['frame']
    grid = guide['regions']
    w, h = grid['width'], grid['height']
    x = int((point['longitude'] + 180) * w / 360)
    y = int((point['latitude'] + 90) * h / 180)
    index = b64decode(grid['indices'], validate=True)[y*w + x]
    trip.check(f'Match the {source} selection to the HUD raster at the same epoch',
               site['body'] == guide['body'] == 'p12'
               and site['sample']['seconds'] == guide['epochSeconds'] == 0
               and cell['status'] == 'available' and cell['layer'] == guide['layer']
               and (cell['width'], cell['height'], cell['column'], cell['row']) == (w, h, x, y)
               and cell['index'] == index and grid['palette'][index] == cell['color']
               and all(cell[k] == grid['classes'][index][k] for k in ('letters', 'words', 'color')),
               frame=point, cell=cell)


def inspect(trip, camera, guide):
    from PIL import Image
    panes = trip.folder / 'panes.jsonl'
    with desktop([trip.app, 'attach', trip.control, '--tell'], panes) as ui, \
            recording(ui, trip.folder) as frame:
        def show(step, ready=lambda: True):
            deadline = time.monotonic() + 15
            steady = 0
            while steady < 8:
                ui.refresh()
                frame(dict(loading={}, observer=camera), step, 'Hold orbit', camera)
                steady = steady + 1 if ready() else 0
                if time.monotonic() > deadline:
                    raise TimeoutError(f'{step} failed. See panes.jsonl')
            return Image.frombytes('RGB', (WIDTH, HEIGHT), ui.pixels())

        def pick(name, x, y):
            ui.ways.clear()
            ui.click(x, y)
            picture = show('Choose a point on the ' + name, lambda: 'Inspect site' in ui.ways)
            picture.save(trip.folder / (name + '.png'))
            ui.click(*ui.aim('Inspect site'))
            event = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}), 30)
            site = event['entry']['details']['site']
            match(trip, site, guide, name)
            show('Read the ' + name + ' observation')
            return site

        on = show('Find daylight on the atlas', lambda: ui.diagram == 'p12' and '"surface":"p12"' in panes.read_text())
        on.save(trip.folder / 'night.png')
        trip.send('set night off')
        off = show('Hide night hatching')
        off.save(trip.folder / 'day.png')
        trip.send('set night on')
        show('Restore night hatching')
        globe = changed(off, on, (60, 190, 345, 455))
        chart = changed(off, on, (410, 190, 1000, 455))
        trip.check('Show night hatching by default on both projections', globe > 100 and chart > 100,
                   globePixels=globe, mapPixels=chart)
        # Interior picks on the private fixed-size desktop, away from seams.
        site = pick('map', 736, 253)
        trip.send('tool site-report')
        entry = trip.wait(lambda e: e.get('entry', {}).get('command') == 'tool site-report'
                          and e['entry'].get('done'))['entry']
        details = entry['details']
        page, = details['reports']
        trip.check('Export the selected category and measurement together',
                   json.loads(Path(details['data']).read_text()) == site
                   and site['mapCell']['color'] in Path(page).read_text(), report=page)
        other = pick('globe', 227, 316)
        trip.check('Change the selection while holding the observer in orbit',
                   other['frame'] != site['frame'] and same_view(rendered(trip), camera))
        return site


def project(camera, site):
    lat, lon = (math.radians(site['frame'][k]) for k in ('latitude', 'longitude'))
    normal = math.cos(lat)*math.sin(lon), math.sin(lat), math.cos(lat)*math.cos(lon)
    p = [n*camera['terrain']['referenceRadiusM'] - c for n, c in zip(normal, camera['position'])]
    f, u = camera['forward'], camera['up']
    r = [f[i-2]*u[i-1] - f[i-1]*u[i-2] for i in range(3)]

    def dot(a, b):
        return sum(x*y for x, y in zip(a, b))

    if dot(p, normal) >= 0 or dot(p, f) <= 0:
        raise ValueError('Selected map point is not visible in the fixed orbit')
    w, h = camera['pixels']
    magnify = w/2 / math.tan(math.radians(camera['horizontalFovDeg']/2)) / dot(p, f)
    return round(w/2 + magnify*dot(p, r)), round(h/2 - magnify*dot(p, u))


def atlas(app, folder, tmp):
    with (recording_display(folder, tmp) as (env, log, _),
          closing(private_display(env['DISPLAY'], env['XAUTHORITY'])) as server,
          (folder / 'checks.jsonl').open('x') as checks):
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'atlas', '--browse', '--no-session', gui=True):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send('clock set 0\nset atlas-with-others open\nat p12\ngo p12 orbit')
            trip.ready()
            trip.send('ray overlay standpoint off')
            time.sleep(1)
            camera = rendered(trip)
            guide = json.loads(Path(camera['scene'] + '.standpoint.json').read_text())
            site = inspect(trip, camera, guide)
            before = pixels(server, folder / 'orbit.png')
            trip.send('ray overlay standpoint on')
            time.sleep(.8)
            after = pixels(server, folder / 'overlay.png')
            x, y = project(camera, site)
            from PIL import ImageColor
            tint = ImageColor.getrgb(site['mapCell']['color'])
            count = changed(before, after, (x-12, y-12, x+13, y+13))
            # Film grain varies per frame. Allow a few levels per channel
            # and accept both the translucent wash and the finer hatch.
            matches = 0
            if 12 <= x < after.width-12 and 12 <= y < after.height-12:
                for j in range(y-4, y+5):
                    for i in range(x-4, x+5):
                        old, new = before.getpixel((i, j)), after.getpixel((i, j))
                        if any(max(abs(a*(1-alpha) + c*alpha - b) for a, b, c in zip(old, new, tint))
                               <= 4 for alpha in (.16, .46)):
                            matches += 1
            trip.check('See the overlay at the projected map location without moving Ray',
                       list(after.size) == camera['pixels'] and 12 <= x < after.width-12
                       and 12 <= y < after.height-12 and count > 150
                       and matches > 40 and same_view(camera, rendered(trip)),
                       point=[x, y], tint=tint, matchingPixels=matches, changedPixels=count)
