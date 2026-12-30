"""Stage graph changes in a separate, verified profile for the next launch."""
from pathlib import Path

from .module_probe import run_json
from .profile_pin import fingerprint, require_pin
from .profile_store import write_profile
from .profiles import command_for, read_profile


def _state(document, key):
    if not isinstance(document, dict) or document.get('format') != 'splat.profile/1':
        raise ValueError('use module pin --output FILE to create an isolated profile first')
    state = document.get(key)
    if (not isinstance(state, dict) or not isinstance(state.get('pin'), dict)
            or not isinstance(state.get('registrations'), list)
            or not all(isinstance(r, str) for r in state['registrations'])):
        raise ValueError(f'no {key} pinned selection')
    return state


def _verify(profile, parts, world, inspect_selection, expected=None):
    graph = profile['graph']
    command = command_for(profile, parts)
    pin = fingerprint(command, graph=graph, world=world)
    if expected is not None:
        require_pin(expected, pin)
    report = inspect_selection(profile, command, 'verify')
    if world:
        root = report['root']
        path = run_json([*command, '--path', root['id']], source=world, expect=list)
        if (len(path) != 1 or not isinstance(path[0], dict)
                or any(path[0].get(k) != root[k] for k in ('id', 'kind'))):
            raise ValueError('world does not resolve to the selected graph root')
    require_pin(pin, fingerprint(command, graph=graph, world=world))
    # Store just enough to compare the next selection without starting an old executable.
    names = sorted({r['id'] for r in report['items'] if r['role'] in ('extension', 'provider')})
    return dict(selection=profile, pin=pin, revision=report['revision'], registrations=names)


def change(parts, args, inspect_selection):
    """Only a trusted installation supplies commands, including during rollback."""
    original = read_profile(args.profile)
    previous = expected = None
    target = Path(args.profile)
    if args.action == 'pin':
        target = args.output
        if target.exists() or target.is_symlink():
            raise ValueError(f'output already exists: {target}')
        if isinstance(original, dict) and 'format' in original:
            raise ValueError('pin a source profile, or copy the managed profile directly')
        profile = original
        original = None
    else:
        previous = _state(original, 'current')
        prior = previous.get('selection')
        command = command_for(prior, parts)
        pin = previous['pin']
        if args.action == 'rollback':
            restore = _state(original, 'previous')
            profile, expected = restore.get('selection'), restore['pin']
        elif args.action == 'update':
            if args.id != prior['graph']:
                raise ValueError('update takes the selected graph ID')
            # A new trusted installation may change binaries, never the world or selectors.
            profile = prior
        else:
            require_pin(pin, fingerprint(command, graph=prior['graph'], world=args.world))
            selected = list(prior['modules'])
            if args.action == 'enable':
                if args.id in selected:
                    raise ValueError(f'already enabled: {args.id}')
                selected.append(args.id)
            else:
                if args.id not in selected:
                    raise ValueError(f'not a selected module: {args.id}')
                selected.remove(args.id)
            profile = dict(graph=prior['graph'], modules=selected)

    if not isinstance(profile, dict) or 'graph' not in profile:
        raise ValueError('expected a graph selection')
    current = _verify(profile, parts, args.world, inspect_selection, expected)
    if args.action == 'update':
        # Only binaries can change when accepting a new installation.
        binaries = {'executableSha256', 'terrainProbeSha256'}
        if any(pin.get(k) != current['pin'].get(k)
               for k in (pin.keys() | current['pin'].keys()) - binaries):
            raise ValueError('update cannot change the pinned world or selectors')
    if current == previous:
        raise ValueError('selection and pinned inputs are unchanged')
    before = set(previous['registrations']) if previous else set()
    after = set(current['registrations'])
    result = dict(target=str(target), dryRun=args.dry_run, graph=profile['graph'],
                  modules=profile['modules'], revision=current['revision'],
                  added=sorted(after - before), removed=sorted(before - after),
                  worldPinned=args.world is not None, registration='passed', observation='passed')
    if not args.dry_run:
        write_profile(target, dict(format='splat.profile/1', current=current, previous=previous),
                      expected=original)
    return result
