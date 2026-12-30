"""Resolve a graph selection using trusted host adapters and executable schemas."""
import argparse
import hashlib
import math
import json
import os
from pathlib import Path
import subprocess

from .installations import atlas_world, executable
from .profile_pin import fingerprint, require_pin

APP = Path(__file__).resolve().parents[1]


def selection(name, parts):
    return resolve_profile(name, parts)[1]


def resolve_profile(name, parts):
    """Read the profile once and return its declarations and trusted command."""
    profile, command, _ = load_selection(name, parts)
    return profile, command


def read_profile(name):
    bundled = {p.stem: p for p in (APP / 'profiles').glob('*.json')}
    path = bundled.get(name, Path(name))
    return json.loads(path.read_text(encoding='utf-8'))


def load_selection(name, parts):
    document = read_profile(name)
    if isinstance(document, dict) and document.get('format') == 'splat.profile/1':
        current = document.get('current')
        if not isinstance(current, dict) or not isinstance(current.get('pin'), dict):
            raise ValueError('invalid pinned profile')
        profile, pin = current.get('selection'), current['pin']
    else:
        profile, pin = document, None
    command = command_for(profile, parts)
    if pin is not None:
        # Schema and fixture probes do not consume the user's world file.
        require_pin({k: v for k, v in pin.items() if k != 'worldSha256'},
                    fingerprint(command, graph=profile['graph']))
    return profile, command, pin


def command_for(profile, parts):
    # Profiles select capabilities. Only the trusted host maps IDs to programs.
    if not isinstance(profile, dict) or set(profile) != {'graph', 'modules'}:
        raise ValueError('a profile needs exactly graph and modules')
    graph, modules = profile['graph'], profile['modules']
    if not isinstance(modules, list) or not all(isinstance(m, str) for m in modules):
        raise ValueError('modules must be a list of names')
    if len(set(modules)) != len(modules):
        raise ValueError('duplicate module in profile')
    if graph == 'latentverse.scene':
        if modules:
            raise ValueError(f'{graph} cannot install {modules[0]}')
        return [executable(parts, graph)]
    if graph not in ('bodies.atlas', 'bodies.sample'):
        raise ValueError(f'unknown graph provider {graph}')
    # With no selectors the atlas executable would install every extension.
    if graph == 'bodies.atlas' and not modules:
        raise ValueError('select at least one atlas module or use the local profile')
    command = [executable(parts, graph)]
    for module in modules:
        provider, _, name = module.partition('.')
        if provider != 'bodies' or not name:
            raise ValueError(f'{graph} cannot install {module}')
        if graph == 'bodies.sample':
            command.append('--with=' + name)
        else:
            command.extend(['--with', name])
    return command


def paired_sample(command, source, frame, point, target, options):
    """Ask one resolver at two scales, keeping the complete observations separate."""
    x, y, z, seconds, radius = point
    if not math.isfinite(float(radius)) or float(radius) <= 0:
        raise ValueError('--include-point needs a positive survey radius')
    revision = options['revision']
    if options['reality'] is not None and revision is None:
        revision = hashlib.sha256(source).hexdigest()
    if revision is not None and options['reality'] is None:
        raise ValueError('--revision requires --reality')

    def sample(width, resolution):
        args = [*command, frame, x, y, z, seconds, width]
        if options['reality'] is not None:
            args.extend(['--reality=' + options['reality'], '--revision=' + revision])
        if resolution is not None:
            args.append('--resolution=' + resolution)
        proc = subprocess.run([*args, target], input=source, stdout=subprocess.PIPE)
        if proc.returncode:
            raise SystemExit(proc.returncode)
        result = json.loads(proc.stdout)
        expected = dict(frame=frame, metres=list(map(float, (x, y, z))), seconds=float(seconds),
                        radius=float(width), reality=options['reality'], revision=revision,
                        resolutionM=float(resolution) if resolution is not None else None)
        if any(result[key] != value for key, value in expected.items()) or (
                [row['id'] for row in result['targets']] != [target]):
            raise ValueError('sampler returned a different request identity or footprint')
        return result

    centre = sample('0', None)
    region = sample(radius, options['resolution'])
    if any(centre.get(key) != region.get(key) for key in ('parent', 'anchor', 'asset', 'generator')):
        raise ValueError('sampler returned different frame origins')
    return dict(point=centre, region=region)


def query(parts, argv):
    parser = argparse.ArgumentParser(prog='splat graph', description='Inspect a graph without starting a UI.',
                                     allow_abbrev=False)
    parser.add_argument('--profile', default='local', help='local, planet, atlas, region or a profile JSON file')
    parser.add_argument('--world', type=Path, help='read instances from this JSON Lines file')
    parser.add_argument('--with-ray', action='store_true', help='include forms from the configured Ray build')
    parser.add_argument('--include-point', action='store_true', help='pair a positive-radius sample with its centre')
    parser.add_argument('--resolution', help='requested sample spacing in metres')
    parser.add_argument('--reality', help='sample reality identifier')
    parser.add_argument('--revision', help='sample world revision')
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--schema', action='store_true', help='export the registered vocabulary')
    action.add_argument('--path', metavar='ID', help='show placement and typed references')
    action.add_argument('--resolve', metavar='ID', help='resolve an authored scene or generator')
    action.add_argument('--inspect', metavar='ID.PROPERTY', help='explain a property')
    action.add_argument('--browse', metavar='ID', help='show the atlas frame and its children and siblings')
    action.add_argument('--near', nargs=4, metavar=('KIND', 'X', 'Y', 'Z'), help='find the nearest placed atlas frame')
    action.add_argument('--sample', nargs=7, metavar=('FRAME', 'X', 'Y', 'Z', 'SECONDS', 'RADIUS', 'TARGET'),
                        help='query registered observations in a world frame, with distances in metres')
    # Older argparse versions treat a negative CELL:METRES as a switch.
    # Prefix negative axis tokens only while parsing this fixed-arity option.
    argv = list(argv)
    if '--near' in argv:
        start = argv.index('--near') + 2
        for i in range(start, min(start + 3, len(argv))):
            if argv[i].startswith('-') and argv[i][1:2].isdigit():
                argv[i] = ' ' + argv[i]
    args = parser.parse_args(argv)
    if args.include_point and not args.sample:
        parser.error('--include-point requires --sample')
    if args.near:
        args.near = [value.strip() for value in args.near]
    if args.schema and args.world:
        parser.error('--schema reads registrations only, omit --world')
    profile, command, pin = load_selection(args.profile, parts)
    sampling = profile['graph'] == 'bodies.sample'
    pinned_source = None
    if pin and 'worldSha256' in pin and not args.schema:
        if not args.world:
            parser.error('this profile requires its pinned --world file')
        # Verify the exact bytes sent to the graph even if the file is replaced.
        pinned_source = args.world.read_bytes()
        if hashlib.sha256(pinned_source).hexdigest() != pin['worldSha256']:
            raise ValueError('pinned worldSha256 changed')
    if sampling and not args.schema and not args.world:
        parser.error('the sample provider needs --world for instance queries')
    options = {k: getattr(args, k) for k in ('resolution', 'reality', 'revision')}
    if args.sample:
        if not sampling or args.with_ray:
            parser.error('--sample needs a bodies.sample profile without --with-ray')
        frame, *point, target = args.sample
        if not frame or not target or frame.startswith('--') or target.startswith('--'):
            parser.error('expected a sample frame and target ID')
        if args.include_point:
            source = pinned_source if pinned_source is not None else args.world.read_bytes()
            pair = paired_sample(command, source, frame, point, target, options)
            print(json.dumps(pair, separators=(',', ':')))
            return 0
        command.extend([frame, *point])
        command.extend(f'--{k}={v}' for k, v in options.items() if v is not None)
        return run_world([*command, target], args.world, pinned_source)
    if any(v is not None for v in options.values()):
        parser.error('--resolution, --reality and --revision require --sample')
    browsing = args.browse is not None or args.near is not None
    if browsing and (profile['graph'] != 'bodies.atlas' or args.with_ray):
        parser.error('browse and near require an atlas provider without --with-ray')
    if args.with_ray:
        ray = os.environ.get('RAY', parts / 'ray/build/ray')
        forms = subprocess.run([ray, '--forms'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        if forms.returncode:
            return forms.returncode
        command.extend(['--register', 'ray', forms.stdout])
    if args.schema:
        return subprocess.call([*command, '--schema'], stdin=subprocess.DEVNULL)
    world = args.world or (atlas_world(parts) if args.profile == 'atlas'
                           else APP / 'worlds/showcase.jsonl')
    if browsing:
        options = ['--browse', args.browse] if args.near is None else ['--near', *args.near]
        return run_world([*command, *options], world, pinned_source)
    for key in ('path', 'resolve', 'inspect'):
        value = getattr(args, key)
        if value is not None:
            return run_world([*command, '--' + key, value], world, pinned_source)


def run_world(command, world, pinned_source):
    if pinned_source is not None:
        return subprocess.run(command, input=pinned_source).returncode
    with world.open('rb') as source:
        return subprocess.call(command, stdin=source)
