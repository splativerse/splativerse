"""Application-owned registry. Invoke with python3 -I, one request per process."""
import json
import os
from pathlib import Path
import sys
import tempfile

# Neither the command-file directory nor the report directory is an import root.
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import terrain
import site_report
import terrain_status
import wind_fetch


TOOLS = {
    "cache": (terrain.inspect, "Inspect, configure or prune the online terrain cache.",
              "cache status|verify|prune|config|get KEY|set KEY VALUE ...|unset KEY|reset [KEY]"),
    "terrain-status": (terrain_status.run, "Show the last terrain selection and background cache progress.", "terrain-status"),
    "site-report": (site_report.run, "Export the last inspected site at its recorded time as HTML and JSON.", "site-report"),
    "wind-fetch": (wind_fetch.run, "Estimate waves at the current shoreline, optionally at two speeds.",
                   "wind-fetch SPEED TOWARD [SECOND_SPEED]"),
}
REQUEST_LIMIT = 128 * 1024
REPLY_LIMIT = 64 * 1024


def execute(payload):
    if len(payload) > REQUEST_LIMIT:
        raise ValueError("Diagnostic request exceeds 128 KiB.")
    request = json.loads(payload)
    if not isinstance(request, dict) or set(request) != {"name", "args", "session"}:
        raise ValueError("Expected a tool name, arguments and session snapshot.")
    name, args, session = request["name"], request["args"], request["session"]
    if not isinstance(name, str) or name not in TOOLS:
        raise ValueError("Unknown diagnostic. Use tool to list installed operations.")
    if (not isinstance(args, list) or len(args) > 32
            or any(not isinstance(v, str) or "\0" in v for v in args)
            or sum(len(v.encode()) for v in args) > 4096 or not isinstance(session, dict)):
        raise ValueError("Invalid diagnostic arguments or session.")

    renderer = os.environ.get("SPLATIVERSE_DIAGNOSTIC_RAY")
    ray = Path(renderer) if renderer else None
    root = Path(os.environ["SPLATIVERSE_OUTPUT"]).resolve() / "reports"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink():
        raise ValueError("The report directory cannot be a symbolic link.")
    folder = Path(tempfile.mkdtemp(dir=root, prefix=name + "-"))
    try:
        run, _, _ = TOOLS[name]
        result = run(args, session, folder, ray)
        details = result["details"]
        files = details.get("reports", [])
        if "data" in details:
            files = [*files, details["data"]]
        for item in files:
            path = Path(item)
            if path.parent != folder or path.is_symlink() or not path.is_file():
                raise ValueError("Invalid report location.")
        return result
    finally:
        # Discard only an empty directory, e.g. after invalid inputs.
        try:
            folder.rmdir()
        except OSError:
            pass


def main():
    try:
        if sys.argv[1:] == ["--list"]:
            result = {"tools": [dict(name=k, summary=s, usage=u) for k, (_, s, u) in TOOLS.items()]}
        elif sys.argv[1:] == ["--run"]:
            result = execute(sys.stdin.buffer.read(REQUEST_LIMIT + 1))
        else:
            raise ValueError("Expected --list or --run.")
        message = json.dumps(result, allow_nan=False)
        if len(message) >= REPLY_LIMIT:
            raise ValueError("Diagnostic result exceeds 64 KiB.")
        print(message)
    except (ValueError, OSError, OverflowError, RecursionError, KeyError) as error:
        print(json.dumps({"error": str(error)[:512]}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
