"""Time the first landing of a completed 'journey revisit' using its film clock."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from runtime.review import check_timeline


def arrival(rows, survey):
    target = survey['camera']['position']
    page = survey['terrain']['surfaceStream']
    identity = ('home', 'digest', 'accepted')
    if not all(k in page for k in identity) or not page['digest']:
        raise ValueError('missing placement identity at contact')

    def first(start, end, predicate):
        return next((i for i in range(start, end) if predicate(rows[i])), None)

    def flying(row):
        return row['navigation'] == 'journey'

    start = first(0, len(rows), flying)
    if start is None:
        raise ValueError('no recorded approach')
    stop = first(start, len(rows), lambda row: not flying(row))
    if stop is None:
        raise ValueError('incomplete approach')
    # Include the hold in case the first fine pages only arrive after walking starts.
    end = first(stop, len(rows), flying) or len(rows)
    near = first(start, end, lambda row: math.dist(row['position'], target) <= .25)
    if near is None:
        raise ValueError('first flight did not reach the surveyed pose')

    def match(row, flag):
        stream = row['terrain'].get('surfaceStream', {})
        return (all(stream.get(k) == page[k] for k in identity)
                and (flag is None or stream.get(flag)))

    def timing(index):
        if index is None:
            return None
        row = rows[index]
        return dict(frame=row['frameNumber'], filmMs=row['timeMs'],
                    sinceArrivalMs=row['timeMs'] - rows[near]['timeMs'])

    events = {'arrival': timing(near)}
    for name, flag in [('placement', None), ('renderResident', 'renderResident'),
                       ('smallResident', 'smallResident')]:
        events[name] = timing(first(start, end, lambda row: match(row, flag)))
    return dict(system=survey['system'], body=survey['body'],
                **{k: page[k] for k in identity}, events=events)


def report(root):
    film, = root.glob('revisit-*.mp4')
    video, = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=nb_frames,avg_frame_rate', '-of', 'json', film
    ]))['streams']
    with film.with_suffix('.jsonl').open() as stream:
        check_timeline(stream, int(video['nb_frames']), Fraction(video['avg_frame_rate']))
        stream.seek(0)
        rows = list(map(json.loads, stream))
    with (root / 'checks.jsonl').open() as stream:
        survey = next((r['survey'] for r in map(json.loads, stream)
                       if r['step'] == 'Inspect contact' and r['passed']), None)
    if survey is None:
        raise ValueError('no verified first contact')
    return arrival(rows, survey)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(json.dumps(report(parser.parse_args().directory), indent=2))
