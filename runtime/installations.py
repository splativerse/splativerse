"""Resolve graph programs, data and Bodies tools from the trusted host configuration."""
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


def _manifest():
    location = os.environ.get('SPLATIVERSE_INSTALLATIONS')
    if location is None:
        return None
    if not location.strip():
        raise ValueError('SPLATIVERSE_INSTALLATIONS needs a manifest path')
    return Path(location).absolute()


def _read(manifest):
    data = json.loads(manifest.read_text(encoding='utf-8'), object_pairs_hook=_unique_keys)
    if (not isinstance(data, dict) or set(data) - {'format', 'graphs', 'bodyTools'}
            or data.get('format') != 'splat.installations/1' or not isinstance(data.get('graphs'), dict)):
        raise ValueError(f'{manifest} needs format splat.installations/1 and a graphs object')
    if 'bodyTools' in data:
        tools = data['bodyTools']
        if not isinstance(tools, dict) or set(tools) - {'heightProvider'} != {'source', 'bin'}:
            raise ValueError('bodyTools needs source and bin and accepts an optional heightProvider')
        for field, value in tools.items():
            if not isinstance(value, str) or not value.strip() or '\0' in value:
                raise ValueError(f'bodyTools {field} needs a path')
    for graph, entry in data['graphs'].items():
        if graph not in _DEFAULTS:
            raise ValueError(f'unknown graph provider {graph}')
        allowed = {'executable', 'world'} if graph == 'bodies.atlas' else {'executable'}
        if not isinstance(entry, dict) or 'executable' not in entry or set(entry) - allowed:
            raise ValueError(f'invalid installation fields for {graph}')
        for field, value in entry.items():
            if not isinstance(value, str) or not value.strip() or '\0' in value:
                raise ValueError(f'{graph} {field} needs a file path')
    return data


def _path(parts, graph, field, default):
    manifest = _manifest()
    if manifest is None:
        return parts / default
    graphs = _read(manifest)['graphs']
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


def body_tools(parts: Path) -> tuple[Path, Path]:
    """Check configured directories only when a caller needs the Bodies tools."""
    manifest = _manifest()
    tools = _read(manifest).get('bodyTools') if manifest is not None else None
    if tools is None:
        return parts / 'bodies', parts / 'bodies/build/bin'
    source, binaries = manifest.parent / tools['source'], manifest.parent / tools['bin']
    for field, path in [('source', source), ('bin', binaries)]:
        if not path.is_dir():
            raise ValueError(f'unavailable bodyTools {field} directory {path}')
    return source, binaries


def height_provider() -> Path | None:
    """Only the trusted installation can add a native library to a Ray session."""
    manifest = _manifest()
    if manifest is None:
        return None
    name = _read(manifest).get('bodyTools', {}).get('heightProvider')
    if name is None:
        return None
    path = manifest.parent / name
    if not path.is_file():
        raise ValueError(f'unavailable bodyTools heightProvider file {path}')
    return path.resolve()
