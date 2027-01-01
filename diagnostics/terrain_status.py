"""Read the latest Planet approach and its progress without opening a survey."""
import json
import os
from pathlib import Path


def run(args, session, folder, ray):
    if args:
        raise ValueError("Use tool terrain-status without arguments.")
    root = os.getenv("SPLATIVERSE_TERRAIN_SESSION")
    if not root:
        return {"summary": "Online terrain disabled. Start with --online-terrain STUDIES.",
                "details": {"state": "disabled"}}
    try:
        request = json.loads((Path(root) / "request.json").read_text())
    except FileNotFoundError:
        return {"summary": "Online terrain idle. No approach requested.",
                "details": {"state": "idle"}}
    try:
        status = json.loads((Path(root) / "status.json").read_text())
    except FileNotFoundError:
        status = {}
    # A retarget can arrive while the previous producer is still stopping.
    if not request.get("requestId") or status.get("requestId") != request["requestId"]:
        status = {"state": "queued", "results": {}}
    selected = request.get("selected", "unknown")
    digest = request.get("selectedDigest")
    results = status["results"]
    status.update(selected=selected, selectedDigest=digest, owner=request["height"]["owner"],
                  site=request.get("site"))
    pieces = [f"Last approach selected {selected}" + (f" {digest[:12]}" if digest else "")]
    if selected == "joined":
        for key in ("neighborDigest", "sideDigest", "diagonalDigest"):
            if key in request:
                status[key] = request[key]
                pieces[0] += " + " + request[key][:12]
    work = " ".join(filter(None, [status.get("device", "").upper(), status["state"], status.get("stage")]))
    pieces.append(work + (" (" + status["error"] + ")" if status.get("error") else ""))
    pieces.extend(f"{stage} {result['origin']} {result['digest'][:12]}"
                  for stage, result in results.items())
    if status["state"] == "failed":
        pieces.append("Re-enter the site to retry")
    elif status.get("bindings") and any(request.get(k) != v for k, v in status["bindings"].items()):
        pieces.append("Hold the flight camera steady above 100 km after a coordinate visit, or re-enter the site")
    elif any(result["digest"] != (digest if k in ("global", "local") else request.get(k+"Digest"))
             for k, result in results.items() if k != "global" or selected == "procedural"):
        if status["state"] == "ready":
            pieces.append("Re-enter the site to use the prepared field")
        else:
            pieces.append("Waiting for the complete survey group")
    return {"summary": ". ".join(pieces) + ".", "details": status}
