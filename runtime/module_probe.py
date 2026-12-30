"""Bounded headless queries for graph executables selected by the host."""
from contextlib import nullcontext, suppress
import json
import math
import os
import selectors
import signal
import subprocess
import time

from .profiles import APP


def _capture(proc, deadline, limit):
    # Drain both pipes under one budget, including diagnostics on success.
    stdout, stderr = bytearray(), bytearray()
    remaining = limit
    with selectors.DefaultSelector() as streams:
        streams.register(proc.stdout, selectors.EVENT_READ, stdout)
        streams.register(proc.stderr, selectors.EVENT_READ, stderr)
        while streams.get_map():
            seconds = deadline - time.monotonic()
            if seconds <= 0:
                raise TimeoutError
            for key, _ in streams.select(seconds):
                chunk = os.read(key.fd, min(65536, remaining + 1))
                if not chunk:
                    streams.unregister(key.fd)
                    continue
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError(f'probe output exceeded {limit} bytes')
                if key.data is stdout:
                    stdout.extend(chunk)
                else:
                    stderr.extend(chunk[:256 - len(stderr)])
    # A provider can close the pipes and keep running.
    if proc.wait(timeout=deadline - time.monotonic()):
        detail = ' '.join(stderr.decode('utf-8', 'replace').split())
        raise ValueError(f'probe exited with status {proc.returncode}' + (f' ({detail})' if detail else ''))
    return stdout


def _finite_number(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError('non-finite number')
    return value


def run_json(command, *, source=None, timeout=5, limit=4194304, expect=dict):
    """Run trusted argv once. Bound elapsed seconds and combined output bytes."""
    if not command or isinstance(command, (str, bytes)):
        raise ValueError('expected probe argument list')
    if not math.isfinite(timeout) or timeout <= 0 or not isinstance(limit, int) or limit <= 0:
        raise ValueError('expected positive probe timeout and byte limit')
    deadline = time.monotonic() + timeout
    try:
        input_file = source.open('rb') if source is not None else nullcontext(subprocess.DEVNULL)
        with input_file as stdin, subprocess.Popen(
                command, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                start_new_session=True) as proc:
            try:
                output = _capture(proc, deadline, limit)
            finally:
                # Kill the private group before Popen waits, even if only
                # a descendant still holds a pipe open.
                if proc.returncode is None:
                    with suppress(ProcessLookupError):
                        os.killpg(proc.pid, signal.SIGKILL)
    except (TimeoutError, subprocess.TimeoutExpired) as error:
        raise ValueError(f'probe timed out after {timeout} seconds') from error
    except OSError as error:
        raise ValueError(f'cannot run probe: {error}') from error
    try:
        result = json.loads(output.decode('utf-8'), parse_constant=_finite_number, parse_float=_finite_number)
    except (ValueError, RecursionError) as error:
        raise ValueError('probe returned invalid JSON') from error
    if not isinstance(result, expect):
        raise ValueError('expected a JSON object from probe' if expect is dict else
                         'expected a JSON array from probe')
    return result


def check_scene(command) -> dict:
    """Verify one authored scene lookup, without loading the asset in Ray."""
    result = run_json([*command, '--resolve', 'cornell'], source=APP / 'worlds/showcase.jsonl')
    source = result.get('source')
    expected = dict(format='latentverse.observation/1', id='cornell', kind='scene', parent='world',
                    property='asset', origin='stated', value='showcase/cornell')
    if not isinstance(source, dict) or any(source.get(k) != v for k, v in expected.items()):
        raise ValueError('expected the stated Cornell scene asset showcase/cornell')
    path = result.get('path')
    if not isinstance(path, list) or len(path) != 2 or not all(isinstance(n, dict) for n in path) or (
            [(n.get('id'), n.get('kind')) for n in path] != [('world', 'frame'), ('cornell', 'scene')]):
        raise ValueError('expected Cornell scene under the world frame')
    return dict(id=source['id'], asset=source['value'], origin=source['origin'], format=source['format'])


def check_atlas(command) -> dict:
    """Exercise the common atlas root independently of selected extensions."""
    result = run_json([*command, '--browse', 'world'])
    focus = result.get('focus')
    if (not isinstance(focus, dict) or focus.get('id') != 'world' or focus.get('kind') != 'frame'
            or result.get('childrenCount') != 0 or result.get('children') != []):
        raise ValueError('expected an empty atlas world frame')
    return dict(id='world', children=0)


def check_sample(command, providers) -> dict:
    """Check contracts at one authored point. Keep unavailable values distinct from zeros."""
    result = run_json([*command, 'gallery', '0', '0', '0', '0', '0', 'satellite'],
                      source=APP / 'worlds/anchored.jsonl')
    targets = result.get('targets')
    if (result.get('frame') != 'gallery' or result.get('radius') != 0
            or not isinstance(targets, list) or len(targets) != 1
            or not isinstance(targets[0], dict) or targets[0].get('id') != 'satellite'):
        raise ValueError('expected gallery point on satellite')
    readings = {}
    for offer in providers:
        name = offer['name']
        item = targets[0].get(name)
        if not isinstance(item, dict) or item.get('provider') != name:
            raise ValueError(f'{name} missing from point response')
        for key in ('unit', 'revision'):
            if item.get(key) != offer[key]:
                raise ValueError(f'{name} returned a different {key} than advertised')
        status = item.get('status')
        if status not in ('available', 'missing', 'inapplicable', 'unknown', 'unsupported'):
            raise ValueError(f'{name} returned invalid observation status')
        if 'value' not in item or (status == 'available') != (item['value'] is not None):
            raise ValueError(f'{name} observation value disagrees with status')
        readings[name] = dict(status=status, value=item['value'], reason=item.get('none'))
    for name, expected in [('bodies.height', 100), ('bodies.sea-covered', 0)]:
        if name in readings:
            value = readings[name]['value']
            if type(value) not in (float, int) or not math.isclose(value, expected, abs_tol=1e-6):
                raise ValueError(f'{name} expected {expected} at gallery')
    return dict(id='gallery', target='satellite', readings=readings)
