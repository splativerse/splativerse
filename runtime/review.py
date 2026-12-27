"""Match frames from a Ray or Navigator recording with camera or session samples."""
import argparse
import json
import math
from pathlib import Path
import subprocess


def review(args):
    parser = argparse.ArgumentParser(prog="splat review", description=__doc__)
    parser.add_argument("movie", type=Path, help="MP4 with the matching .jsonl file")
    parser.add_argument("--at", type=float, default=0, help="start in seconds")
    parser.add_argument("--seconds", type=float, default=10, help="length of the section")
    parser.add_argument("--frames", type=int, default=6, choices=range(1, 13), metavar="1..12")
    parser.add_argument("--sheet", type=Path, help="write a new PNG contact sheet")
    parser.add_argument("--json", action="store_true", help="emit the full camera samples")
    opt = parser.parse_args(args)
    if not (0 <= opt.at and opt.seconds > 0 and math.isfinite(opt.at + opt.seconds)):
        parser.error("choose a nonnegative start and a positive duration")
    if not opt.movie.is_file() or opt.movie.suffix.lower() != ".mp4":
        parser.error("choose a recorded MP4")
    if opt.sheet and opt.sheet.suffix.lower() != ".png":
        parser.error("choose a .png file for the contact sheet")

    log = opt.movie.with_suffix(".jsonl")
    try:
        # Keep the requested chunk independent of the length of the recording.
        rows = []
        with log.open() as stream:
            for line in stream:
                pose = json.loads(line)
                seconds = pose["timeMs"] / 1000
                if seconds >= opt.at + opt.seconds:
                    break
                if seconds >= opt.at:
                    rows.append(pose)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"Cannot read {log} ({exc})")
    if not rows:
        parser.error("no frames in the requested time range")
    count = min(len(rows), opt.frames)
    # Include arrival even when it occupies only the final second.
    samples = [rows[round(i * (len(rows) - 1) / max(1, count - 1))] for i in range(count)]
    for pose in samples:
        if opt.json:
            print(json.dumps(pose, separators=(",", ":")))
        elif pose.get("interface") == "Navigator":
            camera = pose["observer"]
            view = "pending" if pose.get("posePending") or "heightM" not in camera else (
                f'{camera["body"]} {camera["latitudeDeg"]:.5f},{camera["longitudeDeg"]:.5f} '
                f'{camera["heightM"]:.2f} m')
            print(f'{pose["timeMs"]/1000:8.3f}s  {pose["step"]}  '
                  f'host={pose.get("host", "?")}  candidate={pose["spot"] or "none"}  observer={view}')
        else:
            location = pose.get("address") or pose["position"]
            active = pose.get("spectralMapping")
            requested = pose.get("requestedSpectralMapping")
            mapping = f"  spectrum={active}" if active else ""
            if requested and requested != active:
                mapping += f" (requested {requested})"
            print(f'{pose["timeMs"]/1000:8.3f}s  {pose["navigation"]:8}  {location}{mapping}')

    if opt.sheet:
        # Select by frame index so repeated poses still match the exact MP4 frame.
        indices = [int(p["frameNumber"]) for p in samples]
        select = "+".join(f"eq(n,{i})" for i in indices)
        columns = 1 if count == 1 else 2
        filters = (f"select='{select}',scale=640:-1,"
                   f"tile={columns}x{math.ceil(count/columns)}:nb_frames={count}:padding=4")
        try:
            subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(opt.movie.resolve()),
                            "-vf", filters, "-frames:v", "1", "-update", "1", str(opt.sheet.resolve())], check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            parser.error(f"Cannot write contact sheet ({exc})")
