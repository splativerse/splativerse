"""Compare graph queries and session snapshots against real sibling builds."""
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

splat = Path(__file__).resolve().parents[1] / "splat"


def run(*args, text=""):
    return subprocess.run([splat, *args], input=text, text=True, check=True,
                          stdout=subprocess.PIPE, timeout=30).stdout


with tempfile.TemporaryDirectory() as temp:
    os.environ.update(SPLATIVERSE_SETTINGS=temp, DISPLAY="", WAYLAND_DISPLAY="")
    control = temp + "/control"
    watch = temp + "/watch"
    expected = json.loads(run("graph", "--resolve", "cornell"))
    with subprocess.Popen([splat, "190", "--headless", "--socket", control, "--watch-socket", watch],
                          stdin=subprocess.DEVNULL) as service:
        try:
            with socket.socket(socket.AF_UNIX) as client:
                client.settimeout(20)
                deadline = time.monotonic() + 20
                while True:
                    try:
                        client.connect(control)
                        break
                    except FileNotFoundError:
                        if service.poll() is not None or time.monotonic() > deadline:
                            raise
                        time.sleep(0.05)
                with client.makefile("rb") as stream:
                    first = json.loads(stream.readline())["now"]
                    assert not first["running"] and first["graph"]["profile"] == "local"
                    client.sendall(b"at p12\ngraph resolve cornell\n")
                    for row in stream:
                        event = json.loads(row)
                        if event.get("changed") == "graph" and not event["to"]["pending"]:
                            assert event["to"]["result"] == expected
                            break
                    else:
                        raise AssertionError("No graph response")
                snapshot = json.loads(run("observe", watch, "now"))
                assert snapshot["at"] == "p12" and snapshot["graph"]["result"] == expected
                assert not snapshot["running"]
                client.sendall(b"quit yes\n")
                assert service.wait(timeout=5) == 0
        finally:
            if service.poll() is None:
                service.terminate()

    expected = json.loads(run("graph", "--profile", "atlas", "--path", "studio"))
    events = run("190", "--terminal", "--json", "--profile", "atlas", text="graph path studio\n")
    changes = [e["to"] for e in map(json.loads, events.splitlines()) if e.get("changed") == "graph"]
    assert changes[-1]["result"] == expected and changes[-1]["profile"] == "atlas"

    for args in [("browse", "spiral"), ("near", "any", "-1:0", "0", "0")]:
        expected = json.loads(run("graph", "--profile", "atlas", "--" + args[0], *args[1:]))
        events = run("190", "--terminal", "--json", "--profile", "atlas", text="graph " + " ".join(args) + "\n")
        changes = [e["to"] for e in map(json.loads, events.splitlines()) if e.get("changed") == "graph"]
        actual = changes[-1]["result"]
        # Qt can print this double as a decimal integer well beyond uint64.
        # Compare the physical distance at the provider's precision, keeping
        # all other fields, including catalogue identifiers, exact.
        for result in (actual, expected):
            density = result.get("density", {})
            if "sampleMedianRadius" in density:
                radius = density["sampleMedianRadius"]
                assert type(radius) in (float, int)
                density["sampleMedianRadius"] = float(radius)
        assert actual == expected
