# Running and reviewing a command file

Run the installed [explorer](explorer.splat) from the application checkout.

```sh
./splat 190 --terminal --run explorer --exit-after
```

A Ray window opens. Keep it visible. The program starts at an orbital
view, descends to 32 km, compares the terrain with and without its
projected regions, then hides all guides briefly. It finishes the MP4
before exiting. The flight uses the night hour at the original coast so
the hemisphere facing the camera is lit. The output covers Ray's view.
It excludes the terminal, Navigator and separate popup windows.

For an interactive run start `./splat 190`. Enter `run list`, then
`run explorer` in any session prompt. Use `run status` to check the
current line. `run stop` cancels the remaining commands and runs cleanup.
It leaves the camera where the last command took it. A flight already
in progress can still be stopped with Esc in Ray. The example leaves
the HUD on minimal. It changes the camera and lens.

## Writing a program

A file named `NAME.splat` contains ordinary session commands, one per
line. Blank lines and lines beginning with `#` are ignored. For example,
with a view already open, the following file records five seconds.

```text
mode async
ray overlay navigation on
defer ray overlay navigation off
ray record sample
defer ray record stop
wait 5s
```

| Directive | Effect |
| --- | --- |
| `mode async` | Shares the session with interactive input. Put it first. |
| `mode sync` | Default. Holds up to 256 other inputs until the program ends. The event loop and program controls stay active. |
| `wait 250ms`, `wait 1.5s` | Yield for a duration from one millisecond through one hour. |
| `wait ready` | Wait for earlier commands to return. A view can still be refining. |
| `wait idle` | Also wait for the active eased flight to end. Ongoing physics and user motion can continue. |
| `defer COMMAND` | Register cleanup when the line is reached. Run cleanup in reverse order on completion, cancellation or a command error. |

There is one program at a time. Supply complete commands, including
any arguments that normally prompt for input. Registration of a
background action such as a flight and completion of its motion are
separate events. Use `wait idle` for the latter. A missing acknowledgement
or an idle wait times out after two minutes.

Use `run NAME --exit` in a session, or `--run NAME --exit-after` on the
launcher, when the entire session belongs to the job. Cancellation or
failure then gives a nonzero process status. A file cannot request
session exit or start another program. Use `--programs DIR` to select
a different trusted directory. Names accept letters, digits, hyphens
and underscores. Use regular files up to 64 KiB. The runner rejects
links and paths and never invokes a shell. Files have the privileges of
ordinary session commands, including changing settings and writing output.

## Recording and reviewing

Recording is independent of the program runner. Use `ray record NAME`,
`ray record status` and `ray record stop` in any open view. Toggle the
address and time display with `ray overlay navigation on` or `off`.
With the HUD hidden, the camera log continues. `ray save-image` still
exports a clean image.

The launcher writes UTC-stamped MP4 and JSONL pairs to `output/` in the
application checkout. Set `SPLATIVERSE_OUTPUT` to choose another directory.
Ray needs FFmpeg and a visible Vulkan window supporting readback. It
probes VA-API and NVENC, then uses libx264 on the CPU if needed. Set
`RAY_VAAPI_DEVICE` to choose a render node. Check the reported encoder.
Hardware encoding still involves reading the window into host memory.

To review eight seconds starting seven seconds into a take, substitute
the recorded MP4 path and use a new filename for the sheet.

```sh
./splat review output/TAKE.mp4 --at 7 --seconds 8 --frames 4 --sheet output/descent.png
./splat review output/TAKE.mp4 --at 7 --seconds 8 --frames 4 --json
```

Each row describes one encoded frame at 25 fps. `frameNumber` starts at
zero and `timeMs` locates it in the movie. Compare `sourceTimeMs` with
`timeMs` to detect a held image. A slow capture or encoder holds the
previous image and pose to keep time. `elapsedMs` is the source sample's
elapsed recording time. The report includes the live lens, position,
orientation and scene path. Generated scene paths can be temporary.
The camera report describes capture and cannot certify desktop presentation.

## Ownership

```mermaid
flowchart LR
    F[Command file] --> A[Timers and cleanup]
    A --> S[Session command dispatcher]
    T[Terminal, Navigator, Ray prompt] --> S
    S --> G[Graph query]
    S --> V[Ray viewer commands]
    G -->|Result| A
    V -->|Command receipt and motion state| A
    V --> H[Window and optional navigation HUD]
    H --> E[Frame and pose sink]
    E --> M[MP4 and JSONL]
    M --> R[Offline review]
```

The application supplies files and output policy. Navigator's session
host dispatches commands and waits for completion. Ray owns capture and
the encoder worker. None of them makes a decision based on the name of
the example program.
