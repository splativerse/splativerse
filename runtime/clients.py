"""Connect UI and observation clients to an existing local session."""
import argparse
from collections import Counter
import json
import os
import socket
import sys

from .installations import body_tools


def attach(parts, args):
    parser = argparse.ArgumentParser(prog="splat attach", description="Open Navigator on a running session.")
    parser.add_argument("socket", help="trusted command endpoint supplied to --socket")
    parser.add_argument("--tell", action="store_true", help="report pane geometry and actions as JSON lines")
    options = parser.parse_args(args)
    navigator = parts / "navigator"
    window = navigator / "build/bin/ray_navigator"
    os.execv(window, [window, *(["--tell"] if options.tell else []), "--socket", options.socket, "--draw", navigator / "figure/navigator.py",
                      "--regions", body_tools(parts)[1] / "regions"])


def observe(args):
    parser = argparse.ArgumentParser(prog="splat observe", description="Inspect a local session without changing its selection.")
    parser.add_argument("socket", help="path supplied to --watch-socket")
    parser.add_argument("action", choices=["now", "events", "frame", "stats"], nargs="?", default="stats")
    options = parser.parse_args(args)
    with socket.socket(socket.AF_UNIX) as link:
        link.settimeout(15)
        link.connect(options.socket)
        with link.makefile("rb") as stream:
            first = stream.readline()
            if not first:
                sys.exit("No session snapshot.")
            now = json.loads(first)["now"]
            if options.action == "stats":
                print(json.dumps({"scope": "loaded system", "source": now["seed"], "at": now["at"],
                                  "running": now["running"], "shown": now["shown"],
                                  "counts": Counter(row["kind"] for row in now["bodies"])}))
            elif options.action == "now":
                print(json.dumps(now))
            elif options.action == "events":
                link.settimeout(None)
                sys.stdout.buffer.write(first)
                sys.stdout.buffer.flush()
                for row in stream:
                    sys.stdout.buffer.write(row)
                    sys.stdout.buffer.flush()
            else:
                link.sendall(b"frame\n")
                for row in stream:
                    event = json.loads(row)
                    if "frameError" in event:
                        sys.exit(event["frameError"])
                    if "frame" in event:
                        print(event["frame"])
                        return
                sys.exit("Session ended before capture.")
