"""Resolve graph programs and data from the trusted host configuration."""
import json
import os
from pathlib import Path


_DEFAULTS = {
    'latentverse.scene': 'latentverse/build/scene',
    'bodies.atlas': 'bodies/build/bin/atlas',
    'bodies.sample': 'bodies/build/bin/sample',
}


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate installation key {key!r}')
        result[key] = value
    return result


def _read(manifest):
    data = json.loads(manifest.read_text(encoding='utf-8'), object_pairs_hook=_unique_keys)
    if (not isinstance(data, dict) or set(data) != {'format', 'graphs'}
            or data['format'] != 'splat.installations/1' or not isinstance(data['graphs'], dict)):
        raise ValueError(f'{manifest} needs format splat.installations/1 and a graphs object')
    for graph, entry in data['graphs'].items():
        if graph not in _DEFAULTS:
            raise ValueError(f'unknown graph provider {graph}')
        allowed = {'executable', 'world'} if graph == 'bodies.atlas' else {'executable'}
        if not isinstance(entry, dict) or 'executable' not in entry or set(entry) - allowed:
            raise ValueError(f'invalid installation fields for {graph}')
        for field, value in entry.items():
            if not isinstance(value, str) or not value.strip() or '\0' in value:
                raise ValueError(f'{graph} {field} needs a file path')
    return data['graphs']


def _path(parts, graph, field, default):
    location = os.environ.get('SPLATIVERSE_INSTALLATIONS')
    if location is None:
        return parts / default
    if not location.strip():
        raise ValueError('SPLATIVERSE_INSTALLATIONS needs a manifest path')
    manifest = Path(location).absolute()
    graphs = _read(manifest)
    if graph not in graphs:
        raise ValueError(f'{graph} is not installed in {manifest}')
    if field not in graphs[graph]:
        raise ValueError(f'{graph} has no installed world in {manifest}, supply --world')
    # Treat the entire value as one filename. Never parse arguments or search PATH.
    path = manifest.parent / graphs[graph][field]
    if not path.is_file() or (field == 'executable' and not os.access(path, os.X_OK)):
        raise ValueError(f'unavailable {graph} {field} file {path}')
    return path


def executable(parts: Path, graph: str) -> Path:
    if not isinstance(graph, str) or graph not in _DEFAULTS:
        raise ValueError(f'unknown graph provider {graph}')
    return _path(parts, graph, 'executable', _DEFAULTS[graph])


def atlas_world(parts: Path) -> Path:
    return _path(parts, 'bodies.atlas', 'world', 'bodies/atlas/example.jsonl')
