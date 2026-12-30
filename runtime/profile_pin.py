"""Fingerprint host-selected graph inputs. A saved pin never supplies a path."""
import hashlib
import os
from pathlib import Path
import stat


def _digest(path, label):
    digest = hashlib.sha256()
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError(f'{label} must be a regular file')
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(131072), b''):
                digest.update(chunk)
    except OSError as error:
        raise ValueError(f'cannot fingerprint {label} ({error.strerror})') from error
    return digest.hexdigest()


def fingerprint(command: list, *, graph: str, world: Path | None = None) -> dict:
    """Record content and ordered selectors from the host's resolved command."""
    if not command or not isinstance(command[0], Path):
        raise ValueError('expected a resolved graph executable')
    result = dict(graph=graph, argv=[str(arg) for arg in command[1:]],
                  executableSha256=_digest(command[0], 'graph executable'))
    if world is not None:
        result['worldSha256'] = _digest(world, 'world')
    probe = os.environ.get('SPLATIVERSE_TERRAIN_PROBE')
    if graph == 'bodies.sample' and probe:
        result['terrainProbeSha256'] = _digest(Path(probe), 'terrain probe')
    return result


def require_pin(expected: dict, actual: dict) -> None:
    """Compare saved data with a fresh fingerprint, including optional input presence."""
    if not isinstance(expected, dict) or not isinstance(actual, dict):
        raise ValueError('expected a profile pin object')
    for key in sorted(expected.keys() | actual.keys() | {'graph', 'argv', 'executableSha256'}):
        if key not in expected:
            raise ValueError(f'profile pin missing {key}')
        if key not in actual:
            raise ValueError(f'current selection missing pinned {key}')
        if expected[key] != actual[key]:
            raise ValueError(f'pinned {key} changed')
