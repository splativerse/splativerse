"""Resolve a graph selection using trusted host adapters and executable schemas."""
import argparse
import json
import os
from pathlib import Path
import subprocess

APP = Path(__file__).resolve().parents[1]


def selection(name, parts):
    # Profiles select capabilities. Only the host maps them to programs.
    bundled = {p.stem: p for p in (APP / 'profiles').glob('*.json')}
    path = bundled.get(name, Path(name))
    profile = json.loads(path.read_text(encoding='utf-8'))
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
        return [parts / 'latentverse/build/scene']
    if graph != 'bodies.atlas':
        raise ValueError(f'unknown graph provider {graph}')
    # With no selectors the atlas executable would install every extension.
    if not modules:
        raise ValueError('select at least one atlas module or use the local profile')
    command = [parts / 'bodies/build/bin/atlas']
    for module in modules:
        provider, _, name = module.partition('.')
        if provider != 'bodies' or not name:
            raise ValueError(f'{graph} cannot install {module}')
        command.extend(['--with', name])
    return command


def query(parts, argv):
    parser = argparse.ArgumentParser(prog='splat graph', description='Inspect a graph without starting a UI.',
                                     allow_abbrev=False)
    parser.add_argument('--profile', default='local', help='local, planet, atlas or a profile JSON file')
    parser.add_argument('--world', type=Path, help='read instances from this JSON Lines file')
    parser.add_argument('--with-ray', action='store_true', help='include forms from the configured Ray build')
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--schema', action='store_true', help='export the registered vocabulary')
    action.add_argument('--path', metavar='ID', help='show placement and typed references')
    action.add_argument('--resolve', metavar='ID', help='resolve an authored scene or generator')
    action.add_argument('--inspect', metavar='ID.PROPERTY', help='explain a property')
    action.add_argument('--browse', metavar='ID', help='show the atlas frame and its children and siblings')
    action.add_argument('--near', nargs=4, metavar=('KIND', 'X', 'Y', 'Z'), help='find the nearest placed atlas frame')
    # Older argparse versions treat a negative CELL:METRES as a switch.
    # Prefix negative axis tokens only while parsing this fixed-arity option.
    argv = list(argv)
    if '--near' in argv:
        start = argv.index('--near') + 2
        for i in range(start, min(start + 3, len(argv))):
            if argv[i].startswith('-') and argv[i][1:2].isdigit():
                argv[i] = ' ' + argv[i]
    args = parser.parse_args(argv)
    if args.near:
        args.near = [value.strip() for value in args.near]
    if args.schema and args.world:
        parser.error('--schema reads registrations only, omit --world')
    command = selection(args.profile, parts)
    browsing = args.browse is not None or args.near is not None
    if browsing and (command[0].name != 'atlas' or args.with_ray):
        parser.error('browse and near require an atlas provider without --with-ray')
    if args.with_ray:
        ray = os.environ.get('RAY', parts / 'ray/build/ray')
        forms = subprocess.run([ray, '--forms'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        if forms.returncode:
            return forms.returncode
        command.extend(['--register', 'ray', forms.stdout])
    if args.schema:
        return subprocess.call([*command, '--schema'], stdin=subprocess.DEVNULL)
    world = args.world or (parts / 'bodies/atlas/example.jsonl' if args.profile == 'atlas'
                           else APP / 'worlds/showcase.jsonl')
    with world.open('rb') as source:
        if browsing:
            options = ['--browse', args.browse] if args.near is None else ['--near', *args.near]
            return subprocess.call([*command, *options], stdin=source)
        for key in ('path', 'resolve', 'inspect'):
            value = getattr(args, key)
            if value is not None:
                return subprocess.call([*command, '--' + key, value], stdin=source)
