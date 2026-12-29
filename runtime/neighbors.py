"""Exercise accepted surface placements across ownership boundaries."""
import html
import math
import time
from pathlib import Path


def complete_hits(page):
    """Return immutable placement facts without observer-relative distances."""
    query = page.get('nearby', {})
    groups = query.get('groups', [])
    if (query.get('complete') is not True or query.get('groupsOmitted')
            or (query.get('cubeVertex') and query.get('required') != 3)
            or not 0 < query.get('required', 0) == query.get('searched')
            or not 0 < len(groups) <= 16 or groups[0] != query.get('nearest')):
        return {}
    hits = {}
    previous = (-1, "")
    for hit in groups:
        distance = hit.get('distanceNominalM', -1)
        key = hit.get('id')
        if (not key or key in hits or len(hit.get('home', [])) != 3 or not hit.get('revision')
                or not 0 <= distance <= query.get('radiusNominalM', -1) or previous > (distance, key)):
            return {}
        previous = distance, key
        hits[key] = {k: v for k, v in hit.items() if k != 'distanceNominalM'}
    return hits


def compare(trip, step, before, after):
    a, b = complete_hits(before), complete_hits(after)
    trip.check(step, bool(a) and a == b and next(iter(a)) == next(iter(b)),
               before=before.get('nearby'), after=after.get('nearby'))


def walk_across(trip, start):
    """Start just east of a boundary, look west, walk across and look back."""
    page = start['terrain']['surfaceStream']
    a = complete_hits(page)
    key = next(iter(a), None)
    trip.check('Resolve a closer placement outside the camera region',
               bool(a) and a[key]['home'] != page['home']
               and key != page.get('nearest', {}).get('id'), region=page)
    compare(trip, 'Read the same neighbours with whereami and survey', page,
            trip.camera()['terrain']['surfaceStream'])
    heading = start['camera']['headingDeg']
    trip.send(f'ray turn {math.remainder(heading-270,360):.7f}')
    time.sleep(.5)
    trip.send('ray stride 1 0 0 off')
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            time.sleep(.1)
            view = trip.camera()
            if view['terrain']['surfaceStream']['home'] != page['home']:
                break
    finally:
        trip.send('ray stride 0 0 0 off')
    trip.send(f'ray turn {math.remainder(270-heading,360):.7f}')
    trip.settle()
    trip.send('survey')
    stop = trip.wait(lambda e: 'survey' in e, 60)['survey']
    other = stop['terrain']['surfaceStream']
    b = complete_hits(other)
    same = {k: v for k, v in a.items() if b.get(k) == v}
    reports = [Path(s['report']).read_text() for s in (start, stop)]
    trip.check('Walk into the neighbouring region and recover the same closest placement',
               stop['camera']['navigation'] == 'walk' and stop['body'] == start['body']
               and other['home'] == a[key]['home'] and other.get('nearest', {}).get('id') == key
               and next(iter(b), None) == key and key in same and trip.capture('across') > 8, survey=stop)
    # Provider facts, independent of how Ray represents each item in the frame.
    plants = [k for k, v in same.items() if v['properties'].get('form')]
    fragments = [k for k, v in same.items() if v['properties'].get('material')]
    listed = all(html.escape(k) in report for k in plants + fragments for report in reports)
    trip.check('Inspect a plant and fragment from both sides of the boundary',
               bool(plants and fragments) and listed,
               plants=plants, fragments=fragments)
