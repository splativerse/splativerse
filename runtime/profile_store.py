"""Publish managed local profiles without overwriting unrelated files."""
import fcntl
import json
import os
from pathlib import Path
import secrets
import stat


def _encode(document):
    if not isinstance(document, dict) or document.get('format') != 'splat.profile/1':
        raise ValueError('expected a managed splat.profile/1 document')
    try:
        return json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + '\n'
    except (TypeError, RecursionError) as error:
        raise ValueError('profile cannot be serialized as JSON') from error


def _check_current(directory, name, expected):
    # Never follow a link or block on a FIFO supplied as the update target.
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError('expected a regular profile file')
    with os.fdopen(fd, encoding='utf-8') as current:
        try:
            document = json.load(current)
        except RecursionError as error:
            raise ValueError('profile JSON is too deeply nested') from error
    # Compare JSON independent of formatting, preserving e.g. true versus 1.
    if _encode(document) != _encode(expected):
        raise ValueError('profile changed since it was read')


def write_profile(path: Path, document: dict, *, expected: dict | None = None) -> None:
    """Create a new profile, or replace the managed snapshot the caller read."""
    data = _encode(document)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        # Lock a stable inode across the check and rename, even when another
        # invocation opened the old profile before this one published.
        fcntl.flock(directory, fcntl.LOCK_EX)
        if expected is not None:
            _check_current(directory, path.name, expected)
        staged = '.splat-' + secrets.token_hex(16)
        fd = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as output:
                output.write(data)
                output.flush()
                os.fsync(fd)
            if expected is None:
                # link fails atomically on every existing entry, even a dangling link.
                os.link(staged, path.name, src_dir_fd=directory, dst_dir_fd=directory)
            else:
                os.replace(staged, path.name, src_dir_fd=directory, dst_dir_fd=directory)
                staged = None
        finally:
            if staged is not None:
                os.unlink(staged, dir_fd=directory)
    finally:
        os.close(directory)
