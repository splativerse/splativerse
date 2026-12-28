"""Run the same engine with a single optional capability withheld for comparison."""
import os
from pathlib import Path


def control_launcher(directory, ray, forms, form, field=None):
    lines = []
    for line in forms.splitlines(keepends=True):
        words = line.split()
        if words[:1] != [form]:
            lines.append(line)
        elif field is not None:
            if field not in words[1:]:
                lines.append(line)
            else:
                lines.append(' '.join(w for w in words if w != field) + '\n')
    stripped = ''.join(lines)
    if stripped == forms:
        raise ValueError(f'Ray lacks the requested capability {form} {field or ""}'.strip())
    path = Path(directory) / 'control-engine'
    # The launcher locates the optional terrain probe beside Ray. Preserve
    # that provider too, so the control changes only the capability contract.
    probe = ray.with_name('wind_fetch')
    if probe.is_file() and os.access(probe, os.X_OK):
        path.with_name(probe.name).symlink_to(probe)
    path.write_text('#!/usr/bin/env python3\nimport os, sys\n'
                    f'if sys.argv[1:] == ["--forms"]:\n    sys.stdout.write({stripped!r})\n    sys.exit()\n'
                    f'ray = {str(ray)!r}\nos.execv(ray, [ray, *sys.argv[1:]])\n')
    path.chmod(0o700)
    return path
