"""Join recorded surface observations to the renderer log from the same run."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from .clock_metrics import _frame, _stats


def analyse(log, clips):
    frames = defaultdict(lambda: defaultdict(dict))
    for line in log:
        if not line.startswith('frame ') or not _frame(frames, line):
            continue
        words = line.split()
        scene = int(words[words.index('scene-serial') + 1])
        frame = int(words[words.index('recorded-frame') + 1])
        for key in ('field-splats', 'small-splats', 'small-meshes'):
            if key in words:
                frames[scene][frame][key] = int(words[words.index(key) + 1])

    result = {}
    for name, clip in clips:
        homes, counts, seen = [], defaultdict(list), set()
        for line in clip:
            view = json.loads(line)
            page = view.get('terrain', {}).get('surfaceStream')
            if not page:
                continue
            key = view['sceneSerial'], view['lastRecordedFrame']
            if key in seen:
                continue
            seen.add(key)
            if page.get('digest') and (not homes or homes[-1] != page['home']):
                homes.append(page['home'])
            for field in ('pending', 'resident', 'failures', 'omitted', 'limited'):
                if field in page:
                    counts[field].append(page[field])
            times = frames.get(key[0], {}).get(key[1], {})
            if 'gpuMs' in times and 'intervalMs' in times:
                for field in ('gpuMs', 'intervalMs', 'field-splats', 'small-splats', 'small-meshes'):
                    if field in times:
                        counts[field].append(times[field])
        if not counts['gpuMs']:
            raise ValueError(f'No paired surface and renderer samples for {name}. Check the session and RAY_LOG_FRAMES.')
        result[name] = dict(samples=len(seen), paired=len(counts['gpuMs']), homes=homes,
                            metrics={k: _stats(v) for k,v in counts.items()})
    return result


def renderer_lines(path):
    """Preserve event boundaries when the session also recorded structured output."""
    with path.open() as log:
        if path.suffix != '.jsonl':
            yield from log
            return
        for line in log:
            event = json.loads(line)
            if isinstance(event.get('ray'), str):
                yield event['ray']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path, help='Session events (.jsonl) or plain renderer log')
    parser.add_argument('clips', type=Path, nargs='+', help='Camera JSONL files from that session')
    args = parser.parse_args()

    def streams():
        for path in args.clips:
            with path.open() as clip:
                yield str(path), clip

    print(json.dumps(analyse(renderer_lines(args.log), streams()), indent=2))


if __name__ == '__main__':
    main()
