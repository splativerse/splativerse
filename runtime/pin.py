"""Read the private orbit home written by Navigator's `pin orbit BODY`.

An explicit system or opening view bypasses the pin. With no override,
a verified pin selects a generated home in place of the kept 190 default.
The session host restores a compatible observer for that home before
opening the orbit. --fresh and --no-session leave home selection intact.
An incompatible profile or explicit module selection uses the kept home.
The launcher never edits the pin or a saved observer.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def settings_folder(explicit):
    """Match ray_line's --settings, Settings::usual and Qt on Linux."""
    selected = explicit or os.environ.get("SPLATIVERSE_SETTINGS")
    if selected:
        return Path(selected)
    config = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    if not config.is_absolute():
        config = Path.home() / ".config"
    return config / "splativerse"


def check_target(generator, seed, body, parts, digest):
    # Only the executable selected by the launcher can be run. Never accept
    # paths or a saved command from a pin.
    program = shutil.which(str(generator))
    if not program:
        raise ValueError("system generator unavailable")
    revision = hashlib.sha256()
    with open(program, "rb") as executable:
        for chunk in iter(lambda: executable.read(131072), b""):
            revision.update(chunk)
    if revision.hexdigest() != digest:
        raise ValueError("system generator changed")

    command = [program, seed]
    for part in ("climate", "places", *parts):
        command.extend(["--with", part])
    # Validate the same catalog as ray_line. Keep the session's seed identity
    # intact by passing the seed, never the temporary diagnostic output.
    with tempfile.TemporaryFile() as catalog:
        try:
            run = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=catalog,
                                 stderr=subprocess.DEVNULL, timeout=5)
        except subprocess.TimeoutExpired:
            raise ValueError("system generator timed out") from None
        if run.returncode or catalog.tell() > 20_000_000:
            raise ValueError("cannot verify the generated system and its parts")
        catalog.seek(0)
        star, targets = [], []
        for line in catalog:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("invalid generator output")
            if row.get("id") == "star" and row.get("kind") == "star":
                star.append(row.get("seed"))
            if row.get("id") == body:
                targets.append(row.get("kind"))
    if star != [int(seed)] or type(star[0]) is not int:
        raise ValueError("generated system identity mismatch")
    if len(targets) != 1 or targets[0] not in ("planet", "moon"):
        raise ValueError(f"no unique planet or moon {body} in generated system {seed}")


def opening(settings, profile, requested, generator):
    """Return (seed, body, optional parts) or explain why the pin was skipped."""
    path = settings_folder(settings) / "startup.json"
    try:
        if path.is_symlink():
            raise ValueError("symbolic link refused")
        if not path.exists():
            return None
        if not path.is_file():
            raise ValueError("expected a regular file")
        with path.open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("oversized file")
        data = json.loads(raw)
        if (not isinstance(data, dict) or type(data.get("version")) is not int
                or data["version"] != 1 or data.get("view") != "orbit"
                or data.keys() - {"version", "profile", "seed", "body", "view", "parts", "generatorSha256"}):
            raise ValueError("invalid or unsupported format")
        if data.get("profile") != profile:
            raise ValueError("graph profile mismatch")
        seed, body = data.get("seed"), data.get("body")
        if (not isinstance(seed, str) or not re.fullmatch(r"0|[1-9][0-9]{0,19}", seed)
                or int(seed) >= 2**64):
            raise ValueError("invalid generated seed")
        if not isinstance(body, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", body):
            raise ValueError("invalid body ID")
        parts = data.get("parts", [])
        if not isinstance(parts, list) or any(
                not isinstance(part, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", part)
                for part in parts):
            raise ValueError("invalid generator parts")
        parts = sorted(set(parts) - {"climate", "places"})
        if requested and sorted(set(requested) - {"climate", "places"}) != parts:
            raise ValueError("explicit --with selection differs")
        check_target(generator, seed, body, parts, data.get("generatorSha256"))
        return seed, body, parts
    except (ValueError, OSError, RecursionError) as error:
        print(f"splat: skipping startup pin ({error}). Using kept system 190.", file=sys.stderr)
        return None
