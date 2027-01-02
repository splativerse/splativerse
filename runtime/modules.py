"""Inspect graph registrations and manage isolated profiles without launching Ray."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .module_probe import check_atlas, check_sample, check_scene, run_json
from .profiles import resolve_profile
from .registration_checks import issues


def registrations(profile, schema):
    """Keep selection, extension contracts and observations distinct.

    The v1 export reports the graph as a whole. In particular, names with
    matching suffixes do not establish which extension supplies an observation.
    """
    graph = profile['graph']
    yield dict(id=graph, role='graph', revision=schema['version'],
               capabilities=dict(kinds=schema['kinds'], forms=schema['capabilities'],
                                 properties=len(schema['properties']),
                                 extensions=len(schema['extensions']),
                                 providers=len(schema['providers'])),
               selectors=profile['modules'])
    selected = set(profile['modules'])
    extensions = {row['name'] for row in schema['extensions']}
    for name in profile['modules']:
        if name not in extensions:
            yield dict(id=name, role='selector', revision=None)
    for row in schema['extensions']:
        yield dict(id=row['name'], role='extension', selected=row['name'] in selected,
                   revision=None, requires=row['requires'])
    for row in schema['providers']:
        fields = ('kinds', 'unit', 'footprints', 'acceptsResolution', 'method')
        yield dict(id=row['name'], role='provider', revision=row['revision'] or None,
                   capabilities={k: row[k] for k in fields})


def inspect_profile(parts, args):
    profile, command = resolve_profile(args.profile, parts)
    return inspect_selection(profile, command, args.action, args.id)


def inspect_selection(profile, command, action, subject=None):
    schema = run_json([*command, '--schema'])
    problems = issues(schema)
    if problems:
        raise ValueError('invalid registration: ' + ' / '.join(problems[:5]))
    expected = profile['graph'].split('.')[1]
    if schema['module'] != expected:
        raise ValueError(f"expected {expected} schema, received {schema['module']}")
    graph = profile['graph']
    rows = list(registrations(profile, schema))
    if subject:
        rows = [r for r in rows if r['id'] == subject]
        if action == 'capabilities':
            # The schema names the owner of each offer explicitly. It can
            # share an extension's ID without supplying an observation.
            for offer in schema['capabilities']:
                if offer['provider'] == subject:
                    rows = [r for r in rows if r['role'] in ('graph', 'provider')]
                    rows.append(dict(id=subject, role='capability', revision=None,
                                     capabilities=dict(forms=offer['forms'])))
        if not rows:
            raise ValueError(f'{subject} is not selected or registered in {graph}')
    result = dict(graph=graph, root=schema['root'], executable=str(command[0]), schema=schema['format'],
                  revision=schema['version'], registration='passed', items=rows,
                  observation='untested', active=None)
    if action in ('test', 'verify'):
        subjects = [r for r in schema['providers'] if subject in (None, graph, r['name'])]
        if subject not in (None, graph) and not subjects:
            raise ValueError(f'no observation fixture for {subject} in {graph}')
        if graph == 'latentverse.scene':
            evidence = check_scene(command)
        elif graph == 'bodies.atlas':
            evidence = check_atlas(command)
        else:
            evidence = check_sample(command, subjects)
        result.update(evidence=evidence, observation='passed')
    return result


def requirement(row):
    key = '.'.join(filter(None, (row['kind'], row['name'])))
    fields = ', '.join(row.get('fields', []))
    return ' '.join(filter(None, (row['type'], key, row['unit'], fields)))


def describe(row):
    role = row['role']
    caps = row.get('capabilities')
    if role == 'graph':
        count = caps['extensions']
        return (f"{len(caps['kinds'])} kinds, {caps['properties']} properties, "
                f"{count} extension{'s' if count != 1 else ''}, {caps['providers']} providers")
    if role == 'extension':
        return f"{len(row['requires'])} requirements"
    if role == 'selector':
        return 'requested by profile'
    if role == 'capability':
        count = len(caps['forms'])
        return f"{count} declared form{'s' if count != 1 else ''}"
    flags = [', '.join(caps['kinds']), caps['unit']]
    if caps['footprints']:
        flags.append('footprints')
    if caps['acceptsResolution']:
        flags.append('resolution')
    return ' · '.join(filter(None, flags))


def show(report, args):
    print(f"{args.profile} · registration passed · fixture {report['observation']}")
    if 'evidence' in report:
        evidence = report['evidence']
        if 'readings' in evidence:
            counts = Counter(v['status'] for v in evidence['readings'].values())
            print('  gallery → satellite · ' + ', '.join(f'{n} {s}' for s, n in counts.items()))
        elif 'asset' in evidence:
            print(f"  {evidence['id']} → {evidence['asset']}")
        else:
            print('  empty atlas → world')
    if args.verbose:
        print(f"  {report['executable']} · {report['schema']}")
    for row in report['items']:
        role = row['role']
        if not args.id and not args.verbose and role in ('provider', 'extension') and not row.get('selected'):
            continue
        rev = f" r{row['revision']}" if row['revision'] is not None else ''
        print(f"{row['id']}{rev} · {role} · {describe(row)}")
        sample = report.get('evidence', {}).get('readings', {}).get(row['id'])
        if sample:
            detail = sample['value'] if sample['status'] == 'available' else sample['reason']
            print(f"  {sample['status']} · {detail}")
        if args.action == 'dependencies' or args.verbose > 1:
            if role == 'extension':
                for need, count in Counter(map(requirement, row['requires'])).items():
                    print('  ' + need + (f' ×{count}' if count > 1 else ''))
            elif role == 'graph':
                print('  selected: ' + (', '.join(row['selectors']) or 'graph only'))
            else:
                print('  dependencies not reported for this entry')
        if args.action == 'capabilities' or args.verbose > 1:
            caps = row.get('capabilities')
            if role == 'graph':
                print('  kinds: ' + ', '.join(caps['kinds']))
            if role in ('graph', 'capability'):
                for form in caps['forms']:
                    print('  ' + json.dumps(form, ensure_ascii=False))
            elif role == 'provider':
                print('  ' + caps['method'])
            else:
                print('  outputs not attributed to this entry by the schema')


def show_change(report, args):
    action = 'Preview' if report['dryRun'] else 'Saved'
    print(f"{action} · {report['target']} · {report['graph']} r{report['revision']}")
    print('  selectors: ' + (', '.join(report['modules']) or 'graph only'))
    print(f"  registrations: +{len(report['added'])} -{len(report['removed'])}")
    if args.verbose:
        for label in ('added', 'removed'):
            for entry in report[label]:
                print(f'  {label} {entry}')


def inspect_modules(parts, argv):
    parser = argparse.ArgumentParser(
        prog='splat module', description=__doc__, allow_abbrev=False,
        epilog='Use -v to list extensions and providers. Verification covers registration '
               'and available fixtures only. Session activity is unknown.')
    changes = ('pin', 'enable', 'disable', 'update', 'rollback')
    parser.add_argument('action', choices=changes + ('list', 'info', 'capabilities', 'dependencies',
                                           'check', 'test', 'verify'))
    parser.add_argument('id', metavar='ID', nargs='?', help='exact ID from list -v')
    parser.add_argument('--profile', default='local', help='bundled name or JSON profile')
    parser.add_argument('--output', type=Path, help='new isolated profile file for pin')
    parser.add_argument('--world', type=Path, help='pin or check this JSONL world during a change')
    parser.add_argument('--dry-run', action='store_true', help='verify a proposed change without writing')
    parser.add_argument('--all', action='store_true', help='verify the selected profile')
    parser.add_argument('--json', action='store_true', help='versioned report including all selected entries')
    parser.add_argument('-v', '--verbose', action='count', default=0)
    args = parser.parse_intermixed_args(argv)
    changing = args.action in changes
    if bool(args.output) != (args.action == 'pin'):
        parser.error('use pin --output FILE to create a profile')
    if not changing and (args.dry_run or args.world):
        parser.error('--dry-run and --world require a profile change')
    if args.action in ('list', 'verify', 'pin', 'rollback'):
        if args.id:
            parser.error(f'{args.action} takes no ID')
    elif not args.id:
        parser.error(f'{args.action} requires an ID')
    if args.all != (args.action == 'verify'):
        parser.error('use verify --all to check the selected profile')
    report = dict(format='splat.module/1', profile=args.profile, action=args.action)
    try:
        if changing:
            from .lifecycle import change
            report.update(change(parts, args, inspect_selection))
        else:
            report.update(inspect_profile(parts, args))
    except (OSError, ValueError) as error:
        if not args.json:
            print(f'splat module: {error}', file=sys.stderr)
            return 1
        report['error'] = str(error)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, separators=(',', ':')))
    elif changing:
        show_change(report, args)
    else:
        show(report, args)
    return int('error' in report)
