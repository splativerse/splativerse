# Splativerse programming guide

Use a command file to repeat an exploration. Use a diagnostic tool when
you need to compute something from a graph query, a camera sample or an
image. A person and an agent can collect the same evidence.

For a short route, paste `at p3; go p3 -1.7747275 -169.9358368;` at the session
prompt and press Enter. Each command works like a separate line. The final
semicolon is optional. Empty segments are ignored. Quotes and backslashes
can protect a semicolon and stay in the text. Tab completes the last command.
For a pause between views, use a command file with explicit waits and one
command per line.

| I want to… | Entry point | Availability |
| --- | --- | --- |
| [Explore a seasonal sky and a living coast](../docs/tutorials/sky-and-coast.md) | `./splat 704 --no-session` | Add Life for the separate 5158 landing |
| [Query a region before rendering](#query-a-region-before-rendering) | `./splat graph --profile region --schema` | Bodies with Life, optional CPU terrain probe |
| [Replay the physical comparisons](#replay-the-physical-comparisons) | Run the route list from a clean build | Linux with the private displays |
| [Check interactive startup](#check-interactive-startup) | `./splat journey startup` | Linux with virtual KWin and Xwayland |
| [Discover and pin a generated coast](#discover-and-pin-a-generated-coast) | `./splat journey home` | Private display with Life enabled in Bodies |
| [Walk inland on a generated coast](#walk-inland-on-a-generated-coast) | Run `./splat journey coast` | Life, Ray scatter, Xwayland and Python Xlib |
| [Watch a sunset and rewind](#watch-the-same-coast-through-sunset) | `./splat journey coast-clock` | Same providers as the walk with moving sky and spheres |
| [Compare mineral ground and frozen water](#compare-mineral-ground-and-frozen-water) | `./splat journey fragments` | Ray fragment support, independent of Life |
| [Walk, rewind, fly and return](#walk-rewind-fly-and-return) | `./splat journey coast-orbit` | Life-enabled build with private displays |
| [Compare three coasts](#compare-three-coasts-without-a-display) | `python3 -m runtime.coast_compare` | Matching provider and terrain probe |
| [Trace a potential drainage route](#trace-a-potential-drainage-route) | `site … within 960 filter 2 landscape` then `tool site-report` | Bodies landscape and Ray batched footprints |
| [Compare a crest with a hollow](#compare-a-crest-with-a-hollow) | `site … within 32 filter 2 landscape` then `tool site-report` | Bodies loose layer experiment |
| [Find the shore from the water](#find-the-shore-from-the-water) | `site … within 240 filter 2 landscape` then `tool site-report` | Bodies liquid survey and Ray batched footprints |
| [Replay orbit and flight](#measure-input-at-different-clock-rates) | `./splat journey flight-input` | Private display with XTest |
| [Replay camera input](#measure-input-at-different-clock-rates) | `./splat journey coast-input` | Same setup as the walk, with frame timing |
| [Change the observer frame](#compare-frames-at-a-moon) | `./splat journey frame-step` | Generated moon and a provider with physical references |
| [Check observer recovery](#check-observer-recovery) | `./splat journey recovery` | Linux with virtual KWin and Xwayland |
| [Compare a paused epoch](#compare-a-paused-epoch) | `./splat journey epoch` | Linux with virtual KWin and Xwayland |
| [Inspect an atlas from orbit](#inspect-an-atlas-from-orbit) | `./splat journey atlas` | Linux with both private display backends |
| [Measure atmospheric transmission](#measure-atmospheric-transmission) | `./splat journey atmosphere` | Linux with virtual KWin and Xwayland |
| [Inspect a debris belt](#inspect-a-debris-belt) | `./splat journey debris` | Linux with virtual KWin and Xwayland |
| [Inspect a gas envelope](#inspect-a-gas-envelope) | `./splat journey envelope` | Linux with virtual KWin and Xwayland |
| [Watch drifting ice](#watch-a-suspended-ice-layer) | `./splat journey layers` | Virtual KWin, Xwayland and Pillow |
| [Compare two winds](#compare-winds-at-two-heights) | `./splat journey shear` | Virtual KWin, Xwayland and Pillow |
| [Bend a shared cloud outline](#bend-a-shared-cloud-outline) | `./splat journey flow` | Virtual KWin, Xwayland and Pillow |
| [Measure aerosol scattering](#measure-aerosol-scattering) | `./splat journey haze` | Virtual KWin, Xwayland and Pillow |
| [Estimate the upper wind from ascent](#let-a-parcel-rise) | `./splat journey slip` | Virtual KWin, Xwayland and Pillow |
| [Compare particle sizes](#compare-particle-sizes) | `./splat journey particles` | Virtual KWin, Xwayland and Pillow |
| [Fly through a cloud deck](#fly-through-a-cloud-deck) | `./splat journey deck` | Virtual KWin, Xwayland and Pillow |
| [Follow a rotating body](#follow-a-rotating-body) | `./splat journey attachment` | Linux with virtual KWin and Xwayland |
| [Compare two stars](#compare-two-stars) | `./splat journey binary` | Linux with virtual KWin and Xwayland |
| [Check ground emission against reflected light](#check-ground-emission) | `./splat journey thermal` | Linux with virtual KWin and Xwayland |
| [Float a reference solid](#float-a-reference-solid) | `./splat journey flotation` | Linux with virtual KWin and Xwayland |
| [Compare sea phase and wave response](#compare-sea-phase-and-wave-response) | `./splat journey shoreline` | Linux with virtual KWin and Xwayland |
| [Compare generated systems](#compare-generated-systems) | `./splat journey discovery` | Linux with virtual KWin and Xwayland |
| [Find a moon and fly there](#find-a-moon-and-fly-there) | `./splat journey expedition` | Linux with both private display backends |
| [Record a crossing](#record-a-crossing) | `./splat journey exploration` | Linux with both private display backends |
| [Drive and record Navigator](#drive-and-record-navigator) | `./splat journey standpoint` | Available on Linux |
| [Check the Navigator prompt](#check-the-navigator-prompt) | `./splat journey prompt` | Linux with Xvfb |
| [Pick and orbit in Ray](#pick-and-orbit-in-ray) | `./splat journey controls` | Linux with virtual KWin and Xwayland |
| [Check reference views](#check-reference-views) | `./splat journey reference` | Linux with virtual KWin and Xwayland |
| [Measure one shoreline](#measure-one-shoreline) | Ray’s standalone wind-fetch tool | Available |
| [Record scene changes](#record-scene-changes) | `./splat journey --program switches --cold` | Linux with virtual KWin and Xwayland |
| [Record a flight](#record-a-flight) | `./splat 190 --terminal --run explorer --exit-after` | Available |
| [Sequence commands](#writing-a-program) | `run NAME` in a session, with directives in `NAME.splat` | Available |
| [Investigate a moving defect](#investigate-a-moving-defect) | `ray record` in the session and `./splat review` from the shell | Available |
| Inspect a live session without steering | [`./splat observe`](../README.md#observe-without-steering) | Available |
| Call a registered Python diagnostic from a prompt or a program | [Tool registration and composition](#tool-registration-and-composition) | Wind comparisons require Ray’s `wind_fetch` target |

`./splat` examples are shell commands from the application checkout.
Inside a running session, the terminal, Navigator and Ray's command
panel share one command language. Directives such as `wait` belong in a
file. The Python launcher already implements commands such as `review`
outside the session. A Python file placed in this directory has no
effect on the session's vocabulary.

## Check selected modules

Run these commands from the shell. The default profile needs only the
Latentverse scene executable. The atlas profiles use Bodies. The region
profile requires a Bodies sampler built with Life.

```sh
./splat module verify --all
./splat module list --profile region
./splat module list --profile region -v
./splat module info bodies.sample --profile region
./splat module dependencies bodies.planets --profile atlas
./splat module capabilities bodies.height --profile region
./splat module check bodies.height --profile region
./splat module test bodies.sea-covered --profile region
./splat module verify --all --profile region --json > region-check.json
```

`list` shows the graph and profile selections. Add `-v` for every registered
extension and observation provider or `-vv` for requirements and methods.
A selector may enable several extensions. The current schema reports
dependencies on kinds, edges and properties. It does not attribute every
observation to an individual selector.

`check` validates the profile's registration and looks up the requested ID.
`test` exercises a supported fixture. `verify --all` runs all checks for the
selected profile only. Local resolves the Cornell scene. Atlas checks its
empty root. Region uses the gallery on the moon in `worlds/anchored.jsonl`.
Compare the available zero for `bodies.sea-covered` with the unknown
`bodies.loose-depth` and its reason. These checks exercise the response
contract at one point. They leave broader physical accuracy and live
renderer use untested.

Reports go to stdout. With `--json`, read the `splat.module/1` report's
`items` and optional `evidence`. A null revision means the export omitted
it. Session activity is unknown. A bad registration, absent ID, missing
executable or unsupported test returns a nonzero status with an `error`
in JSON or a diagnostic on stderr in text mode. Each probe is limited
to five seconds and 4 MiB of combined output.

### Try a profile change

Create an isolated profile from a known selection. This example also pins
the input world. Keep the same `--world` for changes and instance queries.
The CLI never edits the original profile or the world in this sequence.

```sh
work=$(mktemp -d)
profile="$work/region.json"
world=worlds/anchored.jsonl
./splat module pin --profile region --world "$world" --output "$profile"
./splat module disable bodies.biosphere --profile "$profile" --world "$world" --dry-run -v
./splat module disable bodies.biosphere --profile "$profile" --world "$world"
./splat module verify --all --profile "$profile"
./splat module rollback --profile "$profile" --world "$world"
./splat graph --profile "$profile" --world "$world" --sample gallery 0 0 0 0 0 satellite
```

`enable ID` and `disable ID` change profile selectors. An individual
observation like `bodies.height` is not a selector. Use `--dry-run` to verify
a change without publishing it and `-v` to see affected registrations.
The CLI checks the candidate's schema and fixture and resolves the pinned
world root if supplied. A failed check leaves the previous file intact.
The first pin needs a new file in an existing directory. Later edits replace
that file atomically and retain one previous selection for rollback.
Use a separate file for each session. Start a new process to test a change.

### Use a different graph installation

Set `SPLATIVERSE_INSTALLATIONS` to a host-controlled JSON file to select
trusted programs explicitly. Paths are relative to that file or absolute.
An omitted graph is unavailable. Unset the variable to resume sibling
checkout lookup. Only use a manifest and binaries you trust.

```json
{
  "format": "splat.installations/1",
  "graphs": {
    "latentverse.scene": {"executable": "bin/scene"},
    "bodies.atlas": {"executable": "bin/atlas", "world": "data/example.jsonl"},
    "bodies.sample": {"executable": "bin/sample"}
  }
}
```

Pins check executable bytes, ordered arguments, the optional sampler
terrain probe and the optional world. They do not contain executable paths,
libraries or asset archives. A changed executable fails the next pinned
query. To accept a new sampler, preview `./splat module update bodies.sample
--profile "$profile" --world "$world" --dry-run` and repeat without
`--dry-run`. To roll back a binary change, select the earlier installation
before calling `rollback`. Keep the referenced builds and input files.

### Try the consolidated build

From the application directory, clone [modules](https://github.com/splativerse/modules)
and [Latentverse](https://github.com/splativerse/latentverse) alongside it.
Skip either clone if you already have that checkout. See the
[build prerequisites](https://github.com/splativerse/modules#try-the-consolidated-providers).
The installation selection lasts for the subshell.

```sh
git clone https://github.com/splativerse/modules.git ../modules
git clone https://github.com/splativerse/latentverse.git ../latentverse
python3 ../modules/build.py --latentverse ../latentverse --with-life
(
  export SPLATIVERSE_INSTALLATIONS="$PWD/../modules/build/live/graphs.json"
  ./splat module verify --all --profile region
  ./splat graph --profile atlas --browse spiral
)
```

The generated manifest includes an optional `bodyTools` object. Its
`source` points to the Bodies resources and `bin` to the directory with
the generator and its companion tools. The launcher uses both together.
Omitting this object keeps sibling discovery for those tools. Graph
selection still requires an explicit entry in `graphs` when using a manifest.
Rebuild the manifest if you move its sources. The viewer still needs
separate Navigator and Ray builds. Package installation and live reload
remain outside this CLI.

## Query a region before rendering

Run from the application checkout with Bodies built with Life. Each query
uses the same world file and starts a fresh sampler. The optional terrain
probe supplies ground measurements without a viewer. For a different
build layout, set `SPLATIVERSE_TERRAIN_PROBE` to the absolute path of
`wind_fetch` first. Unset it to see which observations survive without it.

```sh
work=$(mktemp -d)
export SPLATIVERSE_TERRAIN_PROBE="${SPLATIVERSE_TERRAIN_PROBE:-$(realpath ../ray/build/wind_fetch)}"
./splat graph --profile region --schema > "$work/schema.json"
python3 ../latentverse/schema.py < "$work/schema.json" > "$work/schema.html"
../bodies/build/bin/system 5158 --with climate --with biosphere > "$work/world.jsonl"
echo '{"id":"spot","kind":"scene","parent":"p3","asset":"survey/reference","latitude":22.7011208,"longitude":-151.4149915,"height":0}' >> "$work/world.jsonl"
./splat graph --profile region --world "$work/world.jsonl" --sample spot 0 0 0 0 0 p3 > "$work/point.json"
./splat graph --profile region --world "$work/world.jsonl" --sample spot 0 0 0 0 960 p3 --resolution 2 > "$work/region.json"
```

The sample arguments are frame, three local offsets in metres, epoch in
seconds, radius in metres and target ID. The added scene names a coordinate
frame. It supplies no climate, terrain or organisms. For a point use radius
zero and omit resolution. For a footprint check each observation's reported
resolution and units. The provider may use a different working scale.
Supply `--reality ID` and `--revision ID` to carry the caller's identifiers.

Add `--include-point` to a positive-radius sample to read one world
snapshot at both scales. The point has radius zero and no requested
spacing. The region keeps the requested radius and spacing. With `--reality`, both carry
the supplied revision or, if omitted, the SHA-256 of the input bytes.
Without either identifier both labels stay null.
The launcher verifies the frame, target, epoch, offsets and footprint
before returning either result. The two sets of observations stay separate.

```sh
./splat graph --profile region --world "$work/world.jsonl" --reality 5158 \
  --sample spot 0 0 0 0 960 p3 --resolution 2 --include-point > "$work/pair.json"
jq '[.point,.region][] | {radius,pressure:.targets[0]["bodies.column-pressure"].status,wet:.targets[0]["ray.terrain.wet-share"].value}' "$work/pair.json"
```

Inspect `targets[0]["bodies.column-pressure"]` at the point and
`targets[0]["life.cover"]` in the region. Unsupported pressure at a given
radius cannot establish vacuum. Missing terrain cannot establish bare ground.
Read `status` and the reason in `none` before consuming a value.
An unavailable profile fails the command. Use a custom selection for
a build without Life. The viewer's `--with-ray` form registration
is independent of CPU observations and cannot be added to `--sample`.

Run `python3 tests/region.py` for the [joint review](../docs/reference/milestone-7.md#regional-registration-trial).
It prints a compact JSON report and exits unsuccessfully on a mismatch.

## Replay the physical comparisons

Start from the [five sibling checkouts](../docs/tutorials/meadow-to-moon.md)
and build the listed targets. Run the following in Bash from the
application checkout. Use a writable directory with space for the videos.
Each route starts a private session. The first two launches share an
initially empty cache, so the second measures reuse.

```bash
set -e
mkdir -p output
run=$(mktemp -d "$PWD/output/physical-XXXXXXXX")
export XDG_CACHE_HOME="$run/cache" MESA_SHADER_CACHE_DIR="$run/driver"
export __GL_SHADER_DISK_CACHE_PATH="$run/driver" MESA_SHADER_CACHE_MAX_SIZE=10G
mkdir -p "$run/cache" "$run/driver"
for repo in . ../latentverse ../bodies ../navigator ../ray
do
    printf '%s %s\n' "$repo" "$(git -C "$repo" rev-parse HEAD)"
done > "$run/revisions.txt"
python3 tests/physical_contracts.py
./splat journey startup --output "$run/startup"
./splat journey startup --output "$run/startup-warm"
for route in shoreline flotation atmosphere thermal binary envelope debris atlas epoch attachment reference exploration
do
    ./splat journey "$route" --output "$run/$route"
done
./splat journey expedition --epoch=-12345.125 --output "$run/expedition"
```

For one change, select the relevant route from the
[comparison table](../docs/reference/integration-roadmap.md#c-compare-a-physical-observation-across-clients).
Read the generated system, the checks and the camera records together.
Review the recording through the movement and pause. Camera agreement
alone cannot reveal a missing light, and an orbiting camera can look far
from the site directly below it. Keep failed recordings for comparison.
Use a different output directory for any rerun.

## Check interactive startup

Start with the [interactive build](../docs/reference/scene-nodes-and-renderer-resources.md#interactive-system-build).
Install the display and Python dependencies for the crossing below.
Run each command with a new output directory.

```sh
./splat journey startup --output output/launch
./splat journey startup --generation-delay 3 --output output/slow-provider
./splat journey startup --cold --output output/new-cache
```

The recorder starts the ordinary `./splat 190` on a private display with
a temporary settings directory and a real terminal. It times a `help`
reply, Navigator's first visible content, the system data and Ray's
window. It then checks the p12 acknowledgement, `whereami` and `frame`
before quitting. Times in `checks.jsonl` start at application launch.
The first window, an acknowledged camera and a captured image are
separate milestones. None measures physical display latency.

`--generation-delay` holds the first generator call for 1 to 10 seconds.
The prompt must answer and Navigator must paint before release. The
recorder also types `at p8` into Navigator while Ray loads p12 and checks
that the two destinations stay independent. `--cold` gives Ray and the
driver fresh cache directories inside the evidence folder and leaves
existing caches alone. The first compilation can take over a minute.

Review `display.mp4`, `navigator.png`, `desktop.png` and Ray's `frame.png`.
For a failure compare `checks.jsonl` to `events.jsonl`, `session.log` and
`display.log`. Set `RAY_LOG_DEVICE=1` and `RAY_LOG_SHADERS=1` when recording
[scene changes](#record-scene-changes) to identify device and cache
reuse. Compare with `RAY_RETAIN_DEVICE=0` under matched cache conditions.
Set `RAY_LOG_SHADER_TIMING=1` to distinguish queueing, driver compilation
and first scene submission. For a plain terrain comparison run once more
with `RAY_TERRAIN_PIPELINES=0` using an equally cold cache. Placed geometry
can select a different shader path. Measure the meadow separately.

## Record a flight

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

## Drive and record Navigator

From a Linux shell with a Vulkan display available for Ray, run

```sh
./splat journey standpoint --output output/first-visit
./splat review output/first-visit/navigator.mp4 --seconds 30 --sheet output/first-visit/ui.png
./splat review output/first-visit/viewpoint-*.mp4 --seconds 30 --sheet output/first-visit/ray.png
```

To compare a system with one of its members, run `./splat journey contexts`.
The [manual steps](../docs/tutorials/inspect-a-planet.md#compare-two-planets-while-holding-orbit)
and the replay both leave Ray watching p12. They cover a point on p12,
Spatial, its parent system, p4’s diagram, Up, Back and the Ray location
link. The orange click ring belongs to the test recorder.

For a cross-system route, run `./splat journey signposts`. This opens Spatial,
goes up to the star, selects the s16-1 arrow, double-clicks to open that
peer and goes Back. Check the host in the Navigator log. During the
visit the observer remains live with `outsideScope` set. Ray's address
must stay fixed throughout its recording. The selected sign and the live
observer link must return with the original system.

Choose a new directory per run or omit `--output` for a timestamped one.
The route uses the built siblings, system 190, FFmpeg with libx264,
Xvfb, xvfb-run, xauth, Python Xlib and Pillow. It starts its own session
and settings. **Ray opens on the supplied GPU display.** Only Navigator
receives synthetic mouse and keyboard events, on a fresh 1440 × 960
virtual X display. The test cannot be aimed at a running user session.
Navigator uses CPU encoding at 10 fps. Ray chooses its usual encoder.

Both routes set up p12 in orbit through the command interface. From
there the Standpoint test clicks an actual map point, presses Esc, picks another
point and clicks **Jump here**. It reads the candidate coordinates from
the session and checks the arrival against them. The read-only watch
socket never sends input. A changed layout can cause a missed click.
Keep the failed recording and inspect the UI before updating the fixture.

| File | What to check |
| --- | --- |
| `navigator.mp4` and `navigator.jsonl` | Actual Navigator pixels, including cards and popups. An added orange ring marks the last click. Rows give the step, expectation, departure, selected spot, observer and loading state. |
| `panes.jsonl` | Navigator's `--tell` reports. The driver uses the painted positions of the arrow and Jump here action to aim actual clicks. The toolbar and test sites still use fixed coordinates. |
| `checks.jsonl` | Input, expectation, before and after states, final Navigator frame number, playback time and any failed check. |
| `viewpoint-*.mp4` and matching JSONL | Ray's own output and camera samples. The first and last samples independently check departure and arrival. |
| `session.log` | Session commands, acknowledgements, selected encoder and errors. |

Compare the two clips by **action and observed state**. Each recorder
has its own start and frame rate. The UI log pairs the latest session
sample with a captured frame. `timeMs` is playback time and `elapsedMs`
is elapsed capture time. Neither establishes compositor presentation.
A gap in the pose stream is reported as pending. A nonzero exit leaves
the evidence collected so far. See [the illustrated loop](../docs/reference/integration-roadmap.md#observe-orient-decide-act).

These routes are application tests in [runtime](../runtime/journey.py).
Keep desktop input outside the in-session command language. A trusted
command file can still automate the underlying operations without a UI.
The controls route below also tests terminal editing.

## Check observer recovery

Run `./splat journey recovery --output output/recovery` in a fresh output
directory with the crossing dependencies. The journey uses private
settings and a virtual display. Compare `before.png` and `after.png` with
`display.mp4`. The camera can still coast after the first picture.
`checks.jsonl` compares the actual checkpoint with the new renderer and
checks that quitting during a replacement load preserves the file.

To repeat by hand, run `./splat 190`, fly with W and roll with Q. Inspect
p8 in Navigator while Ray stays at p12. Enter `quit yes` and launch the
same system again. Use `whereami` for the current controls and
`ray view-sample` for a completed frame. The session requests a sample
only at a checkpoint and allows up to 2.5 seconds on quit. Normal Ray
window closure also supplies a final sample.

The private file lives at `sessions/<id>/session.json` under the settings
directory. Use `SPLATIVERSE_SETTINGS` to isolate profiles. The home system
and graph profile must match. If an installed scene or regenerated recipe
has changed, the launcher warns and keeps the file. Use `--fresh` to skip
reading and allow a new save, or `--no-session` to skip both operations.
Use `--terminal --restore` for an explicit terminal restore. `--browse`
defers opening Ray but can save a later view. Programs launched with
`--run`, headless queries and ordinary piped terminal scripts leave this
file alone. A stopped crossing still needs `--resume`.

## Check the Navigator prompt

Run `./splat journey prompt --output output/prompt` with a fresh directory,
Python Xlib, Pillow, xvfb-run, xauth and FFmpeg. The route attaches
Navigator to an interactive terminal on a private X display. It needs
no Ray window. To try the same sequence by hand, start `./splat 190 --browse`.

1. Enter `state` in the terminal. In Navigator type `p8` without pressing
   Enter and resize the window. The question and draft should stay visible.
   Press Ctrl+C with no text selected. Both clients should leave the question.
2. Enter `where` and then `quit` in the terminal. The confirmation reminder
   leaves the session open. Type `sta` in Navigator, press Up, then Enter.
   Navigator should run the terminal's `where`.
3. Type `qui` in Navigator. Press Up, then Down to restore your draft.
   Tab completes `quit`. Enter shows the confirmation reminder again.
   Run `where` in the terminal to verify it still works. End with `quit yes`.

Compare `navigator.mp4` with `checks.jsonl` and `events.jsonl`. The recorder
checks the question through the read-only socket immediately before and
after Ctrl+C. Reviewing those frames helps distinguish a keyboard action
from a layout save that accidentally interrupts a question.

## Check reference views

Run `./splat journey reference` from the application checkout with the
same Linux dependencies as the [crossing](#record-a-crossing). Use this
together with `discovery` and `expedition` to compare a change across
known views and unfamiliar systems.

The first window runs Ray directly on the standalone Cornell scene.
Inspect `cornell.png` for the red wall, the reflected green wall, the
two different mirror finishes and the small light reflections.
`checks.jsonl` records the image size and median and p95 GPU time
over the last 60 positive samples in `cornell.log`. Compare identical
devices, pixel dimensions and settings. These are GPU work times.
For compositor intervals, see [Wayland feedback](https://github.com/splativerse/ray/blob/main/docs/presentation.md).

The remaining windows use the normal launcher and fresh settings to
open p12 in saved system 190 and p4 in both 278 and 1797. The checks
require a completed orbital frame at 5,000 km, visible content and the
expected scene. System 190 also visits the coast. Review `display.mp4`,
the PNGs, the scene recipes and the rendered camera samples. These
known controls supplement the property-selected destinations below.

## Compare generated systems

Run a recorded visit to two generated systems, then reopen both under
the same private settings profile.

```sh
./splat journey discovery
./splat journey discovery --seeds 2612097 8271532
```

The default pair is 847291 and 685713. Supply 2 to 12 distinct positive
seeds below 2⁵³ to search a different set. The launcher reserves 190,
278 and 1797 for saved systems. The search reads the system generator
and the surface views offered to the installed Ray. It looks for two
bodies with the same local name, one with a frozen or lost atmosphere
and an explanation for missing pressure, the other with positive
pressure in bar. Missing pressure alone cannot establish a vacuum.
Both bodies must offer a surface. An unmatched set leaves the provider
files for inspection and ends without launching a renderer.

On each visit, compare the system in Navigator with the generated rows,
open the chosen surface in Ray and run `survey`. The journey checks
the graph properties in the report and camera clearance. Two rendered
samples bracket the survey at a paused clock. The Bodies `sample` tool
evaluates gravity at the same latitude, longitude and time on the
provider's reference sphere. Compare its downward acceleration with
Ray's configured surface gravity. This point query has a zero radius.
The terrain survey spans 100 m and uses Ray's own reference radius. It checks that leaving one system preserves the other save.
Each restart must regenerate the same graph and recover the matching
reality, scene revision, anchor and rendered view.

Review `display.mp4` beside `checks.jsonl`. Each seed has a provider
snapshot, offered views, a copy of the scene text and before/after
framebuffer images. The scene text records the recipe and can reference
temporary assets. The visit and return logs contain session events.
The HTML reports in `reports/` separate five local height samples from
body-wide properties. A shared terrain address can occur on different
worlds. Identify a visit by its reality and body, then compare the site.
On eligible dry surfaces the driver compares the Standpoint revision
with `survey.terrain.heightMap.id`. Four independent `regions --terrain-at`
queries reconstruct the bilinear sample at the camera. Compare that
elevation in metres before applying `renderScale` or local detail.
For bare, airless height maps with radii between 100 and 20,000 km,
the adapter can request the physical radius rounded to metres.
Check `terrain.radiusExplicit` and `terrain.referenceRadiusM` in Ray.
A complete liquid ocean can also use this range in vacuum or with a
clear gas column when the radius spans at least 50 scale heights.
Partial seas, ice and unsupported columns retain the Earth-sized sphere.
The save acknowledgement must match the original camera. When a walking
observer regains ground contact, the check allows up to 3 cm of vertical
settling, recorded as `settlingM`. Lateral drift keeps its 1 cm limit.

The adapter reports substitute terrain and Earth-like scattering where
applicable. Matching pressure in the report verifies data delivery.
The [clear gas check](#measure-atmospheric-transmission) measures a
composition-dependent response. The older sky approximation scales
Earth-like scattering using pressure and gravity, caps the air column at
Earth density and ignores the mixture. When cloud coverage is unknown, a renderer
supporting zero cover can omit clouds and report the missing estimate.

### Save and review a generated search

In `./splat 190 --terminal --no-session`, run the following steps. Choose a
new record name if you have already used `coasts`.

```text
find 20000 kind=planet class=rock ground=yes pressure>0.65 pressure<1.6 sea>0.08 sea<0.88 gravity>6 gravity<15 light>0.55 light<1.5 water=liquid warmth>273 warmth<305 cloud>0.05 settled=yes
find save coasts
```

In a new session run `find read coasts`. The saved table opens without
rerunning generation or moving Ray. The same commands work in Navigator.
The reference search returns 5158/p3, 8946/p3, 9354/p6 and 17305/p2.
The climate model converged for these candidates. Establishing a local
coast and the presence of life requires additional provider evidence.

The file under `searches/coasts.json` in the settings directory preserves
the query, selected generator parts, executable SHA-256, bounds, counts,
truncation and up to 200 matching rows. Inspect `search.results` for the
full provider values, units and body-local frames. An empty unit means
the provider declares none. Older generators can omit the units object.
`find save` records the last successful search, even after a later search
fails or is cancelled. It refuses to overwrite an existing file.

Use `seed 17305 p2` to inspect the generated system. A seed gives no
trajectory from the current system. For a connected route, use the
nearby search below. Each saved nearby page records the catalogue
revision, center, host identifiers, distances, volume completeness
and continuation offset. Reopening a record leaves live paging alone.

### Discover and pin a generated coast

Build the optional Life composition from the directory of sibling checkouts.
The generator still uses the ordinary profile until you request `biosphere`.

```sh
cmake -S bodies -B bodies/build -DLIFE="$PWD/life"
cmake --build bodies/build --target system sample looks --parallel
cd splativerse
./splat journey home
```

This journey uses private settings and display windows. It records the
search, orbit, shoreline survey and restart. It compares the ground contact,
species pool and seasonal mixture before and after the restart. Compare `coast.png`,
`return-first.png` and `return.png` with `display.mp4` and `checks.jsonl`.
Ray uses the saved camera to request the first terrain tiles when it
advertises launch restore. Clouds and shadows can still refine after
arrival. Compare the early shoreline, ground contact and refined picture.

To choose your own starting orbit, run `./splat 190 --terminal --with biosphere`
and enter the following commands. Use a fresh name for each saved search.

```text
find 20000 kind=planet class=rock ground=yes pressure>0.65 pressure<1.6 sea>0.08 sea<0.88 gravity>6 gravity<15 light>0.55 light<1.5 water=liquid warmth>273 warmth<305 cloud>0.05 settled=yes biosphere=established
find save inhabited
seed 17305 p2
values p2 biosphere-reason
pin orbit p2
pin
quit yes
```

The reference journey chooses the closest gravity to 9.81 m/s² among the
matches. In the first scenario, 5158/p3, 8946/p3 and 17305/p2 pass.
Replace `established` with `sterile` to find 9354/p6. The scenario admits
partial water seas with exposed land and liquid water at the modeled
mean temperature and pressure. It assumes a minimum age of 0.5 billion
years and a 50% occurrence fraction among eligible worlds. These are
scenario choices. `survey` records the inputs separately from local ground
measurements. The current rendered vegetation still uses the previous
terrain preview, so its presence cannot verify a local population.

To sample the land without moving Ray, use the same profile and try

```text
seed 17305 p2
site p2 39.2745271 -70.9218431 within 8 filter 2
site p2 39.2745271 -70.9213784 within 8 filter 2
seed 5158 p3
site p3 22.6957669 -151.4135428 within 8 filter 2
seed 9354 p6
site p6 39.2745271 -70.9218431 within 8 filter 2
```

At the first coast, the 8 m radius includes eight modeled lineages.
About 40 m east the wet margin cuts into the exposed land. The next
planet has a different pool. The sterile control gives zero cover on
dry ground. An inundated centre is outside the land model. In the event
log, look under `entry.details.site.sample.targets[0]` for
`bodies.land-contact`, `bodies.soil-moisture` and `life.cover`. The local
terrain filter cannot resolve climate below the provider's ten-degree
latitude bands. See the [site model](https://github.com/splativerse/bodies/blob/main/sample/README.md#seasonal-communities-on-land)
for the projection, assumptions and units.

### Compare ground shape at two scales

Start `./splat 5158 --terminal --no-session`. Keep the location and
terrain filter fixed while changing the radius of the survey.

```text
site p3 22.6988859 -152.00633646514154 within 8 filter 2
tool site-report
site p3 22.6988859 -152.00633646514154 within 128 filter 2
tool site-report
```

Compare the two reports under **Selected body** or read
`entry.details.site.sample.targets[0]` in the event log.

| Observation | 8 m radius | 128 m radius |
| --- | ---: | ---: |
| `bodies.site-elevation` | 255.49 m | 255.49 m |
| `bodies.site-grade` | 0.1326 | 0.0782 |
| `bodies.site-aspect` downhill from north | 73.85° | 68.70° |
| `bodies.site-curvature` | +0.001402/m | −0.000126/m |
| `bodies.site-relief` | 2.04 m | 18.66 m |

The second survey spans 256 m. A local hollow can occur on a broader
convex slope. Check **Sources and limits** before inferring where water
collects. The five samples alone cannot trace a flow path. On dry worlds
the regional height model can report an elevation while leaving a
metre-scale grade unsupported. See [landform observations](https://github.com/splativerse/bodies/tree/main/modules/landform).

### Trace a potential drainage route

Start `./splat 5158 --terminal --no-session`. This survey leaves the camera
in place. Run it twice to see the star clear the ridge.

```text
clock set 33100
site p3 22.6988859 -151.99261091238202 within 960 filter 2 landscape
tool site-report
clock set 36000
site p3 22.6988859 -151.99261091238202 within 960 filter 2 landscape
tool site-report
```

![Terrain draining northwest from the white point. The primary lies behind the southeast ridge.](../docs/reference/figures/local-horizon.png)

The white dot marks your sample. Follow the orange path to the northwest
edge. Cyan branches show which cells feed the centre. The catchment reaches
the southern edge, so the reported area can omit contributing land. The
route assumes that depressions can fill to their spill height. Actual
runoff or sediment transport requires additional evidence.

The gold dot starts 0.37° above horizontal, hidden by terrain at 2.81°.
At 36,000 seconds, the primary has risen to 4.85°. The slope now receives
6.8% of the direct light a perpendicular surface would intercept before
atmospheric losses. A chevron means the star is outside the chart's
vertical range. The grid and horizon stay fixed. Repeat the query after
each clock change since the report uses the last completed observation.

On exposed land, **Connected uphill rise** gives the greatest continuous
climb from the dot along the four grid directions. Each search stops at
the first level or downhill step, or after four steps. The raw observations
are `bodies.bank-profile` and `bodies.bank-rise`. Zero means no uphill
first step. The report omits the measurement under water.
The [placement worker](https://github.com/splativerse/bodies/blob/main/modules/substrate/README.md#query-the-bank-and-the-proposed-fragments)
uses the same rule on its finer cell grid. Use `survey` for the actual
nearby fragments.

For the shore, try `site p3 22.6957669 -151.4135428 within 960 filter 2 landscape`.
Here a 128 m path reaches sea level. Both maps use a 2 m source filter
and sample every 64 m. Smaller features can escape detection. See the
[sampling limits](https://github.com/splativerse/bodies/blob/main/sample/README.md#survey-the-horizon-and-potential-drainage).

The centre estimate is separate from the broader substrate observation.
On a rocky coast with liquid water, a centre above sea level can show
solid mineral support even when wet neighbours rule out placing a block.
At or below sea level the estimate describes the liquid interface.

### Check a hollow on an icy moon

Start `./splat 222 --terminal --no-session`. Use a wide survey because
this moon supplies terrain heights about 4.49 km apart.

```text
clock set 36000
site p3.m4 -60 135 within 67280 filter 2 landscape
tool site-report
```

The report puts the centre 108 m below its spill height. Any route to the edge of
the sampled square has to reach that height (`bodies.spill-depth` in the data).
That describes a hollow even without evidence of liquid. A [sparse
reconstruction](../docs/reference/milestone-6.md#can-a-sparse-survey-prove-the-way-out)
missed the rim until we checked additional heights.

### Find the shore from the water

Start `./splat 5158`. Sample just offshore, then compare the open sea.
The commands leave your camera in place.

```text
site p3 22.6928890515 -151.4160382458 within 240 filter 2 landscape
tool site-report
site p3 -45 180 within 960 filter 2 landscape
tool site-report
```

![A white point in shallow water with four orange shore crossings to the north and west and four dashed paths reaching the survey edge.](../docs/reference/figures/liquid-shelf.png)

The first site has about 0.82 m of water. The northern shore is roughly
27 m away. The eastern path stays wet for at least 240 m. Dashed lines
end at the survey boundary. All eight paths at the second site reach
that limit, with about 4 km of water beneath the centre.

Try the first site again with `within 960`. The spacing grows from 16 to
64 m. The northern estimate moves to about 24 m and the longer southwest
path now reaches land. Small islands may fall between samples. The
[liquid observations](https://github.com/splativerse/bodies/blob/main/modules/liquid/README.md)
describe the surveyed bed. Wind and wave transport require separate evidence.

From the application checkout, `python3 tests/landscape.py` checks land,
shallow and open water, both report types and exact recovery on clock
rewind in a temporary session. It requires `wind_fetch` beside your Ray
executable.

### Compare a crest with a hollow

Start `./splat 17305 --terminal --with biosphere --no-session`. Compare two
places at nearly the same elevation and slope. The last point is underwater.

```text
clock set 36000
site p2 39.283839900789 -70.953190735745 within 32 filter 2 landscape
tool site-report
site p2 39.286089954446 -70.945569555398 within 32 filter 2 landscape
tool site-report
site p2 39.272800402517 -70.9218431 within 32 filter 2 landscape
tool site-report
```

**Gravity on the slope** shows the components along and into the
surveyed plane. At the hollow the report gives 0.2612 m/s² downhill
and 9.238 m/s² into the slope, measured across 64 m. The crest has
almost the same pull. Neither measurement tells us how strongly the
surface holds together. At the liquid centre these fields are inapplicable.

Try `./splat 1 --terminal --no-session`, then
`site p5.m1 0 0 within 26582 filter 2 landscape` and `tool site-report`
to see the same calculation on solid ice. The terrain source sets
a much coarser minimum survey size. Inspect `bodies.slope-downhill`,
`bodies.slope-normal` and their `resolutionM` in the saved JSON.

Look for **Loose layer experiment**. Under the same assumptions the
hollow gains 37.87 mm and the crest loses 39.01 mm. The final point can
receive material but has no land rooting estimate. The live
`bodies.soil-rooting` model still assumes uniform depth. Use
`bodies.regolith-rooting` to inspect the alternative. Leave off
`--with biosphere` to examine the exchange independently.

**Absolute uncertainty** gives the largest change in depth if the
material moves less readily. The provider varies integrated mobility
from 0 to 8 m² with the same five elevations and starting stock.
The terminal uses metres and the report uses millimetres. Zero means
this change has no effect on depth. Unknown means no bound was supplied.
Neither tells us how much loose material actually exists.

To see why the survey size matters, start `./splat 5158 --terminal --no-session`.

```text
clock set 36000
site p3 2.151630100181 -134.994618263594 within 8 filter 2 landscape
tool site-report
site p3 2.151630100181 -134.994618263594 within 32 filter 2 landscape
tool site-report
```

At 8 m, the peak loses as much as 345 mm. At 32 m, some surrounding
ground is higher and feeds material back. The net loss drops to 49 mm.
Run `python3 tests/uncertainty.py` to compare the terminal and both
report formats against the original measurements.

Keep the radius fixed when comparing sites. The four neighbours move
when you change it. [See the two-world comparison](../docs/reference/milestone-6.md#what-might-move-downhill)
or run `python3 tests/regolith.py` with Life built and `wind_fetch` beside Ray.

### Measure exposed fragments

For a generated airless body, run `./splat 10 --terminal --no-session`.

```text
site p9 0 0 within 8 filter 2
tool site-report
```

**Projected fragment area** lists blocks, chips and fines in m² and as
a fraction of the disk. Repeat on p13 for frozen water. The ice estimate
assumes level support. An unresolved grade stays unknown.

Try `./splat 5158 --terminal --no-session` with the Ray terrain probe
installed. Compare two dry sites and a submerged control.

```text
site p3 22.701522538731 -151.415901924789 within 32 filter 2 landscape
tool site-report
site p3 22.702898500911 -151.416174903712 within 32 filter 2 landscape
tool site-report
site p3 22.692889051517 -151.416038245810 within 32 filter 2 landscape
tool site-report
```

**Potential fragment area on bare ground** gives the estimate before
soil and organic cover reduce exposure. All five survey samples must be
dry. In the last report, inspect `bodies.shore-fragment-area` for the
reason a submerged site has no estimate. The physical footprint, terrain
filter and rendering budget answer different questions. No surface
area establishes thickness or the number of rocks visible in Ray.

Run `python3 tests/fragment_area.py --output areas.json` with a new file
to [compare two coasts with dry terrain and ice](../docs/reference/milestone-6.md#how-much-ground-could-fragments-cover).
The replay also checks a mixed footprint, a deep atmosphere and the
same sites in reverse order without Life.

### Survey a loose layer

Launch `./splat 5158 --terminal --no-session --with biosphere` to test
whether material could start sliding on a particular slope. These commands
declare a uniform layer within 680 m of one point on p3. The values are
experimental assumptions. Leave the session unsaved to discard them.

```text
clock set 36000
state p3.loose-latitude 22.697889051517 degree
state p3.loose-longitude -151.416038245810 degree
state p3.loose-radius 680 m
state p3.loose-depth 0.25 m
state p3.loose-friction 0.04
state p3.loose-resistance 0.04 m/s2
site p3 22.697889051517 -151.416038245810 within 32 filter 2 landscape
tool site-report
state p3.loose-friction 0.18
site p3 22.697889051517 -151.416038245810 within 32 filter 2 landscape
site p3 22.703889051517 -151.416038245810 within 32 filter 2 landscape
```

Read **Declared slope experiment** in the first report. The survey disk
is 1,360 m across. Each terrain estimate covers 64 m. Raising friction
reduces excess acceleration from 0.2736 m/s² to zero. At the last site
the centre lies inside the disk but part of the footprint falls outside.
The terminal reports unsupported. The JSON keeps the reason for each
missing value. A new declaration replaces the previous disk on that body.

Run `python3 tests/loose_survey.py --output output/loose` with a new
output directory to save the [13 sites and the ice moon comparison](../docs/reference/milestone-6.md#where-can-loose-material-start-to-move).
The replay isolates the session and checks the same coast with Life omitted.

### Supply a loose material inventory

Start a fresh `./splat 5158 --terminal --with biosphere --no-session`.
The same slope can support several hypothetical layers. This example
supplies mass, packing and strength within one survey disk.

```text
clock set 36000
state p3.loose-latitude 22.697889051517 degree
state p3.loose-longitude -151.416038245810 degree
state p3.loose-radius 680 m
state p3.loose-mass-area 300 kg/m2
state p3.loose-bulk-density 1200 kg/m3
state p3.loose-cohesion 12 Pa
state p3.loose-friction 0.04
site p3 22.697889051517 -151.416038245810 within 32 filter 2 landscape
tool site-report
state p3.loose-bulk-density 1500 kg/m3
site p3 22.697889051517 -151.416038245810 within 32 filter 2 landscape
```

Increasing density at fixed mass reduces the thickness normal to the
slope from 25 to 20 cm. Resistance stays at 0.04 m/s². To compare a
different source, start a fresh session. Stating direct depth or
resistance alongside an inventory leaves the derived fields unsupported.
The graph keeps mass unknown until a source supplies it. An explicit
zero rules out movement even if strength is unknown.

Run `python3 tests/loose_survey.py --inventory --output output/inventory`
to compare the coast with ice, inspect the HTML report and check that
a footprint beyond the declared disk gets no estimate. [How Bodies
calculates the two ratios](https://github.com/splativerse/bodies/blob/main/modules/regolith/README.md#start-from-mass-and-strength).

The second map in the report shows one hypothetical transfer from
that inventory. Teal squares gain mass and orange ones lose mass.
The white outline marks the inspected square. Hover for offsets
and kilograms. Blank squares are outside the closed calculation.
The separate loose layer estimate uses its own assumed thickness.
`bodies.loose-exchange` reports centre gain in kg, with the complete
signed map in `exchange.netKg`. A through-flow can have zero net gain.

[Compare the boundaries](../docs/reference/milestone-6.md#how-far-does-a-survey-boundary-matter)
on two larger surveys with the same stated material. After the inventory
command above, run the following from the application checkout.

```sh
python3 tests/loose_survey.py --crossings --output output/crossing-sites
python3 tests/terrain_guide/survey_flux.py output/inventory/inventory.json \
    --site output/inventory/site.json --crossings output/crossing-sites
python3 tests/terrain_guide/partition.py output/inventory/site.json output/crossing-sites
```

The last command [repeats each survey in tiles](../tests/terrain_guide/README.md#repeat-a-survey-in-tiles).
Read `tiles` for sensitivity to neighbour updates and `steps` for
sensitivity to step size. The launcher still reports a single pass.

Use `python3 tests/terrain_guide/survey_flux.py output/inventory/inventory.json`
to rotate the sampled slopes through 360 bearings. [Compare the two
transfer rules](../tests/terrain_guide/README.md#turn-the-slope-before-fitting-a-solver).
This offline check leaves the surface and observer unchanged.

### Follow a finite deposit

Start a fresh `./splat 5158 --terminal --no-session`. Declare a deposit
centred just inland. Its radius controls the spread of material. The
larger survey radius limits where the inputs apply.

```text
clock set 36000
state p3.loose-latitude 22.6957669 degree
state p3.loose-longitude -151.4135428 degree
state p3.loose-radius 1200 m
state p3.loose-deposit-mass 30000000 kg
state p3.loose-deposit-radius 640 m
state p3.loose-bulk-density 1200 kg/m3
state p3.loose-friction 0
state p3.loose-cohesion 0 Pa
site p3 22.6957669 -151.4135428 within 960 filter 2 landscape
tool site-report
```

![The initial distribution stops at the coast. The exchange map shows gains in teal and losses in orange.](../docs/reference/figures/finite-deposit.png)

Hover over the same square on both maps to compare its initial mass
and net change. Grey marks zero on each scale. Blank cells lie outside
the calculation. The white square at the centre starts with about
568,205 kg and receives a net 3,501 kg. The survey includes 17.76 million
kg of the original 30 million. Material beyond exposed land stays out.

This trial deliberately removes friction and cohesion to show the
effect of relief. The inputs are hypothetical. The trial has no
duration and leaves the rendered terrain unchanged. Use a fresh session
when changing between a finite deposit and a uniform inventory.

From the application checkout, `python3 tests/deposit.py output/deposit`
writes six reports and checks the mass in each square independently.
Use a new output path, a built Bodies sampler and Ray’s `wind_fetch`.
See [how the grid moves over a fixed deposit](../docs/reference/milestone-6.md#how-does-a-fixed-deposit-cross-a-survey-boundary).

### Return to a pinned home

Launch `./splat` without a destination. An explicit launch takes priority.
Otherwise the pin selects a home system and module set. A compatible
observer save for that home takes priority over the opening orbit.
Use `--no-session` to visit the orbit without loading or replacing a
checkpoint. In Navigator, open a generated planet or moon and use
**Explore → Pin startup orbit**. Use **Explore → Clear startup pin** or
`pin clear` to remove it. A seed match has no physical route to the
current observer. Browse a connected neighbor to plan a flight instead.

The pin lives in `startup.json` under the settings directory. A changed
generator executable, incompatible profile, unavailable target or invalid
pin produces a warning and falls back to the kept opening. The file stays
in place. The system generator itself is required for either opening.
Rebuilds can change the executable fingerprint even with identical rules.
Only an unedited generated planet or moon can supply a pinned orbit in
this version. Kept worlds, nearby host overrides, named places and camera
poses need more information. Camera poses remain in observer checkpoints.

## Scan nearby systems and preview a planet

Start `./splat 190 --browse` and enter the following in the console.

```text
find near 30.66 16 kind=planet sea>0 sea<1
```

This searches for planets with both land and sea within about 100
light-years. The radius is in parsecs and 16 is the host budget for this
page. Only the inner 5 pc around home has complete catalogue coverage.
Use `find near more` for the next page or `find save coasts` to keep
the table. Select a result in Navigator or try this result from seed 190.

```text
near s20-3 p14
why p14.map
picture p14
```

The scan checks graph properties. Opening the result draws the selected
planet first, then the other bodies in that system. The Planet provider
can supply coarse elevations and coasts for partial-sea worlds. The
portrait estimates colours, ice and clouds. Use `why p14.map` to check
the map source and its limits. `near home` returns to the original system.
Browsing leaves Ray at its current location.

## Find a moon and fly there

To plan a flight yourself, open a generated system with `./splat 2612097`.
On a first visit Navigator opens alone. Select a home planet that offers
**Travel in Ray → Orbit** and open that orbit. Wait for Ray to show the
planet. Keep the home catalogue unedited for the crossing.

Use **Explore → Find nearby** in Navigator to choose a distance, host
budget and filters. Open a result to inspect the host. For numeric conditions
use the console.
Try searching for belts and solid moons.

```text
find near 5 16 kind=belt
find near 5 16 kind=moon ground=yes gravity>0
```

Each search examines up to 16 hosts within five parsecs of the system
in Navigator. Look for a host common to both lists. Select a result to
inspect it. Use Back to retrace your investigation. Ray stays where you
left it. Use `find near more` to continue the last query or Ctrl+C to
cancel. See [search coverage and limits](https://github.com/splativerse/navigator/blob/main/line/neighborhood-search.md).

1. Inspect a neighbor in Spatial. Choose **Fly to** in the navigation
   strip to commit to that system. A flight uses a separate scaled
   Cartesian scene. The strip keeps the route's host visible if you
   browse elsewhere.
2. Choose **Stop flight to** or press Esc in Ray. Wait for confirmation
   of the held position, then exit with `quit yes`. Moving freely after
   stopping does not replace that confirmed position.
3. Relaunch the **home** seed and profile, e.g. `./splat 2612097 --resume`.
   After the view returns, choose **Continue to**. Arrival leaves the
   observer at the destination marker.
4. If you browsed elsewhere, return to the arrival host using its
   signpost or `near HOST`. Select a moon offering **Travel in Ray**.
   Choose its orbit, then open its System map. Choose a point and use
   **Jump here** or **Travel here** if offered. Run `survey` after landing.
5. Exit normally. Launch the original home seed and profile again,
   this time without `--resume`, to restore the landed view. A completed
   crossing stays on disk and cannot be resumed. For another crossing,
   use `near home`, then open a home orbit in Ray.

To record the full exercise on private displays, use a new output directory.

```sh
./splat journey expedition --seed 2612097 --output output/expedition
./splat journey expedition --epoch=-12345.125 --output output/epoch-expedition
```

Use `--epoch` to test a paused physical clock from departure through
interruption, restart, landing and reopening. It accepts the same seconds
as `clock set`. Omit it for authored lighting.

The driver opens a home planet with surface and orbit views. It picks
the nearest common host with a visible signpost, opens the belt, checks
its population and radii, then follows the return sign and reopens the
host. The belt is a catalogue entity. Sampled members have stable IDs
within the belt and retain their ranks as time advances.
A seed without a home planet or a suitable visible match on the first
page stops with an explanation. Try another generated seed in that case.

The driver checks the available views before choosing a moon. It commits
travel with `cross start`, stops in space, exits and resumes under the
same settings. After continuing the crossing it opens the moon and lands
at 22° N, 132° W under authored lighting. At a stated epoch the driver
chooses a day-side landing from the measured primary direction. It compares
survey gravity with the original graph and the value applied by Ray.
Inspect the generator and scene notes in the session logs for substitutes.
The driver exits normally and launches the home seed a third time. It
checks the saved host, body, revision and walking pose against a rendered
frame on the moon. Compare `landing.png` and `reopened.png`.

Compare `navigator.mp4` with the orbit movie to see the investigation.
`display.mp4` spans the three launches. `checks.jsonl` records the chosen
host, belt, moon, saved camera and survey. Each Ray movie has a companion
camera log. The default seed is 2612097. The saved controls 190, 278 and
1797 belong to separate checks.

## Record a crossing

Run `./splat journey exploration --output output/first-crossing` with a new
directory. Follow the [illustrated route and build instructions](../docs/tutorials/meadow-to-moon.md)
to repeat it manually. The test uses the same commands as the terminal.
The outer driver owns the private displays and starts two independent
processes with the same isolated settings. Quitting and launching the
second process belong outside a command file that would exit with the first.

| Evidence | What to check |
| --- | --- |
| `checks.jsonl`, `outbound.jsonl`, `inbound.jsonl` | Step results, decisions, refusals, live camera replies and the structured survey |
| `display.mp4` | Ray window, including loading gaps and restart |
| `navigator.mp4`, `navigator.jsonl`, `panes.jsonl` | Actual private mouse input and browsing. The fixed departure reference is independent of Ray's concurrent camera samples. |
| `meadow-*`, `depart-*`, `resume-*`, `moon-*` | Ray framebuffer movies and camera logs. Compare the last held frame to the first resumed one. Each clip has its own time origin. |
| `profile/sessions/<key>/crossing.json`, `held.png`, `restored.png` | Saved pose and independent framebuffer reads. Check the stars away from both HUD strips. |
| `landing.png`, `reports/survey-*.html` | Passenger capture and five local terrain samples at the same landing |

The session command `survey` also works in a command file on a loaded
surface. The script waits for its report or refusal. The JSON event
separates `terrain`, `camera` and body-wide `properties`. A scene change
during sampling invalidates the result. A watcher requesting a frame
must copy the returned file before its session exits.

Use `cross status` for the committed destination and last stop. Use
`whereami` for live motion. Wait for the saved crossing confirmation
before quitting. The driver checks the moon against the sightline during descent and compares the pose from both processes and both
movies. A successful check does not guarantee physical accuracy of the
substitute terrain or the apparent size of a star.

## Pick and orbit in Ray

To try this by hand, run `./splat 190`, enter `go p8 globe` and wait for
the planet to appear. Press Esc in Ray to free the pointer. Click p8,
then click empty sky. The pointer should disappear. Hold the right
button and drag. The planet should stay centered as you move around it.
Press Esc to free the pointer again. Compare `whereami` before and after
the drag. The eye position and direction should change together.

To record the same actions, install Python Xlib, Pillow, xvfb-run and the
[private display tools](#record-scene-changes). Use a new output directory.

```sh
./splat journey controls --output output/pick-orbit
./splat review output/pick-orbit/controls-*.mp4 --seconds 5 --frames 5
```

The route starts with a free pointer in temporary settings. It runs
an interactive pseudoterminal and directs mouse and keyboard events to
two private displays. Check the first selection in
`events.jsonl` for p8, Ray as the origin and sync off. Compare the first five
`whereami` reports in `checks.jsonl` with the camera samples alongside
`controls-*.mp4`. The test checks aim and distance to `bodyCenter` in
scene units throughout the recording. The height in the address uses
a different reference point and can change during this orbit.

Then try the two checks that depend on a shared session.

1. In Spatial, select p4 while Ray holds p8. Pick p8 in Ray again.
   With both Follow and Sync off, Navigator keeps p4. The last pick
   determines `$selection`. Run `set sync on` to bring both highlights
   to p8 without moving the camera. Compare Navigator's `held` in
   `panes.jsonl` with Ray's `picked` in the camera report. The short
   `navigator.mp4` begins at this part of the check.
2. Open Ray's command panel. Enter `state` in the terminal. Start an
   answer in Ray and press Ctrl+C without selecting text. The question
   ends with no change. Enter `where` in the terminal and recall it
   with Up in Ray. Down returns to a draft. Try Tab after `qui`.
   Both clients give a reminder for `quit`. Only `quit yes` ends this run.

Use `display.mp4` to see Ray's startup, pointer and command panel.
Each recording starts on its own clock. On failure, inspect `session.log`
and `display.log` alongside any partial recordings.

## Record scene changes

Start a fresh process when measuring a change to Ray. On Linux, install
`kwin_wayland`, `dbus-run-session`, `Xwayland`, `xauth` and FFmpeg with
x11grab and libx264. Use a new output directory per run.

```sh
./splat journey --program switches --cold --output output/first-switch
./splat review output/first-switch/p4-first-*.mp4 --frames 3
```

`--program NAME` runs any installed command file in system 190 with
temporary settings and automatic session exit. The virtual compositor
and X server are private to the run. No input goes to your desktop.
`--cold` points the generic, Mesa and NVIDIA caches at new directories
under the output folder. Drivers can also keep state elsewhere. No
existing cache is deleted. Omit it to use the normal cache directories.

To test reuse across processes, keep the Ray cache from the first run
and point the driver at a new, empty directory. From the same checkout
on Linux, run this once after the example above.

```sh
mkdir output/another-driver
XDG_CACHE_HOME="$PWD/output/first-switch/cache" \
MESA_SHADER_CACHE_DIR="$PWD/output/another-driver" \
__GL_SHADER_DISK_CACHE_PATH="$PWD/output/another-driver" \
./splat journey --program switches --output output/reopen
```

Look for `Shaders: cache restored` in `output/reopen/logs/switches.log`.
The byte count records the initial data accepted by Vulkan. A new scene
can still need other pipelines. For a driver-only comparison set
`RAY_PIPELINE_CACHE=0` and choose another output directory. See
[Ray's cache and worker limits](https://github.com/splativerse/ray/blob/main/docs/shader-startup.md).

[The switches program](switches.splat) visits p8, p4, p8 and p4 in orbit.
It records two seconds after each arrival with the navigation HUD. A
standalone `./splat 190 --terminal --run switches --exit-after` on a live
display makes these same clips without the extra display recording.

| Evidence | What it measures |
| --- | --- |
| `display.mp4` | The entire virtual X display at six frames per second, including loading and window replacement. Play this directly. |
| `session.log` | Seconds from launching the session until the recorder received each line. Subtract the time of `> go` from the next matching `Ray shows`. |
| `events.jsonl` | Session events, including loading state and observer samples. |
| `logs/switches.log` | Shader messages requested by this program. Cache detail depends on the Ray build. |
| `p8-first-*.mp4`, `p4-return-*.mp4` and companions | The rendered frames and camera samples at each destination. Review each with `splat review`. |
| `display.log` | Compositor, capture and process errors. Check this and `session.log` if the command exits early. |

The display recorder starts before the session clock. Use the visual
transition and body identity to align recordings. A session acknowledgement
can precede presentation. The last clip can stop before the display recording
ends. Compare the first launch, the first different planet and both revisits
separately. Keep the same system, scale factor and driver when comparing builds.

## Compare camera and spectral settings

Edit profiles in Navigator's **Light** pane. An unsaved draft stays in
the editor. Use `list mappings` and `set mapping vegetation` to request a
validated saved profile. For a hand-authored file use the
[mapping syntax](https://github.com/splativerse/navigator/blob/main/line/README.md#mappings).

The HUD, `whereami` and recent camera logs distinguish the active
`spectralMapping` from an optional `requestedSpectralMapping`. Use `spectralScope` to identify a restricted view and
`spectralFallback` to see why a request reverted to `eye`. Hold pose, light, field of view, focus and exposure fixed
when comparing two runs. Check `exposureMode` and `exposureStops` when
available. Older clips can lack these fields. The camera controls still
need a shared capability description for autofocus, depth of field,
sensitivity, projection, FOV, exposure, HDR, tone mapping and saved profiles.

## Watch orbital motion in Spatial

Launch `./splat 3 --browse`, select Spatial and try the following.

```text
at b2
clock speed 100000
clock play
```

Use `clock` to read the last completed observation. The rate is
simulation seconds per real second. Choose a nonzero value from
−1,000,000 to 1,000,000. A negative value runs the clock backward. The session samples up to four times a second. Use a smaller
rate when a fast orbit appears to jump.

Enter `clock pause` to commit the current instant before travelling,
changing systems or opening Ray. Playback and the rate last for the
current session.

## Step through a sunset or reverse time

From a loaded ground scene, enter `clock set 0` and wait for the physical
scene to load. The sun can move when you switch from an authored view.
Run these commands individually in the terminal or either command palette.

| Command | Effect |
| --- | --- |
| `clock step +1h` | Move forward one hour while paused. Wait for each scene refresh. |
| `clock step -5m` | Move back five minutes to refine the view. |
| `clock speed 600` | Select ten simulated minutes per real second. |
| `clock play` | Start the preview. |
| `clock speed -60` | Reverse at one simulated minute per real second during playback. |
| `clock pause` | Resolve the full scene before a new step or survey. |
| `clock speed 1` | Restore the normal forward rate. |

A step takes signed seconds, or an optional suffix of `s`, `m`, `h` or
`d` (86,400 seconds). The first step from authored lighting starts at
physical zero. `clock reset` restores authored lighting. Speed accepts
nonzero rates between −1,000,000 and 1,000,000. Reversing evaluates
time-dependent samples at earlier instants. It does not undo edits,
camera motion, or local physics interactions.

## Preview a moving sun

Start `./splat 190 --browse`. Use a single light and a ground frame.

```text
clock set 0
go p12 orbit
```

Wait for Ray to open. In a command file use `wait ready` here.

```text
clock speed 3600
clock play
```

Watch the terminator move. One second advances one simulated hour at
this speed. A busy session can skip intermediate instants. Use `clock`
to read the latest confirmed instant. The body frame and camera stay
in place. Ray updates the loaded directional lights and any
anchored sea phases. See [Compare two stars](#compare-two-stars) for
the two-source case.
Supported distant spheres move during playback. A new thermal solution
and regional ice distribution require a full scene update.

Enter `clock pause` and wait for the scene to finish loading before you
measure the environment, travel or quit. The session rebuilds the full
scene at the last confirmed instant and transfers your camera. Closing
the session during preview keeps the previous checkpoint. If a sample
fails, run `clock pause` to return to the last confirmed instant.

`./splat journey epoch` records a restart and six completed preview
frames. Watch the Standpoint night hatching in `display.mp4` and
compare the `motion` events in `restart.jsonl` with
`resolved.png`. Each event pairs the provider's `previewSun` with
Ray's applied values. The renderer serial stays fixed during playback
and changes when the full scene loads.

## Inspect an atlas from orbit

In System, open a body's Standpoint map, select a point and choose
**Inspect site**. The observer stays where you left it. The report
distinguishes a mapped region at the centre, a terrain measurement at a
stated filter size and a whole-body estimate. A coarse cell can straddle
a coast. Its colour alone cannot establish whether your feet would be wet.

```text
clock set 0
set atlas-with-others open
at p12
go p12 orbit
set night on
ray overlay standpoint on
site p12 30.6643472 N 20.9606827 E
tool site-report
```

Navigator hatches night by default when lighting data is available.
Use `set night off` to hide the stripes or `set night on` to restore them.
This preference persists across launches. Ray's overlay is independent.

Run `./splat journey atlas` from a shell for the recorded version in system
190. It toggles night hatching, clicks on the flat map and globe, and
matches both points to the indexed palette supplied to Ray. The first
point also goes through the installed reporting tool. The journey projects
it through the recorded lens and checks the translucent colour in Ray's
window. The two clicks sample different locations. Neither steers Ray.
Review `navigator.mp4` for the clicks, `display.mp4` for the observer,
and `orbit.png` and `overlay.png` for an uncompressed comparison.

The optional terrain executable declares its measurement protocols with
`wind_fetch --forms`. With `SPLATIVERSE_TERRAIN_PROBE` set to its absolute
path, inspect the assembled providers with `sample --schema` in Bodies.
Point support alone permits a centre measurement. A five-point survey
also requires footprint support. Without a compatible probe the graph can
still report physical properties.

## Compare a paused epoch

Run `./splat journey epoch` to record an orbit in system 190. The journey
sets the physical clock to zero, chooses a 40 mm lens with 20 m focus,
advances the time by a quarter of p12’s day,
exits and starts a new session. Compare `zero.png`, `quarter.png` and
`restored.png`. The last two views should have the same camera and primary
direction. Early terrain, cloud motion and exposure can change pixels.

To try it manually, launch `./splat 190 --browse` and enter these commands.
Wait for each new view before requesting the next change.

```text
clock
clock set 0
go p12 orbit
site p12 0 0
clock set 18706.95
survey
clock reset
```

An explicit zero selects the provider's initial orientation. Reset returns
to authored lighting, where a coast may be arranged for sunrise.
`clock set` accepts signed, finite seconds within ±10¹² of the reality
epoch. A change can load a new scene. Finish a crossing and return to the
system being rendered before setting the clock. Simulation time stays
paused during travel, observation and recording.

The session clock carries `explicit: true` when set. Read `epochSeconds`
in the camera and terrain to confirm that Ray applied it. A missing pose
during loading means the new scene has yet to confirm the request.
`timeSeconds` still measures Ray’s local animation. An observer checkpoint
can restore both independently. See the [clock contract](../docs/architecture/world/ADR-107-resolve-the-session-at-a-paused-epoch.md).

## Check ground emission

Run `./splat journey thermal` to search generated systems 109 and 23 for
exposed ground with a predicted peak above 1,900 K. Supply two to twelve
other generated seeds with `--seeds` to change the search. The recording
uses −1 stop for both visible views. Compare `emission.png` and `reflected.png`.
The second view sets the same ground to 0 K as a diagnostic control.
The terrain, light direction and observer should stay fixed.

The journey checks the camera distance against the provider radius and
altitude. It also measures the upper limb directly in `emission.png`.
Across 21 central columns, it finds the transition from dark sky to lit
ground. The camera lens and orientation turn those pixels into angles
from the centre of the body. Compare their median with
`asin(radius / cameraDistance)` in `checks.jsonl`. This check needs
an illuminated edge in frame. It allows three pixels for terrain relief
and sampling at the boundary.

The provider reports uniform heat and absorbed stellar power at normal
incidence in W/m². Ray weights the stellar term by the local radial
incidence and adds thermal emission to reflected light. The survey
reports local temperature and flux. Compare the graph's normal-incidence
radiance with Ray's at 640, 550 and 440 nm in `checks.jsonl`.
These are three samples of an ideal blackbody spectrum. The current model
assumes dry ground in vacuum, one direct light and no heat transport.
The display compresses 10 W/m²/sr/nm into one scene unit. Use the numeric
radiance fields for comparisons.

### Compare three coasts without a display

Build the optional Life profile in Bodies and the Ray and wind_fetch
targets. From the application checkout run the following command.

```sh
python3 -m runtime.coast_compare > coast.json
```

The report compares nine sites in both directions on each coast. It
checks mixed growth on systems 17305 and 5158, an explicitly sterile
liquid coast on 9354, and the host, pool and model palette of the
generated scenes. Add `--journey PATH` to read a completed `regions`
journey. That comparison checks repeated region digests, accepted counts
and the saved visit. A headless sample alone cannot prove visual coverage.

### Compare grass between clumps

Run `./splat journey coast-grass`. Compare the standing view, the 75 mm
detail, the forward and reverse walk, the lamp and the low sun. Inspect
`terrain.surfaceStream.secondaryAccepted` for accepted secondary plants
in the current region. The frame-wide `terrain.scatter.small` counts
small placements submitted to Ray. Compare `sketched` and
`fieldGaussians` during ascent. Neither number measures visible pixels.

## Walk, rewind, fly and return

Use the [Linux sibling build](../docs/tutorials/meadow-to-moon.md#build-the-siblings).
Clone `splativerse/life` beside Bodies and [enable its optional profile](#discover-and-pin-a-generated-coast).
From the application checkout run the following command.

```sh
SPLATIVERSE_HEIGHT_PROVIDER='' SPLATIVERSE_CLOCK_BLEND_MS=148 ./splat journey coast-orbit
```

This is a regression route for the discovered plate coast. The empty
height provider selects that terrain for this command only. With a signed
height field the named coast can still be an approach above open water.
On 17305/p2 the survey reported a camera height of 9,002 m at the equator
and a water depth of 4,208 m. Check the survey before walking. A changed
search winner or a shifted shoreline can require a new surveyed transect.
The journey checks the actual contact and vegetation at each stop.

1. Inspect the bounded search, pin the closest gravity match and walk
   east until the eight-metre footprint includes water. Check the wet
   probes around the dry centre.
2. Walk west through the clearing into the grove. Compare the pool and
   the canopy fractions. Look at `grove.png` and `grove-lit.png` for
   light on the ground and trunks. The automated lamp check confirms
   placement and camera stability.
3. Watch sunset and rewind. Ascend to 5,000 km in the terrain scene.
4. Switch to the provider's globe view. This cuts to a different camera
   and a coarser map. Follow the rotating surface, follow the centre
   without its spin and hold in the system frame. Reverse each step.
5. Switch back to the terrain orbit, fly down, quit and reopen. Compare
   the landed and restored camera, contact and placement identifier. Check
   the saved camera, anchor, reality, revision and clock exactly. At
   the first live sample and both rendered samples the horizontal error
   must stay below one centimetre. Walking physics can settle the observer
   vertically by less than five centimetres before the first report.

`display.mp4` spans the session changes. Each Ray recording has its own
camera log. `checks.jsonl` contains elapsed time and the observations
used for each check. The speed of travel and clock speed are independent.

Use `python3 -m runtime.coast_compare --journey PATH` from the
application checkout for an independent check of the returned survey.

## Walk inland on a generated coast

Start with a [Life-enabled build](#discover-and-pin-a-generated-coast)
and the matching Ray and Looks. From the application checkout run
`./splat 17305 --with biosphere --no-session`. Enter `go p2 coast` or
choose a dry point in the Standpoint map and travel there. Walk or fly
inland, stop and enter `survey`. The launcher supplies the same worker
at every eligible site. The original startup and user settings remain
available when you launch normally.

For a private display and an isolated observer, run these individually.

```sh
./splat journey coast
./splat journey regions --walk-regions --landing 39.26012 -71.0053
./splat journey regions --seed 5158
./splat journey coast-cycle
```

`coast` uses held keys and mouse movement. `regions` verifies a 270°
compass heading, walks west, lands at
320 m, 1.4 km and 4.5 km west of the start, then approaches from the
other direction and restarts. The bounded search must actually find
the supplied seed. It never changes what the generator produces.
Use `./splat journey regions --landing LAT LON` to add a landing at
any supplied latitude and longitude in degrees before the return.
A landing can be over water, where zero accepted roots is expected.
Add `--walk-regions` to continue on foot until three different resolved
regions appear, with a 90 second limit. The route uses ordinary movement
and sidesteps obstructions. The later flight and return are independent
of this check.

Review the transition out of the loading notice in `display.mp4`
before comparing `return-first.png` and `return.png`. The first still
can arrive after a brief gap. Match `recorded-frame` in `return.jsonl`
with the end of `loading 1` and the first local mesh counts.
For an occupied region that was visible at save time,
the first camera sample must already show the home region and any
previously resident small detail. Ray allows up to 1.5 seconds after
the first miss before it reveals a partial view. The journey flags
missing detail even if the later placement digest matches. Distant
shading can continue to refine.

Use `whereami` or `survey` to read `terrain.surfaceStream` in the
event log. `home` identifies the face and cell within the current
host. The nearest accepted entity in this region carries a provider
revision, ID, optional parent, turn and measurements. The nominal
coordinates are local to that chart. Use `ray hud maximum` while walking to match the final eleven
characters to the survey. The region return enables that view briefly.
Read the HUD in `display.mp4`. The clean camera capture excludes it.
Keep the system and host together with the ID.

For a [search across boundaries](#inspect-neighbours-across-a-boundary),
use `surfaceStream.nearby` in an explicit `whereami` or `survey` result.
The HUD and automatic camera logs keep the single-region reading.

| Observation | What to check |
| --- | --- |
| `digest`, `firstId`, `nearest` | Compare at the same host, epoch and location after returning and restarting. |
| `generated`, `released`, `resident`, `pending` | Counts for the resolved page cache. A different `generation` at the same home proves regeneration. |
| `renderGeneration`, `renderRetired` | Independent renderer leaf identity and cumulative retirement count. |
| `accepted`, `supplied`, `omitted`, `limited` | Supported records, delivered records, omissions at the delivery cap and records with scale limits in this page. |
| `failures`, `error` | Failed requests and the latest explanation. A missing page is different from zero accepted roots. |

The display video spans application restarts. The inland and return
movies each have a camera log. Inspect them for changes at region
boundaries and for delayed refinement after landing. Compare the last
survey before quitting with the restored observer in `checks.jsonl`.
The contact comparison repeats the original seven-decimal geographic
query. Walking physics can move the observer a few millimetres, enough
to change that query's final digit.

To match the camera footage to renderer measurements from the same
process, use the camera sidecar and the session's frame log. For example,
from the application checkout, run the following after a recorded walk.

```sh
python3 -m runtime.region_metrics output/walk/orbit.jsonl output/walk/inland-*.jsonl
```

Prefer the session event log (`orbit.jsonl`) when available. It preserves
individual Ray messages. The plain `orbit.log` also works but can lack
some frame records. Keep the matching camera sidecar as the second input.

`samples` counts distinct captured surface frames. `paired` counts the
subset with both renderer interval and GPU measurements. The join uses
scene serial and frame number, including delayed GPU timings. Never mix
a restarted process with the original log, since serials can repeat.
The tool reports p50, p95 and maximum for timings, small-mesh and splat
counts, cache residency and outstanding work. `homes` lists consecutive
resolved region addresses. Use `RAY_LOG_FRAMES=1` on journeys that
do not already request frame logging.

`coast-cycle` runs through sunset, turns towards sunrise during the
paused night, resumes, reverses across dawn and replays the confirmed
epoch. The route then restores the original clock and observer.
Review the night sky separately from the daylight exposure. The
`night-sky.png` check looks up at +16 stops while paused and restores
the previous view. Use `SPLATIVERSE_CLOCK_BLEND_MS=148 ./splat journey coast-cycle`
to compare intermediate lighting samples with default playback.

### Inspect neighbours across a boundary

Choose **Explore → Survey ground below Ray** in Navigator or enter
`survey` in the session. In the field report, open **Other nearby groups**
and expand a plant or a mineral fragment. The closest placement can
belong to a different region than the observer. Use **Camera region** for
page counts and the digest. The nearby search is independent of the
100 m terrain survey, viewing direction and rendered detail.

Read `survey.terrain.surfaceStream.nearby` or the same field under
`terrain` in the live `whereami` reply. Check `complete` first. An
incomplete search can provide an ID but cannot rule out a closer
placement. Compare `searched` with `required` and check `groupsOmitted`.
At a cube corner, `cubeVertex` means three faces meet. A complete search
requires all three regions. Old renderers can report incomplete coverage
there or omit `nearby` entirely.

- `nearest` gives the closest accepted result in the disk. With a complete
  search, an empty `groups` array means the disk has no accepted records.
- `groups` lists one representative per provider label and revision in
  order of increasing `distanceNominalM`. An ID breaks a distance tie.
  The label can distinguish lineages even when two plants look alike.
- `nominalXZ` belongs to the current camera region on the search itself.
  On each result it belongs to that record's `home`. Ray unfolds adjacent
  charts before ranking. The radius is 16 nominal metres, inclusive.
  Distance ignores height and can differ from metres along the ground.

Replay a one-metre walk near a block and a flower on 5158/p3.

```sh
./splat journey revisit --seed 5158 --landing 22.6955622 -151.4135693 --walk-regions
```

This option needs a mixed stand just east of a region edge where the
closest accepted placement belongs to the western neighbour. The route
checks `whereami` against `survey`, walks west across the edge, then looks
back and reads both reports. Compare `contact.png` and `across.png`.
After orbital travel and restart the original group representatives
must still have the same identities, owners and provider facts. Small
changes in observer position can change their distances.
[See the observed result](../docs/reference/milestone-6.md#which-plant-is-closest).

To cross a cube boundary, use either route below. The first is near
the surveyed shoreline at 135° W. On the second the two grids turn
by 90°. Check that both pages remain searchable after the crossing.

```sh
./splat journey revisit --seed 5158 --landing 2.1576240 -134.9999964 --walk-regions
./splat journey revisit --seed 5158 --landing -39.4213827 -124.7110233 --walk-regions
```

To include the third face, walk just south of a cube corner on 17305/p2.

```sh
./splat journey revisit --seed 17305 --landing 35.2643357 45.0000031 --walk-regions
```

Compare the `home` of each group in the two surveys. The camera crosses
from face 0 to 4. A tuft on face 2 stays in range on both sides. The
shortest route to a placement may cross two edges even when its home
shares an edge with the camera region.

To check lighting at the same corner, record the frame log and compare
the first available capture after restart with the settled view.

```sh
RAY_LOG_FRAMES=1 ./splat journey revisit --seed 17305 --landing 35.2643357 45.0000031 --walk-regions --output ../corner
python3 tests/return_light.py ../corner --require-wind
```

The test requires the local weather map at reveal. It measures the
change in mean 8-bit luma over the middle half of the image. With
`--require-wind` it also checks the saved `camera.windTimeSeconds`
against `wind-us` on the first visible submission and verifies that
wind advances again. Omit that flag for recordings made before Ray
saved wind time. Use `--max-change 10` only for a controlled daylight
comparison. A moving shadow can change brightness at a stationary camera.
[See the fixed exposure controls](../docs/reference/milestone-6.md#restoring-a-walk-under-a-cloud).

On windy worlds with movable terrain, `whereami` reports the live
`windTimeSeconds`. This clock keeps running while astronomical time
is paused. Check `terrain.waveClock` before comparing water movement.
Anchored waves can follow the track or astronomical epoch instead.

### When does the ground come into focus?

Record the first approach with an isolated profile and a fresh output directory.

```sh
./splat journey revisit --seed 8946 --landing 21.0566954 -27.3623237 --output output/approach
python3 tests/stand_field/arrival.py output/approach
./splat review output/approach/revisit-*.mp4 --verify --at 9.5 --seconds 3 --frames 12 --sheet output/approach/arrival.png
```

The report checks the film timeline with ffprobe. Zero is the first
sample within 25 cm of the surveyed walking position. Negative times
mean the event happened on approach. The placement, renderer and small
detail observations must match the surveyed home, digest and accepted
count. A missing observation is `null`. The times measure readiness.
Use the film to judge visibility and the contact survey to check support.
If the timing shifts, move the review window around `arrival.filmMs`.
An empty spot inside a populated page can be genuine.

### Revisit a surface entity through orbit

Choose an occupied point with trees and small ground cover on a body
matched by the coast search. For example, visit the flowering herb on
5158/p3 from the application checkout.

```sh
./splat journey revisit --seed 5158 --landing 22.7011208 -151.4149915
```

The journey looks down at the requested point, flies to 350 km, lands
elsewhere to exercise the fine region cache, returns and restarts there.
The first ascent can retire the draw set while leaving the provider
page cached. Check both generations, release counters, accepted count,
digest and nearest record in `checks.jsonl`. Compare `contact.png`,
`revisited.png` and `return-first.png` with the flight and display films.
The test checks identity across visits. It accepts whichever supported
entity was present at first contact.

The [regional population](https://github.com/splativerse/bodies/blob/main/sample/README.md#resolve-a-region-of-established-plants)
includes every established local primary and shoot before delivery.
When inspecting detailed worker replies, compare `facts.population.count`
with the plant rows plus `omitted`. The other page's parent can appear
as a reference. It does not count as another resident. Ray's `accepted`
count can include stones and excludes rejected contacts. A coarse canopy
estimate has no population count.

When Ray prepares grouped meshes, look for `opticalPieces` in the
survey camera and in the restart checks. `groups` counts prepared
parts and `triangles` counts the faces they cover, once per mesh.
The counts must match on return and in the first and settled restart
views. They say nothing about how many instances are on screen.
A scene without these groups can still pass the identity checks.

To measure how many terrain samples determine a drainage route, start
with the [regional terrain study](../tests/terrain_guide/README.md).
Its offline comparisons use the same terminal surveys without changing
the terrain or the saved observer.

For the [horizon sweep](../tests/terrain_guide/README.md#predict-obstruction-by-terrain)
use a sibling Bodies build. For the [material experiment](../tests/terrain_guide/README.md#learn-when-to-move-material)
keep the surveyed heights and gravity inputs together. Both studies
use controlled conditions and leave placement unchanged.

To inspect the site manually, start `./splat 5158 --with biosphere`,
open `go p3 orbit` and wait for Ray. Run these commands one at a time,
waiting for the landing before surveying.

```text
ray lens 44 2 0
ray fly-to 1-plates-sea0.5@22.7011208,-151.4149915,0,0,-89 surface
survey
```

At this revision the root is `growth-1-3516140522879324627`.
`terrain.surfaceStream.nearest.properties` gives its lineage,
`form` (`tuft`), `morphology` (`flowering-herb`) and height in metres.
A nearby shoot can have the same lineage without the flower.

### Check stem spacing across a boundary

Build Bodies with Life and run this from the Bodies checkout.

```sh
ctest --test-dir build -R 'region-seams|looks-stream-replay' -V
```

The two regression pairs each start with a primary contact under
the legacy rule. The tests require one survivor per pair, a minimum
10 cm between primary centres and 18 cm across the boundary when
either plant is a shoot. They also compare canopy IDs at both detail
levels. The supplied ground is controlled. Use the [recorded
walk](#inspect-neighbours-across-a-boundary) for a generated site.

When connecting another renderer, pass the same 36 neighbouring
measurements in `halo` for both exact detail levels. Check
`surfaceStream.rootContactRevision` in the scene receipt against
`surface.json`. Missing revisions replay per-cell placement. Leave
the ring out of sparse surveys where adjacent samples represent
distant plots. See the [results](../docs/reference/milestone-6.md#stem-spacing-across-page-edges).

### Inspect the live ground

With a surface-capable installation, start a session and choose fresh
socket paths if you want to follow it from another terminal.

```sh
session=$(mktemp -d)
echo "$session"
./splat 5158 --browse --with biosphere --no-session \
  --socket "$session/control" --watch-socket "$session/watch"
```

In the session, run `graph walk p3 cloud` to see the current cloud setting
and its origin. Try `go p3 22.753 -151.474`. Wait for the surface to load,
then compare these queries.

```text
graph walk
graph walk here
graph walk here flower
graph walk here shrub
```

The first command follows Navigator's focus. The others follow Ray.
Compare the provider trials and the worker's individual draws in the same
window. Shared stands can carry blooms even when no individual flower
record was sent. A missing proposal for a form only describes that window.
Check the nearby search for omissions before concluding the area is empty.

Run `./splat observe /path/to/session/watch events` with the printed
directory to follow results. A local client can send a newline-terminated
command to the private control socket. Look for `entry.details.walk` on
completed body entries or a separate `walk` event for a ground sample.
The watch endpoint stays read-only.

### Explain a flower and a gap without a window

From the application checkout, build the same prerequisites as the
[stand survey](../tests/stand_field/README.md). Supply a new output
directory and point to the Ray checkout. Reuse the directory for
subsequent queries.

```sh
sh tests/stand_field/run.sh output/stand-survey ../ray
python3 tests/stand_field/explain.py output/stand-survey
python3 tests/stand_field/explain.py output/stand-survey --site gap --details
python3 tests/stand_field/explain.py output/stand-survey --seed 17305
python3 tests/stand_field/explain.py output/stand-survey --seed 9354 --site sterile
```

The first command prepares terrain and the independent reference counts.
The remaining commands resolve fresh placement decisions. No viewer is
required. The default report includes the nearest establishment and
rejection when available. Use `--details` for all returned candidates.
The default 5158 flower disk crosses two pages. Try `--pages 1` to see
an incomplete answer. Only a complete living query can report an empty
disk. The [checks and limitations](../tests/stand_field/README.md#explain-the-decisions)
cover missing Life, subdivision, replay and costs.

### Check a flower and a nearby gap

Build [Bodies with Life](#discover-and-pin-a-generated-coast) and Ray
with the surface selection diagnostic. The coastal survey also needs
Ray's terrain probe. Without `wind_fetch`, the application can open
the orbit but cannot resolve the local wet fraction for seasonal cover.
From the application checkout with Ray configured, choose unused output
directories and run the flights one at a time.

```sh
cmake --build ../ray/build --target ray planet_models wind_fetch
sh tests/stand_field/run.sh output/stand-survey ../ray
./splat journey revisit --seed 5158 --landing 22.7011208 -151.4149915 \
  --gap 22.7011581123 -151.4146900177 2.5 --output output/stand-5158
./splat journey revisit --seed 17305 --landing 39.2835605 -70.9526185 \
  --gap 39.2834431065 -70.9527969360 2.5 --output output/stand-17305
./splat journey sterile --output output/sterile
for run in stand-5158 stand-17305 sterile
do
  python3 tests/stand_field/compare.py output/stand-survey/stand.json "output/$run"
done
python3 -m runtime.region_metrics output/stand-5158/orbit.jsonl output/stand-5158/revisit-*.jsonl
python3 -m runtime.region_metrics --disk output/stand-5158
```

`--gap LAT LON RADIUS` asks for an empty disk in nominal terrain
metres, with a positive radius up to 16. Use it separately from
`--walk-regions`. The flight pauses 20 and 6 m above the walking pose,
visits the gap on both sides of orbital travel, then returns to the
flower for restart. Inspect the [independent census](../tests/stand_field/README.md)
before attributing a gap to the generator. The live search covers
accepted centres. Compare the submitted detail in the matched camera
with the film to see which shapes survive occlusion.

The two routes enable `RAY_SURFACE_SELECTION=1` for the local page.
Journeys with frame logging also save `LEG.resources.json` on each
session. Linux reports observed peak RSS and available per-client DRM
counters sampled every 250 ms. An empty set means no observations.
Keep the output size separate from transient storage. In the timing
report, `renderer` includes consecutive handoffs between movie samples.
Handoff precedes compositor presentation. Use the same device, window
size, capture mode and telemetry for comparisons.

### Watch the same coast through sunset

Run `./splat journey coast-clock` with the same builds as the walk.
The journey uses the site's surface normal and the generated solar day
to bracket the descending horizon crossing, turns towards the sunset,
advances time and reverses through the same interval. It pauses at the
last confirmed sample, returns to the original epoch and heading and
restarts. A ridge or cloud can hide the solar disk before the local
geometric crossing.

Review `display.mp4`, `sunset.png`, `dusk.png` and `rewound.png`.
Each leg in `checks.jsonl` records the clock, Ray frame number,
applied direction, sky axes, neighboring centers and placement count.
Compare successive frame numbers to see how many frames share one
lighting sample. A completed update establishes which sky Ray submitted.
The display movie alone cannot measure physical presentation or how
long the terrain shadow map took to catch up.

To record default blending, run `RAY_LOG_FRAMES=1 ./splat journey coast-clock`.
For an endpoint-only comparison, add `SPLATIVERSE_CLOCK_BLEND_MS=0` to the environment.
Inspect `to.applied.epochSegment` on motion events in `orbit.jsonl`.
It gives the start time, number of intermediate frames and largest
step in simulated seconds. Large arcs, the first sample, moving local
hulls and older renderers can skip interpolation. Default blending lasts 148 ms.
The [clock contract](../docs/architecture/world/ADR-107-resolve-the-session-at-a-paused-epoch.md#images-between-confirmed-observations)
explains how a camera survives interruption.

From the application checkout, run
`python3 -m runtime.clock_metrics PATH --json` with the journey folder
or its `orbit.jsonl`. This groups timings by signed speed, joins delayed
GPU samples to their frames and counts held intervals. The angular step
estimate uses the centre of the lens. It excludes camera motion, lens
distortion off axis and compositor delay. Use `--stall-ms` and
`--pixel-limit` to change the reporting thresholds.

### Adjust the observer

Open **Optics & Light** in Navigator or use the same saved controls from
the terminal, Ray palette or a program. A camera change leaves weather,
lighting and the position of the observer alone.

| Try this | What changes |
| --- | --- |
| `set optics eye` | Soft glare follows visible light from the primary star. |
| `set optics lens` | Adds rays and internal reflections. `set optics clear` restores the original view. |
| `set wet-lens on` | Liquid contact can leave beads on the view, even with Clear. |
| `set windscreen on` | Air motion and liquid encounters drive stereo wind and impacts on audio builds. |
| `set pointer-ease 6` | Ease pointer input over 6 ms. |
| `set clock-blend 148` | Blend short compatible sky updates for up to 148 ms during playback. |

![Clear, Eye and Lens on the same camera, from left to right](../docs/tutorials/figures/star-optics.jpg)

To try this view, launch `./splat 190 --no-session` in a fresh profile.
Use the authored opening time. Enter `go p12 orbit` and wait for the view,
then enter these commands.

```text
set exposure fixed -1
ray lens 24 2 0
ray goto 1-plates-sea0.11@26.3638700,-72.4284593,13000.00,46.30,6.00
set optics lens
whereami
```

Compare `optics.requestedProfile` with `optics.profile`. The first
implementation supports landscape views at zero aperture on the primary
disc path. Other views fall back to Clear. The Eye option is independent
of the eye spectral mapping. Clear, dry and silent are the initial choices.
On a wet lens, small drops cling while larger drops drain at rest.
By 2 m/s of travel relative to the surface, moving drops spread radially.
At higher speeds water leaves narrow trails and the glass clears.
The primary star can glint in the drops even with Clear optics.
Compare a stationary camera in wind
with motion through the same cloud. See the [flight review](../docs/reference/milestone-6.md#how-do-the-drops-move).
Switch the two independent effects off with `set wet-lens off` and
`set windscreen off`. For sound, check `windscreen.supported`, relative
air speed and liquid contact. Audio plays locally and movies remain silent.
If sound is enabled but quiet, check Ray's mute switch in the desktop
volume mixer while the viewer is running.

Set either motion value to zero to disable it. Use `set clock-blend none`
to return to the environment setting or the 148 ms default. A saved
interval (0–200 ms) takes precedence. For a timed view, enter `clock set 0`,
wait for the scene, then use `clock speed 120` and `clock play`.
Use `clock pause` to return to a resolved scene.

### Resize a live Ray view

Use `ray resolution` to see the current pixel dimensions and nearby
sizes aligned to 16 × 16 workgroups. Try `ray resolution 1280 800` to
reduce a 1600 × 1000 view by 36% in pixel count. Width alone, as in
`ray resolution 1280`, keeps the current aspect ratio. The standalone
viewer returns to windowed mode. Query again after a few frames to
check the actual size the desktop applied.

For a larger window at the same render budget, try
`ray resolution 1280 1024 1.5` (1920 × 1536 display pixels) or
`ray resolution 1280 1024 2x` (2560 × 2048). Dragging the window keeps
the scale. Omit the scale on the next resize to restore 1×. Check
`pixels`, `displayPixels` and `scale` with `ray resolution`.

Press **Ctrl+Shift+P** in Ray or type `ray screenshot` to save a PNG at
render resolution without the HUD. Set `ray.screenshotDirectory` in
your profile's `config.json` to an absolute path to override the default
Screenshots folder under Pictures. The PNG's EXIF Software identifies
the Ray build. ImageDescription contains compact JSON with the recorded
frame, camera settings and planetary address when available.

### Measure input at different clock rates

Mouse look and right-drag orbit combine pointer events once per frame.
Ray applies the full turn by default. Try `set pointer-ease 6` live.
Use `set pointer-ease none` to follow Ray's local preference again.

Use 0 to disable it or 1–20 ms for the averaging window. Ray weights
pointer movement by elapsed time. A reversal or release settles the
remainder immediately. The setting leaves keyboard movement alone.

On foot, the camera interpolates between 120 Hz physics steps. Flight
integrates movement over elapsed time each frame. In superhero mode,
changes in speed and direction ease with time constants of 140 ms on foot
and 350 ms in flight. The separate `SPLATIVERSE_CLOCK_BLEND_MS` setting
above affects previews of the moving system.

Use `./splat journey flight-input` to compare a 96-pixel right drag and
its reversal at 40 and 240 Hz, followed by forward and backward flight.
The replay compares immediate and 12 ms eased input with time paused
and at −120×. Read the radius, heading error and displacement in the
moving target's frame. The two key holds are timed independently.
Inspect drift after braking separately from the distance back to the
starting point. The latter includes differences in key hold duration.


Run `SPLATIVERSE_CLOCK_BLEND_MS=148 ./splat journey coast-input`. The
private display receives the same mouse sweep and a short walk out and
back at requested event rates of 40 and 240 Hz. The clock starts paused
then runs at 60×, 600×, 3600× and −3600×. Frame logging is enabled for
this journey. Qt may combine multiple events into one accepted batch.

Compare the heading, distance, error on return and motion after release
in `checks.jsonl`. The timing fields join accepted pointer batches and
GPU measurements by scene serial and frame number. The delay from the
oldest accepted event to the camera sample excludes device polling and
physical scanout. A missing timing measurement has no value.

### Find forest and stones on the same planet

Run `./splat 5158 --with biosphere --no-session` with Life installed.
Enter `go p3 orbit` and wait for the planet. Try each of these in order.
The first view faces inland above a forest. The second looks over sparse
woodland. The last lands a few metres from a stone among grass tufts.

```text
ray goto 1-plates-sea0.5@10,-152,550,225,-9
ray goto 1-plates-sea0.5@22.6988859,-151.9988498,416.05,147.30,-38
ray goto 1-plates-sea0.5@22.6991780,-151.9990597,0,0,-20 surface
survey
```

In `terrain.surfaceStream`, check `renderResident` before interpreting
`groups`. Each group counts accepted instances with the same provider
labels. A nearby tuft can be the nearest item even with hundreds of chips
on the page. Check for `layer` values `block` and `chip`. A missing
receipt means this inspection is unavailable. At altitude
`canopySurveys` and `canopyFailures` count requests completed and failed
during the session. They cannot identify individual trees.

For a recorded comparison run `./splat journey woodland`. The route uses
private settings and records an approach, shore, walking view, return
and sterile ground. In `checks.jsonl` look for `Distinguish the two canopy
mixtures`. The inland region should have mostly compact crowns and the
open hillside mostly poles. Both should include other forms. Compare
[the measured stands](../docs/reference/milestone-6.md#two-stands-with-384-trees-each)
before interpreting tree counts as canopy cover.
Pair the forest and revisit camera logs with
`woodland.log` and the bare walk with `bare-ground.log`. Compare the
[review results](../docs/reference/milestone-6.md#operator-review).
To check for a flash after twilight, run
`python3 tests/woodland_light.py OUTPUT --max-overshoot 50` from the
application checkout, replacing `OUTPUT` with the journey directory.
This uses FFmpeg and the shore camera log to find the first overhead
frame. The limit allows 50 luma levels above the settled view on this
route. [Compare the two exposure modes](../docs/reference/milestone-6.md#daylight-after-an-instant-jump)
and review the clip for changes in detail as well.

To visit the bare control yourself launch `./splat 190 --with biosphere
--no-session` and enter `go p12 26.3638710 -47.3892361`.

The last two woodland stops share a terrain page. In `survey` check
`terrain.surfaceStream.nearby`. At the first pose a block lies inside
16 nominal metres. At the next, `go p12 26.3634125 -47.3883793`,
only chips occur within that radius. Check `complete` and `groupsOmitted`
before interpreting a gap. A page group can still contain blocks.
The block group reports `placement` as `relief-1`. With a complete
terrain profile, `sizeModel` reads `bank-1`. The estimated maximum
thickness comes from the highest uninterrupted rise on four short
lines from the cell centre. It gives no travel distance or age.
[Compare sizes](../docs/reference/milestone-6.md#what-fits-below-a-bank) or view
`bare.png` and `gap.png` with the [survey map](../docs/reference/milestone-6.md#where-do-boulders-collect)
or [rebuild the map](../tests/block_field/README.md).

### Inspect a narrow crown

Launch `./splat 17305 --with biosphere --no-session` and enter
`go p2 orbit`. Wait for the view, then issue each command separately.
Allow the flight to finish and hold for at least 3.6 seconds before
sampling `whereami`. Keep wind running.

```text
set exposure fixed 0
ray goto 1-plates-sea0.34@35.2643382,44.9794830,2430.04,90,-24
ray fly-to 1-plates-sea0.34@35.2643363,44.9970466,1777.05,80.91,-23.02
ray fly-to 1-plates-sea0.34@35.2643359,44.9990643,1638.90,71.29,-21.84
ray fly-to 1-plates-sea0.34@35.2643382,44.9794830,2430.04,90,-24
```

At the second hold compare the upper right ridge with the
[measured crops](../docs/reference/milestone-6.md#why-the-hillside-looks-like-posts).
For a separate close inspection start at the third hold and enter
`ray fly-to 1-plates-sea0.34@35.2645182,44.9997259,1570.93,71.35,1.65`.
Look at the crown of the slender tree at centre. Compare the placement
digest when available. The count of sketched roots can stay the same
even when one root requires two splats.

For the coastal comparison launch seed 5158 with the same options,
enter `go p3 orbit` and repeat the fixed exposure command.

```text
ray goto 1-plates-sea0.5@22.6955622,-151.4255693,715,90,-24
ray fly-to 1-plates-sea0.5@22.6955622,-151.4155693,182,90,-23
ray fly-to 1-plates-sea0.5@22.6955622,-151.4135693,65,90,-21
ray fly-to 1-plates-sea0.5@22.6955622,-151.4255693,715,90,-24
```

### Measure distant shadows

Run the [automated flight](../tests/shadow_range.py) in the application
checkout with the same private display and recording tools as the
other GPU journeys. Both terrain routes need Ray's `wind_fetch` probe
beside the renderer. Building the `ray` target alone skips the probe.
Choose a new output directory for each run.

```sh
cmake --build ../ray/build --target ray wind_fetch
python3 tests/shadow_range.py --output output/shadows
RAY_LOCAL_SHADE_ONLY=1 python3 tests/shadow_range.py --leg stand --output output/local
RAY_SHADE_BUDGET_MIB=1024 python3 tests/shadow_range.py --leg stand --output output/capped
```

The first flight climbs from 845 m to 5,200 m on 190/p12. Compare the
`horizon.png` views and then check the return to the bend in both films.
The second leg checks the two terrain sites on 5158/p3 before flying
over the ridge. Use `--leg ridge` to run that leg alone.

Run the two controls separately. The first disables the outer map.
The second caps only the budget used to decide whether the expanded
maps fit. Check `admission` for the reserve and the decision, and
`innerRadiusMPages` for actual local coverage. The cap leaves the
physical device and other allocations alone. A missing driver budget
also selects local coverage.

For a mesh and an analytic solid, run
`python3 tests/distant_cast.py output/casters` from the Ray checkout
on a Vulkan display with Pillow installed. Look for a blue strip east
of each object where it blocks the red sun. The higher sun shortens
both strips. In the moving sequence, the red sun must illuminate the
previously covered patch when the box crosses the gap. Verify the
opposite shadow from the blue light as well.

Run two additional checks from Ray, each in a new output directory.

```sh
python3 tests/crown_receiver.py output/crowns
python3 tests/shade_refusal.py output/refusal
```

The first needs NumPy and Pillow. Compare `mask.png` to `before.png`,
`across.png` and `back.png`. The sampled centre stand should darken
then recover. The control should stay lit. The second needs Pillow
and enough memory for the outer shadow map. It simulates failure
of the staging map, resizes the window, switches scenes and retries
on the same device. Keep the logs and the three settled views.

For a physics body, run `python3 tests/body_receiver.py output/crossing`
from Ray with NumPy, Pillow and Vulkan. The camera holds one crown at
the same apparent size at 245, 250, 255 and 300 m. Compare the coloured
pixels in `detail-255.png` with the blue map samples in `rays-255.png`.
The falling cube should darken the crown and move on. Each row in
`lit-255.jsonl` brackets one numbered capture with two body positions.
Run the same command with `--review` to check the saved series offline.
[See all four distances](https://github.com/splativerse/ray/blob/5dd4283e/docs/physics.md#how-far-does-a-falling-box-cast-a-shadow).

[Compare the pictures](../docs/reference/milestone-6.md#shadows-from-placed-objects).

In `checks.jsonl`, compare frame interval and GPU time for distinct
recorded frames. Each `workerMsRadiusMPages` triple reports background
work in milliseconds, supported radius in metres and contributing
pages. The wide comparison expects a device that can allocate the outer
map. If only local shadows are available, use the local control. A large
radius alone cannot tell you whether a given object casts a visible
shadow. [See the comparison](../docs/reference/milestone-6.md#distant-shadows).

### Follow a casting page after eviction

Use the [shadow test prerequisites](#measure-distant-shadows) and
the generated biosphere provider. Run the same flight twice.

```sh
python3 tests/shadow_range.py --leg revisit --output output/revisit
RAY_LOCAL_SHADE_ONLY=1 python3 tests/shadow_range.py --leg revisit --output output/revisit-local
```

Both runs start over 5158/p3, fly west, climb to 44 km and return.
The test tracks the starting terrain page `5,53156,24544`
using Ray's [page trace](https://github.com/splativerse/ray/blob/main/docs/scene-format.md#follow-one-page-into-the-shadow-maps).
In `checks.jsonl`, compare the four entries under `sources`.

* `visible` is the current page level and `level` supplied the installed
  map. Zero means individual instances. A larger level groups a wider area.
* `local` and `wide` show which maps received the page. A wide map is
  optional. If both runs report zero for `wide` throughout, check the
  memory budget in `revisit.jsonl` before drawing conclusions.
* `copied` identifies the rendered frame that installed the map.
  `lag` counts land updates since submission. The test checks 150
  consecutive rendered frames ending at each observation.

The [recorded example](../docs/reference/milestone-6.md#did-the-same-trees-cast-the-returning-shadow)
compares these observations with the movie. The check also requires
the original page digest and newly generated provider and renderer
pages. A matching picture alone cannot establish eviction.

### Watch a ridge shade the valley

Start `./splat 5158 --terminal --no-session --with biosphere`. Run
these commands in order and wait for the globe to appear.

```text
clock set 78000
at p3
go p3 orbit
```

```text
set exposure fixed 0
ray lens 24 25 0
ray goto 1-plates-sea0.5@-20.7354319,-117.7168237,4000,305,-11
```

The high point on the left catches the sun. The snow on the valley
floor at lower right is in shadow. Enter `clock set 64000`. After
the new scene loads, repeat the lens and address commands. The sun
now clears the ridge. [Compare the two views](../docs/reference/milestone-6.md#a-ridge-above-the-snow-basin).
Check the terrain independently at either epoch with
`site p3 -20.7216197354 -117.7297489049 within 2880 filter 2 landscape`.

### Watch the sun clear a ridge 19 km away

Run the optional flight and compare its images with a terrain profile.
Both steps use Ray's `wind_fetch` target. The profile also needs NumPy.
Use a new output folder for each flight.

```sh
cmake --build ../ray/build --target ray wind_fetch
python3 tests/shadow_range.py --leg valley --output output/valley
python3 tests/terrain_guide/valley.py output/valley --probe ../ray/build/wind_fetch
```

The valley check records two clips. `shade-valley` descends to the
snow at 20,000 seconds. `sunlit-valley` records the return at 24,000
seconds. Each clip has its own camera log and timing check.

To explore it yourself, launch `./splat 5158 --no-session --browse --with biosphere`.
Set cloud cover to zero for this comparison. The generated cloud layer
can obscure the entire valley from above. The terrain keeps its natural
height. The session uses the same body as the previous ridge.

```text
state p3.cloud 0
clock set 20000
at p3
go p3 orbit
wait ready
set exposure fixed 0
ray lens 24 25 0
ray goto 1-plates-sea0.5@0.8393631,-138.4440155,11769.51,42.845,-17.944
```

Look across the valley, then descend with
`ray fly-to 1-plates-sea0.5@1.0472127,-138.3657052,2880.80,132.847,2.5`.
The camera is about 43 metres above the snow. Run `clock set 24000`
and wait for Ray. The sun appears above the ridge. Repeat the overhead
`ray goto` to see which slopes now catch direct light. Use `undo` to
restore the generated cloud cover. [Compare the views and both profiles](../docs/reference/milestone-6.md#a-ridge-beyond-the-local-survey).

For a [closer look at sunrise](../docs/reference/milestone-6.md#when-does-light-reach-the-snow),
repeat the overhead view at 21,500, 22,000, 22,250 and 22,500 seconds
before restoring cloud cover. Use `clock set 21500`, then `wait ready`
and repeat the exposure, lens and overhead address commands. The snow
on the left brightens between the middle two views.

### Follow a forest shadow from above

Start `RAY_LOG_LAND=1 ./splat 190 --no-session` with the preserved p12
preview. Leave the biosphere provider disabled for this historical
comparison. Once the orbit appears, enter the following commands one
at a time. Let each flight settle for four seconds.

```text
set exposure fixed 0.5
ray goto 1-plates-sea0.11@28.5144256,-57.6773183,844.52,162.18,-38.93
ray fly-to 1-plates-sea0.11@28.515,-57.675,938.6,169.9,-31
ray fly-to 1-plates-sea0.11@28.526,-57.675,1450,170,-26
ray fly-to 1-plates-sea0.11@28.5144256,-57.6773183,844.52,162.18,-38.93
```

Compare the sunlit clearing to the shadow on the outside of the
forest bend, then compare the first and last views. For an 800 × 600
capture, use `ray lens 18.324 6 0` before the first jump to match an
82.25° horizontal field of view. Check the lens with `whereami` when
using a different aspect ratio. Ray logs the supported radius and
number of pages contributing splats each time it builds a light map.
The map follows existing detail, so the radius changes as pages arrive.
The farthest stands can still change shape as the camera advances.

### Follow a stand as individual crowns merge

From the application checkout, record the same climb and descent
without turning the camera. Use a new output directory for each run.

```sh
python3 tests/shadow_range.py --leg crowns --output output/crowns
```

Watch the lower half of `shade-crowns-*.mp4`. The two stands on
opposite sides of the centre used to change abruptly on ascent near
4,560 and 4,800 m. Check the return and the pauses too. The route
holds exposure and the primary direction fixed. It checks camera
positions and matches the film to GPU times. Visual continuity still
needs frame comparison. Look for `mapped 1` in `crowns.log` between
the recorded frame numbers if the whole patch changes together.

To fly it by hand, start `./splat 190 --no-session`. Enter the first
four commands and wait six seconds before the climb. Pause at the top
for two seconds before the return.

```text
set exposure fixed 0.5
ray lens 24 6 0
ray hud off
ray goto 1-plates-sea0.11@28.5144256,-57.6773183,3800,140,-18.5
ray fly-to 1-plates-sea0.11@28.5144256,-57.6773183,4900,140,-18.5
ray fly-to 1-plates-sea0.11@28.5144256,-57.6773183,3800,140,-18.5
```

[See the measured transition](../docs/reference/milestone-6.md#when-crowns-merge-into-stands).

### Compare mineral ground and frozen water

Run `./splat journey fragments` to visit the preserved dry world 190/p5
and the frozen sea 10/p13. This also works with Bodies built with
`-DLIFE=`. Each visit lands, drops a lamp, turns back to the same
fragments, looks down with a 180 mm lens and rises 800 m.

On 10/p13 the journey also flies to three times the body's radius from
its centre, descends to the 800 m viewpoint and returns to walking height.
Compare `frozen-sea.png` and `frozen-sea-return.png` with the orbit movie.
The first fragment, placement digest and walking position should agree.

To explore it yourself, start `./splat 10 --no-session`, enter
`go p13 0 0` and run `whereami`. A new visit uses
`1-plates-sea1-r2949805`. Restoring an earlier save can yield
`1-plates-sea1` with the old 6,371,000 m radius. Keep the same scene
directory when upgrading. Use the address from your running session
for subsequent flights.

Compare the light, grain and ascent movies with `checks.jsonl`.
`terrain.surfaceStream.fines` gives the share and nominal diameter
for the current cell. Compare the 1.5 mm grain diameter with the
estimated pixel footprint. Grains are filtered material. Blocks and
chips have geometry and the underlying surface supports the walker.
The scene receipt's `fragmentShape` field identifies the Lithos form and
its assumptions. On a repeat visit compare the first accepted ID, nearest
dimensions and `terrain.surfaceStream.digest`. Changing the meshes should
change `terrain.scatter.id` while keeping the placement records stable.
Check the scene receipt for `surfaceStream.dryGrade` before comparing
placements across builds. Revision 1 uses the measured slope of each dry
cell. That can change the placement digest. Legacy resources use the
broad relief estimate. During ascent, compare the film with the camera
log. The first coarse page can show blocks and shadows after the small
instance count reaches zero. A direct arrival there can omit the detailed
digest. Land before comparing individual IDs.
See the [matched frames](../docs/reference/milestone-6.md#native-rock-and-ice-shapes).
For a closer look at [shadows during ascent](../docs/reference/milestone-6.md#how-long-do-the-ice-shadows-last),
run this from the application checkout with Pillow installed and a new output directory.

```sh
python3 tests/shadow_range.py --leg ice --output ice-review
```

The camera rises from 100 to 400 m while the lens changes from 30 to
120 mm. Compare the two PNGs around the point directly below the camera.
The test follows that point as the lens changes. Look for the same pattern
of blocks and shadows. In `checks.jsonl`, a gain of 1 means the original
pattern kept its contrast. A flat image scores zero. The intermediate
240 m and final 600 m views show the transition and the remaining fade.

The separate command `./splat journey sterile` visits 9354/p6, requests the biological profile and checks
that an explicitly sterile liquid coast has no generated vegetation.
This last control requires the Life build. The mineral and ice sessions
run without that profile.

### Measure emitted near infrared

At the hot viewpoint in system 109, try the following commands.

```text
clock set 0
go p4 orbit
```

Once the terrain is visible, request a saved profile.

```text
set exposure fixed -5
set mapping near-infrared
whereami
survey
```

The saved range maps 700–1,000 nm onto 450–640 nm. Inverting it at the
Light pane's RGB primaries gives about 953, 856 and 724 nm. Compare
the survey's `emissionRadianceWm2SrNm` below the camera and the graph's
peak temperature at normal incidence against Planck's law. In a tilted
view, the centre of `infrared.png` sees a different point. The journey
intersects the camera axis with the reference sphere and predicts the
displayed pixels there using fixed exposure and gamma 2.2. Local relief
can shift the intersection slightly. This image isolates ground emission.
Reflected light, atmosphere, the star and distant objects are excluded.
The Light pane previews incident starlight independently.

At an explicit epoch, use `site BODY LAT LON` to check the ground at
either point without moving the camera. For dry ground in vacuum the
summary gives kelvin. Run `tool site-report` for the incidence, emitted
flux in W/m² and temperature, with the assumptions behind each reading.
The journey sets the clock to zero, checks both locations and exports
the second one. An authored lighting direction may differ from the star
direction at a physical epoch.

Request `set mapping vegetation` to see how a band profile falls back.
Use `set mapping eye` and `set exposure fixed -1` to restore the visible
comparison. The journey verifies both changes without reloading terrain.

## Inspect a debris belt

Start `./splat 3`. Switch to Spatial and inspect the belt before
asking Ray to visit its largest member.

```text
clock set 0
at b2
go b2 orbit
wait ready
whereami
clock set 12000000
wait ready
whereami
```

Each dot in Spatial represents a weighted sample. Selecting one
identifies its belt. Ray places up to 16 spheres near the focused
member's local origin, preserving the physical separation and
individual diameters. Most of them will be too small to resolve.
The focus is a sphere with an estimated reflectance. No landing
action is offered. The reported optical depth is the mean normal
geometric cross section per unit annulus area for objects at least
one kilometre across. It omits finer debris and dust.

In a Cartesian view, `whereami` reports the focus as `body` and the
session keeps the belt as the enclosing entity. Both `position` and
`bodyCenter` use scene units. Subtract the centre from the position,
take the length, subtract `bodyRadius` and multiply by `metresPerUnit`
for metres above the reference sphere. Such a view has no geographic
address or terrain height. Save its full pose for recovery.

`./splat journey debris` searches systems 3 and 7, compares Navigator’s
sample with the provider and checks the local positions and diameters
against Ray's loaded spheres. It advances by one eighth of the first
member's orbital period and repeats the comparison. A renderer without
a canonical frame can still supply the diagram through the provider.

Build the Bodies `debris-ray` target with the other providers. At each
epoch the journey converts the camera to parent-frame metres, measures
geometric optical depth along the segment to the near face of the focus
and checks a complete vertical crossing against the normal depth. The
query estimates the aggregate cross section of the catalogue. The
rendered representatives remain individual opaque spheres. To inspect
a different segment from the Bodies checkout, try

```sh
build/bin/system 3 | build/bin/debris-ray b2 star 0 -4e11 0 0 1 0 0
```

The result distinguishes a miss from an unsupported vertical profile.
See the [provider contract](https://github.com/splativerse/bodies/tree/main/modules/debris)
for the frame, inclination model and omitted particles.

## Compare frames at a moon

Launch `./splat 334 --browse`. Enter these commands one at a time.
Wait for the view to finish loading after each step.

```text
clock set 0
go p1.m2 globe
clock frame translating
clock step +60
clock step -60
clock frame inertial
clock step +20
clock step -20
```

| Frame | What stays fixed as time steps |
| --- | --- |
| `world` | The original scene coordinates, which may change their relation to the system when the scene reloads |
| `focus` | Position and aim relative to the spinning body |
| `translating` | Offset from the moving centre and orientation in the system axes |
| `inertial` | Position and aim in the system frame, so the body can leave the view |

Changing mode at a paused epoch preserves the current view. Translation
and inertial hold currently use paused steps on distant bodies. The
provider must supply a physical origin and basis. A binary's translating
primary supports translation only. Use `clock frame world` to detach.

`./splat journey frame-step` checks all three attachments, reverses
each step and reopens two saved sessions. Compare the moon's surface
features, illumination and position against the physical vectors in
`checks.jsonl`. Navigator's browsing selection can reopen at a different
scope from Ray's observer. Eye adaptation can change brightness after a
reload even when the pose and lens agree.

## Follow a rotating body

Use `clock frame focus` to stay above the same part of a distant body as
the physical clock changes. Use `clock frame world` to hold the camera
in the same scene coordinates instead. The initial mode is world.
Navigator selection can change without changing the camera's reference.

For a reproducible example, launch `./splat 334 --browse`. Set the time
and open the globe.

```text
clock set 0
go p3 orbit
```

Once the camera is live, enter `clock frame focus`. After confirmation,
enter `clock set 87879.176`. The camera moves through space with the
rotating body. Its position and orientation relative to the surface are
preserved. Lighting can change. Quit normally and reopen `./splat 334`.
Return to `clock set 0` to recover the opening pose. Then try
`clock frame world` and advance by the same interval to see the difference.

To follow rotation between those steps, set `clock speed 20000` and
enter `clock play` while still attached. The session requests up to four
snapshots per second. Compare the camera and sphere in `motion` events.
The observer moves with the sphere. Its local light updates with its
orientation. Neighbouring bodies stay at the loaded scene epoch. Enter `clock pause` to update the whole scene
and save the new viewpoint on normal exit.

Attaching requires a paused physical epoch and a resolved, rigid focus
with the same size and scale across the step. A surface camera already
uses its own body coordinates. Changing bodies detaches the camera.
Pause before detaching. Detach before clock reset. An incompatible
transform or an unconfirmed frame cannot replace the saved attachment.

`./splat journey attachment` discovers a rotating focus and records both
processes with adaptive eye exposure at zero stops. Compare `following.png`
with `paused.png` for brightness continuity. Watch `display.mp4` across
the pause as well. A temporary change of lens can escape the still images.
Use `RAY_LOG_DEVICE=1` to see a successful gain transfer in `bind.jsonl`
when the same device, focus, illumination and camera qualify. Restart
opens a new device and adapts again.

Compare `paused.png` and `restored.png`, then compare
`attached.png` and `world.png` at the same epoch. The checks include
body-relative offsets in metres, view directions, lens and projection.

## Inspect a gas envelope

Run `./splat journey envelope` to search systems 334 and 406 for a
resolved jet spacing and an orbit view. To explore the reference case
yourself, launch `./splat 334` and enter the following commands.

```text
at p3
values p3 envelope-jet-spacing
site p3 column
clock set 0
go p3 orbit
wait ready
whereami
clock set 87879.176
wait ready
whereami
```

The interval is about a quarter of the rotation period. Orbit framing
also changes, so the scene's turn angle alone does not measure the
spin. The journey compares the compiled and applied axis, angle,
radius and scale at both times. It checks the RGBA digest against a
separate compilation from the catalogue, then captures the result.
Look for the two `initial-envelope` and `later-envelope` clips and their
camera logs. The journey checks each recorded scene and pairs its
distinct frames with GPU timings.

Check the interval between clips on 334/p3 and the ringed 1224/p5 from the application checkout.
Give each run a new output directory.

```sh
RAY_LOG_DEVICE=1 ./splat journey envelope --output output/orbit
python3 tests/envelope_exposure.py output/orbit
RAY_LOG_DEVICE=1 ./splat journey envelope --seeds 1224 10542 --output output/ring
python3 tests/envelope_exposure.py output/ring
```

The checker locates both settled views in `display.mp4` by matching
the planet texture against the two Ray recordings. It measures a patch
on the lit side and reports the first changed frame, the peak and the
settled value. It fails above 20 levels of overshoot on a 0–255 scale.
Add `--baseline PATH` to compare another recording at the same camera,
light and epochs. Keep the full output directories. The display samples
six frames per second and can miss shorter transients. A compatible
jump on a retained device logs `Retained focus exposure gain` in
`envelope.jsonl`. A cold launch has no prior gain.

A ring can stay in the scene across a clock change if its radii and
decoded texture are unchanged. The pole and incident light direction
can drift by about 0.057° each. A different light strength, camera or
map needs a new exposure. If the two reference frames look too similar
to identify both holds, the checker reports inconclusive evidence and
exits with an error. Keep the original film for inspection.

In `checks.jsonl`, inspect the two reference samples under
`sample.targets[0]`. The `bodies.column-*` observations describe one
atmospheric level. On 334/p3 its pressure stays unknown at both times.
The **Global envelope** section of `site p3 column` gives a separate
estimate of the bulk radius, RMS eddy speed and jet spacing. The speed
describes the scale of motion in the model. It gives no local wind
direction. Compare the full records in `details.column.envelope` and
`details.column.fields` in the terminal's JSON output. Older samplers
can omit the envelope. Grounded hosts retain the reasons for inapplicable
readings in JSON without adding a section to the text.

[Supplying a pressure reference](https://github.com/splativerse/bodies/blob/main/sample/README.md#atmospheric-pressure-reference)
allows a column estimate without enabling a landing.

To compare the ice calculation at two latitudes on a generated world,
run `./splat 704 --terminal --no-session`.

```text
site p2 column 80 0
site p2 column 0 0
```

Look for **Seasonal ice trial**. At 80° north, all 24 steps of the
climate year support a calculation. At the equator the water fraction
exceeds the model's 1% limit. The missing estimate tells us nothing
about whether the sky is clear. Try 276/p1 at 70° north to see a
partial result. Each test assumes land at sea level within the nearest
10° latitude band. The peak uses the accepted steps only.

With `--json`, read `entry.details.column.fields["bodies.column-seasonal-ice"]`.
The climate solver supplies its own pressure for these trials. Its
seasonal steps have no session timestamps. [Compare four worlds](../docs/reference/milestone-6.md#can-generated-climate-supply-the-parcel).

For the **Epoch ice** row, stay on 704 and change the clock.

```text
clock set 0
site p2 column 80 0
clock set 12957624
site p2 column 80 0
clock set 0
site p2 column 80 0
```

Expect 0.331 kg/m² at step 10, 0.078 kg/m² at step 22 and then the
first result again. This [separate calculation](../docs/reference/milestone-6.md#when-does-the-model-predict-the-most-ice)
aligns the climate year with the primary star's direction. A rejected
step stays unavailable. The JSON field `bodies.column-epoch-ice` counts
steps from zero. Run `python3 tests/epoch_ice.py` for both planets.

To inspect the whole planet, start `./splat 704 --terminal --no-session`.
The same commands work in Navigator's Session.

```text
clock set 36000
site p2 column zones
site p2 column 80 0
clock set 12957624
site p2 column zones
clock set 36000
site p2 column zones
```

Read `details.column.fields["bodies.column-regional-ice"]`. On this
world the count in `value` is 12 on both dates. Look at individual
`zones` to see the season change. At 80° N, `iceKgM2` falls from
0.330596 to about 0.07833 and returns on rewind. From 30° S through
30° N, `none` explains why the model cannot estimate the supply. A
known dry trial would have an available mass of zero. A missing field
has no latitude rows. The command keeps the current site and camera
and adds no clouds. See the [regional comparison](../docs/reference/milestone-6.md#regional-ice-across-a-season).
Run `python3 tests/regional_ice.py --output /tmp/regional-survey` with
a new directory to keep the complete reports.

To try a bounded scenario, start a separate `./splat 278 --terminal --no-session`.
These edits are inputs for an experiment. They are not observations of
the generated planet.

```text
site p7 column
state p7.level-pressure 100000 Pa
state p7.level-radius 64000000 m
site p7 column
state p7.level-temperature-min 240 K
state p7.level-temperature-max 250 K
state p7.level-water-fraction-min 0
state p7.level-water-fraction-max 0.002
site p7 column
```

The first result is unknown. Once pressure and radius are both present,
the estimate is 351.21 kg/m² above the reference. The last query adds
a temperature range and 0 to 200 Pa water vapour partial pressure.
A zero lower bound is meaningful. Omit either endpoint to leave that
range unknown. No condensation or wind follows from these values alone.

At 240 to 250 K the ice saturation ratio spans 0 to 7.33. This crosses
one, so the available evidence allows gas on either side of equilibrium.
Try changing one input at a time.

```text
state p7.level-water-fraction-min 0.001
site p7 column
state p7.level-temperature-max 280 K
site p7 column
```

The first edit raises the lower ratio to 1.32. The second places part
of the interval outside the [ice curve](https://github.com/splativerse/bodies/blob/main/sample/README.md#ice-saturation-at-one-reference-level).
The comparison becomes unsupported. The vapour pressure range remains
100 to 200 Pa.

With `--json`, read `entry.details.column.fields`. The enclosing
`column` records the host, frame, time, reality and catalogue revision.
This is a spherical reference. It does not replace the last selected
ground site or move the observer. A geographic query such as
`site p7 0 0` still requires ground.

### Test ice saturation during ascent

Start an isolated `./splat 5775 --terminal --no-session` and try the
following controls. The first query leaves the reference unknown.
The second has enough information for one level. The third adds a
hypothetical dry carrier with molar mass 2.3 g/mol and a gas constant
to heat capacity ratio of 0.28.

```text
site p5 column
state p5.level-pressure 100000 Pa
state p5.level-radius 65650000 m
state p5.level-temperature-min 240 K
state p5.level-temperature-max 250 K
state p5.level-water-fraction-min 0.0001
state p5.level-water-fraction-max 0.0002
site p5 column
state p5.level-molar-mass 2.3 g/mol
state p5.level-dry-exponent 0.28
site p5 column
```

At the reference the ratio is 0.132–0.733. The lift reports `above`
because at least one higher sample has a lower bound greater than one.
Set the lower fraction to zero for `possible`, then the upper fraction
to zero for `dry`. With `--json` read the nine `levels` under
`entry.details.column.fields["bodies.column-ice-lift"]`. Missing carrier
properties leave this observation unknown. The
[paired test](../tests/ice_lift.py) runs both worlds from temporary
profiles and restores the original intervals after changing the water
bounds. See the [comparison](../docs/reference/milestone-6.md#how-far-would-a-parcel-have-to-rise).

The base map is at the model's bulk radius. Its pressure and local
weather remain unknown. The estimated band spacing uses an assumed
wind speed. Cloud colours and storms use a fixed map. Navigator offers
an orbit and omits surface travel. Ray receives a textured sphere.
`distant.spheres` describes up to 16 loaded spheres with the focus
first. Multiply a radius by `distant.metresPerUnit` only when the
scene supplies that scale. A loaded sphere can be outside the frame.

### Inspect a generated dry mixture

Start with `./splat 276 --terminal --no-session`. Set the water and
temperature bounds, then inspect the gas, ascent and retained ice.

```text
clock set 36000
state p1.level-temperature-min 240 K
state p1.level-temperature-max 250 K
state p1.level-water-fraction-min 0.001
state p1.level-water-fraction-max 0.002
site p1 column
state p1.level-molar-mass 28.0164 g/mol
site p1 column
state p1.level-dry-exponent 0.2853967980905571
site p1 column
```

The first report derives both gas readings from the initial ground
mixture. Stating just the mass leaves the exponent unknown. Different
mixtures can have the same mass. The third report states both readings
at full precision and reproduces the first ascent.

In structured output, check `origin` and `validity` on
`bodies.column-molar-mass` and `bodies.column-dry-exponent`.
The origins are `follows` for derived readings and `stated` for supplied
ones. A separate pressure level needs its own composition. Older
providers can omit either field.

Run `python3 tests/ice_lift.py --controls controls.json --mixtures mixtures.json`
to check the [mass controls](../docs/reference/milestone-6.md#where-does-the-dry-gas-mass-come-from)
and four generated mixtures. To see the optical result, use the deck
journey prerequisites and a new output directory.

```sh
./splat journey carrier --output carrier-run
python3 tests/ice_carrier.py carrier-run
```

The two [recorded descents](../docs/reference/milestone-6.md#how-does-the-gas-change-ascent)
use a wetter parcel at epoch zero. The journey checks that the same
ice, optical maps and local reading reach Ray. The comparison registers
seven camera holds and reports pixel differences for the stills and
decoded movies. The clear control has only a still.

### Render regional ice

For [the one-second comparison](../docs/reference/milestone-6.md#crossing-a-climate-step),
run `python3 tests/season_step.py` in the application checkout with
the regional flight prerequisites. The test finds the next boundary,
takes six fixed-exposure views and writes `comparison.png`,
`changes.json` and `checks.jsonl` alongside the recording.

For the [live comparison](../docs/reference/milestone-6.md#ice-during-live-playback),
run `python3 tests/season_play.py` under the same conditions. To try it by
hand on 704, use the regional settings below with `clock set 343705`.
Open `go p2 globe`, wait for a camera sample and enter `clock frame focus`.
Use `clock speed 1` and `clock play`. After 343708 seconds, change to
`clock speed -1` until the clock reads below 343707. Enter `clock pause`.
Compare the two `motion` fields `sheet` and `applied.distant.spheres` for
the focused body. The coarse image digest changes twice. The detail
digest stays fixed. Older engines can use the paused steps.

The sampler and scene exporter can share regional ice pixels across
processes. Use `SPLATIVERSE_ICE_CACHE=off` to compare a fully regenerated
answer. With an isolated `XDG_CACHE_HOME`, run the
[Bodies example](https://github.com/splativerse/bodies/blob/fd1a6d5/modules/weather/README.md)
with `SPLATIVERSE_ICE_CACHE_TRACE=1` to see each hit or miss on stderr.
The coarse field depends on all latitude budgets. Fine pixels can survive
a pressure edit while the spacing changes. Recheck the local refusal
and wind phase even when both images match.

Start `./splat 704 --terminal --no-session` with fresh settings. In the
terminal or Navigator Session, select the supported climate latitudes
and give the experiment a wind and an extinction coefficient.

```text
clock set 36000
state p2.level-ice-source regional
state p2.level-east-wind 25 m/s
state p2.level-ice-extinction 0.25 m2/kg
site p2 column zones
site p2 column 80 0
site p2 column 0 0
at p2
go p2 globe
```

The first query reports the 19 trials. The northern probe is supported.
At the equator the renderer omits an unsupported source. Look for
`supplyStatus` and `none` in the sheet probe to distinguish it from a
physically dry parcel. With a globe open, try the following sequence.

```text
clock set 12957624
clock set 36000
state p2.level-ice-extinction 0 m2/kg
```

Pause after each command to inspect the result. The mass distribution
changes, returns on rewind, then becomes transparent. The last change
keeps the water inventory. Use a fresh session for a [single source
band](#render-a-seasonal-ice-band). Mixing the two sources is unsupported.

Run `python3 tests/region_flight.py` from the application checkout for
the [recorded comparison](../docs/reference/milestone-6.md#regional-clouds-in-ray).
The test uses a private display and settings. It writes the control,
band and regional films, their camera logs, a comparison image and
`checks.jsonl`. Use `--regional-only` to inspect the optical field,
rewind and shadow without repeating the two control flights.
Both polar comparisons check each recorded moving pose at its reported
progress. Look for gaps over 5% of the journey and errors above one
millionth of the body radius or of a unit camera axis.

### Render a seasonal ice band

Start `./splat 704 --terminal --no-session` with a fresh settings directory.
Select the 80° north climate zone on p2. The trial estimates how much
ice a rising parcel could retain. You supply the equatorial drift speed
and extinction per kilogram.

```text
clock set 0
state p2.level-ice-latitude 80 degree
state p2.level-east-wind 25 m/s
state p2.level-ice-extinction 2 m2/kg
site p2 column 80 0
site p2 column 0 0
at p2
go p2 globe
```

Look over the north pole. Both probes share the same source and peak depth.
The equator is outside the band. Its local optical depth is zero even
though its own ascent trial is unsupported. Try `clock set 12957624`
to resample half a year later, then `clock set 0` to rewind. While the
clock runs, Ray moves the current pattern. The seasonal mass updates when
the scene resolves at a paused time. The layer applies to the globe view.
Local terrain clouds have a separate source.

Choose one latitude in 10° steps. Omit the explicit parcel inputs described
below. A missing wind leaves a positive, absorbing stock unresolved.
An explicit zero wind holds the pattern still. Zero extinction gives
the base globe. No layer appears on an unsupported seasonal step.

Run `python3 tests/zonal_ice.py` to check both directions and the rejected
case. With a graphics device and recording tools, run
`python3 tests/zonal_flight.py` for the [paired orbital comparison](../docs/reference/milestone-6.md#can-one-climate-zone-supply-a-visible-layer).
The test aims the camera at the pole, travels toward the sunlit side of
the band and holds there. The output includes a clear control, an ice
movie, frame logs and `comparison.png`.

For seasonal bands the east wind refers to the body's equator. The
detail scale is shared across the year. In the ice run, compare
`boundary-2591868507.png` and `boundary-2591868508.png`. The camera
stays fixed while one second elapses across a season boundary after
100 orbits. The ice inventory changes. The cloud pattern should advance
by one second of wind. The test compares both frames and the phases
reported by Ray and the graph, then rewinds.

### Watch a suspended ice layer

Run `./splat journey layers` with a graphics device, recording support
and Pillow. It uses temporary profiles. Compare `p5-clear.png` with
`p5-before.png` for the giant and `p1-clear.png` with `p1-before.png`
for the grounded world. Each control keeps the existing cloud picture.
Only the extra layer becomes transparent. The two `ice-*.mp4` clips
have matching camera logs. Follow phase in `checks.jsonl`, then
compare the day and rewound views with the original.

For an interactive comparison, repeat the 5775 example above with its
original positive water fractions. Then enter

```text
clock set 0
state p5.level-east-wind 150 m/s
state p5.level-ice-extinction 6 m2/kg
site p5 column
go p5 orbit
```

Wait for the view, then enter `clock frame focus`, `clock speed 3600`
and `clock play`. The camera stays attached as the light changes.
Use `clock pause` and wait for the full scene before `clock set 0`.
In `whereami`, find p5 under `distant.spheres`. Compare its
`sheet.phaseRad` and `sheet.rgbaSha256` with the column report at
the same epoch. The phase changes and the source mask stays fixed.
Zero extinction removes the extra layer. Missing properties leave
the estimate unknown. The same provider works for `go p1 globe` on
276 with the [second set of inputs](../runtime/layers.py).

### Compare winds at two heights

Run `./splat journey shear`. The giant and the ocean world use the
[deck inputs](#fly-through-a-cloud-deck). Each starts with an unknown
column. The journey supplies a parcel and an eastward wind of 150 m/s.
It then holds the top half still on the giant and moves it west at
90 m/s on the ocean world. These are prescribed winds relative to
the rotating body.

Compare `p5-rigid.png`, `p5-shear.png` and `p5-rewind.png` at 14,400 s.
The corresponding p1 views use 1,800 s. Open the `-across.png` images
for a closer view. Each movie advances time continuously in the focus
frame. In `checks.jsonl`, compare the applied phases with the provider,
then check the shadow against an independent integration along the
light path. [See the measured differences](../docs/reference/milestone-6.md#what-changes-when-the-upper-wind-differs).

To try it in the [5775 session](#watch-a-suspended-ice-layer), pause
the clock, set the epoch and read the first column. Then change only
the upper wind.

```text
clock set 14400
site p5 column 12 52
state p5.level-upper-east-wind 0 m/s
site p5 column 12 52
```

With no upper input the entire sheet follows the lower wind. With
zero the upper phase stays at zero as time passes. The profile's
four fractions run from low to high. Each pair shares one wind.
Check `whereami` for `upperPhaseRad` in the loaded sheet. A thin
sheet or an older renderer can use only the lower wind. Read the
adapter's `shearReason` when the requested split cannot be drawn.

### Bend a shared cloud outline

Run `./splat journey flow` for the [two wind cases](#compare-winds-at-two-heights).
Compare `p1-shear.png` with `p1-flow.png` and their `-across.png` views.
The first moves two copies of the map. The second moves one outline,
letting the winds sweep fine structure through it. The movie records
the second mode. Rewind must restore the same outline and shadow.

After setting both winds in the preceding example, try

```text
state p5.level-ice-deformation 1
site p5 column 12 52
whereami
```

The setting ranges from zero (rigid shared outline) to one (full
bend). Leaving it unset retains independent motion of both copies.
Check the applied sphere's `sheet.flow` against the column observation.
An older renderer can fall back to the two copies.

### Measure aerosol scattering

Run `./splat journey haze`. The first comparison holds the observer
one kilometre below a layer that extends from 8 to 20 km above the
pressure reference. Compare `p5-clear.png` and `p5-absorbing.png`.
The slanted sunlight crosses the layer once. Compare the measured
and expected transmission in `checks.jsonl`. Next, compare the two
`p5-limb-*.png` views labelled absorbing and scattering. The extinction
stays fixed. The movie adds moving ice below the haze and the journey
checks both layers after rewind. The same sequence runs on p1.

To reproduce the scattering case after supplying the pressure and
radius in the [giant session](#watch-a-suspended-ice-layer), set

```text
state p5.level-haze-base 8000 m
state p5.level-haze-top 20000 m
state p5.level-haze-extinction 3.5 m2/kg
state p5.level-haze-red 0.5
state p5.level-haze-green 0.75
state p5.level-haze-blue 1
state p5.level-haze-fraction 0.0001
site p5 column
whereami
```

Allow each live scene change to finish. The fraction gives suspended
mass divided by atmospheric column mass. The last three colour inputs
give single-scattering albedo. Inspect `bodies.column-haze` and the
sphere's `veil`. Setting the fraction to zero explicitly clears the
layer. Missing inputs leave its presence unknown.

### Let a parcel rise

Run `./splat journey slip` to compare the same two planets using
the [ascent model](../docs/reference/milestone-6.md#how-fast-does-the-upper-layer-fall-behind).
The lower wind stays at 150 m/s. The comparison gives the faster
changing world seven days and the other seventy days. Open the
two `ice-*.mp4` recordings to watch the subsequent motion. To plot
the central crops and their absolute difference, run
`python3 tests/wind_comparison.py JOURNEY_DIRECTORY comparison.jpg`
from the application checkout with Pillow, NumPy and Matplotlib.

To try a seasonal source, start a fresh `./splat 704` session. Use
the first reading as a control, then change only the slip fraction.

```text
clock set 0
state p2.level-ice-latitude 80 degree
state p2.level-ice-extinction 2 m2/kg
state p2.level-east-wind 25 m/s
site p2 column 80 0
state p2.level-ice-slip 1
site p2 column 80 0
go p2 globe
```

Look for **modelled upper wind** and the number of contributing
profiles. Zero slip couples the two halves. One lets the rising parcel
keep its axial angular momentum. Values between zero and one interpolate.
Use either a slip fraction or a stated upper speed. Supplying both
gives a reason for refusal in the column report. A positive sheet
needs a resolved profile for this estimate.

### Compare particle sizes

Run `./splat journey particles` for a [fixed-camera comparison](../docs/reference/milestone-6.md#does-particle-size-change-the-view)
on 5775/p5 and 276/p1. Compare each world's `-clear.png`, `-coarse.png`
and `-before.png` in that order. The last view starts the clock replay.
The ocean world's water fractions are 0.003 and 0.006 in this journey.

To try it in a fresh session, start with the 5775 ascent above, keep
its positive water fractions and leave `level-ice-extinction` unset.
Retain half the available mass, then increase the particle count eightfold.

```text
clock set 0
state p5.level-east-wind 150 m/s
state p5.level-ice-retained 0.5
state p5.level-ice-particles 1000000 1/m2
site p5 column
go p5 orbit
```

After the first view appears, enter

```text
state p5.level-ice-particles 8000000 1/m2
site p5 column
```

Compare **Modelled ice supply**, **Reference vertical optical depth**
and **Ice sheet peak optical depth**. The supply stays fixed. In the
equal-sphere approximation the radius halves and both depths double.
The reported peak belongs to the coarse map. A local probe can be clear
even when the mean is positive. Missing retention or particle count
leaves positive supply unresolved. A zero fraction alone removes all ice.

### Estimate wind from ascent

Start `./splat 704 --terminal --no-session` with fresh settings and enter

```text
clock set 36000
state p2.level-ice-source regional
state p2.level-ice-extinction 0.25 m2/kg
state p2.level-wind-source ascent
site p2 column 80 0
site p2 column 0 0
at p2
go p2 globe
```

Compare the northern ice with the gap at the equator. Look for
`ascentWind` under `bodies.column-ice-sheet`. The estimate assumes
co-rotation at the pressure reference and conserves angular momentum
as the parcel rises. East is positive. To repeat the flight with a
stated wind, replace the source line with `state p2.level-east-wind
SPEED m/s` using the signed `speedMps`. Supplying both is ambiguous.
With neither, positive ice depth lacks a wind. Use `0 m/s` for still air.

With no graphics device, run `python3 tests/column_delivery.py` to
compare the terminal with direct sampling. It checks the airless
10/p9 control and distinguishes a stated westward speed from an estimate
on 704/p2 and 5775/p5. When also using `level-ice-slip`, inspect
`driftRadiusM` for the height where the two lift calculations meet.

Run `python3 tests/ascent_wind.py --output wind-replay` from the
application checkout with an unused output directory to compare both
sources. It changes season, rewinds, measures a shadow and starts
a separate session for the stated speed. Compare `ascent.png`,
`restored.png` and `stated.png` with the readings in `checks.jsonl`.

### Fly through a cloud deck

Run `./splat journey deck` to descend through ice above the ringed
giant 5775/p5 and the ocean world 276/p1. Each flight starts with
an unknown column. The journey supplies the missing parcel properties
in a temporary profile and holds time at zero. It uses a wetter parcel
on p1 than the drift test does so several pressure levels contain ice.

For [a comparison using ascent](../docs/reference/milestone-6.md#how-fast-does-the-whole-layer-drift)
run `./splat journey deck --wind-source ascent --output wind-deck`.
The original route still uses 150 m/s eastward on both worlds.

In each recorded column, open `fields["bodies.column-ice-stock"].cases`.
Each case reports nine adjusted levels. Read `pressurePa`, `riseM`,
`temperatureK` and local `iceMassFraction`. The `iceKgM2` entries
sum to the parcel's suspended mass per unit area. Changing the starting
water changes where ice first appears. For the lower stock case,
open `fields["bodies.column-ice-sheet"].profile` to inspect the
sampled interval. Its four `fractions` give the share of the vertical
optical depth in each equal height interval, starting at the bottom.
The surrounding sheet's ratios describe a uniform fallback.

In the matching camera record, look up the body by ID under
`distant.spheres`. The applied `sheet.radiusRatio`, `sheet.thicknessRatio`
and `sheet.fractions` describe what Ray loaded. An older engine can
use the uniform interval. A single icy sample cannot establish a
width, so a thin sheet can lack both thickness and fractions.

Watch `ice-p5-*.mp4` alongside its camera log. Compare `p5-approach.png`
and `p5-horizon.png` for the view along the top and underside.
The flight stops above the reference sphere on both worlds. The giant
has no landing site. Repeat with the p1 files to compare a different
radius and a thinner band.

To inspect the rotating field from the interactive example above, try
`site p5 column 12.11435 52.10520`. The coordinates specify a direction
in the body frame. This query leaves the camera in place. Without
coordinates the probe uses zero latitude and longitude.

In `checks.jsonl`, compare the inferred transmission from eight probes
along the light path with the measured ratio between the shadowed
and clear views. Both use the same camera, clock and fixed exposure.
The comparison uses the central 8 × 8 pixels and allows six percentage
points for filtering, compression and display quantisation.

To compare how much light reaches a camera at different heights, run
the optional NumPy test from the application checkout.

```sh
./splat journey deck --output output/deck
python3 tests/deck_profile.py output/deck
```

This checks the loaded profile and [compares direct transmission](../docs/reference/milestone-6.md#what-is-inside-the-cloud-deck)
with an independent integration through the pressure samples. Each JSON
line describes one world. Read `results` by viewing direction, angle
and optical depth. The calculation holds lateral depth constant.
Use `--derive-missing` only to estimate fractions from archived
observations that predate the profile.

## Compare cloud openings and shadows

Record the controls with the ordinary launcher in separate output
directories. Repeat with the candidate build using new directory names.
Keep the two worlds, epoch and exposure fixed.

```sh
./splat journey deck --output output/base-deck
./splat journey flow --output output/base-flow
# After recording the candidate deck and flow
python3 tests/deck_contrast.py output/base-deck output/new-deck
python3 tests/deck_openings.py output/base-deck output/new-deck
python3 tests/deck_columns.py output/base-deck output/new-deck
python3 tests/deck_columns.py output/base-deck output/new-deck --film
```

All three scripts need NumPy, Pillow and SciPy. The first measures stripe
contrast at two scales. The second requires matching source maps,
camera holds and clear images. It reports the overlap of the darkest
tenth of the reference overhead image with the candidate at the same
cutoff. Dark patches approximate openings on these bright decks.
Transmission errors are fractions of clear light. Check the full
shadow alongside the centre reading, then review motion and rewind in
the flow recordings. [See the two depth trials](../docs/reference/milestone-6.md#does-redistributing-cloud-detail-through-depth-help).

`deck_columns.py` follows the local vertical projected by the camera.
Check `upper` for bars above the bright opening in the underside view.
The frame numbers locate the middle of the stationary holds. By default
the script reads lossless stills. With `--film` it checks the camera timeline
and decodes those exact movie frames using ffprobe and ffmpeg.
It requires two complete, passing journeys with matching poses and source maps.

`Excess` measures how much more contrast persists along a column than to
either side of it. A lower value can also mean lost detail. Compare the
column and horizontal band RMS, the gain in matching detail and the
[pictures at the same pose](../docs/reference/milestone-6.md#do-cloud-columns-line-up-with-the-local-vertical).
Blank values indicate too little contrast to normalise. This score has
no universal pass threshold.

`Peak` follows tilted stripes too. It measures the strongest agreement
between strips 48 rows apart after shifting the lower strip by up to
24 pixels either way. `ShiftPx` gives that offset in the rectified image.
Positive values mean the lower feature lies to the right. A fall in
`Excess` with little change in `Peak` can mean the bars simply tilted.

To check whether the source already contains the pattern, run this
from the application checkout with a C++20 compiler and sibling
Bodies and Latentverse sources.

```sh
python3 tests/deck_source.py output/base-deck --curvature 0 .08
```

Use `--bodies` and `--latentverse` for other source directories. The
diagnostic rebuilds a temporary tile reader and verifies both tile hashes.
For each world compare the `thin` and `profile` JSON records against the
same underside still. The first concentrates the column at its mean
height. The second integrates it through the pressure quarters at
`--steps 16` samples each. Zero curvature reproduces the original
alignment. Other values test a hypothetical bend offline.

Compare `opacityPeak` and `pngPeak` together with `correlation` between
the two patterns. The image calculation holds coarse depth fixed and
omits lighting and display effects. The independent shadow calculation
uses all eight logged light probes. Compare `predictedTransmission` with
`recordedTransmission` from the actual run. See the
[matched views and assumptions](../docs/reference/milestone-6.md#can-a-bend-hide-a-cloud-column).

To vary the local cloud height, use the same base recording and a
second directory. Run these commands from the application checkout.

```sh
./splat journey deck --taper 0.5 --output output/local-deck
python3 tests/deck_openings.py output/base-deck output/local-deck --taper
python3 tests/deck_columns.py output/base-deck output/local-deck --taper --film
python3 tests/deck_contrast.py output/base-deck output/local-deck --taper
python3 tests/deck_source.py output/local-deck
```

The journey accepts a maximum fractional reduction from 0 through 0.75.
The comparison flag allows only the addition of this setting. It checks
both source maps and all camera holds. The journey counts frames between
the local base and top and checks the light path against eight directed
column readings. Keep the offline bend and the pressure-only comparison
on the base recording.

For an existing single-wind ice profile with a fine tile, try
`state p5.level-ice-taper 0.5` on p5. Inspect the local bounds in the
column report and the active sheet in `whereami`. A stated zero requests
the full height. Omit the property for the ordinary profile or before
using a separate upper wind. See the [matched views and limitations](../docs/reference/milestone-6.md#where-does-a-cloud-start-and-end).

If the candidate stopped at the second world's transmission discrepancy
after recording both descents, append `--diagnose-shadow` to the
contrast or opening command to inspect
the measurements. The command still exits with a failure status.
Use a complete passing run as the baseline.

## Compare two stars

Run `./splat journey binary`. The journey searches systems 406 and 16
with the companion provider enabled. Use `--seeds` to search another
set of 2–12 generated systems. It needs mapped airless ground and an
observer position where the companion shines beyond the primary's
terminator.

Compare `primary.png` and `both.png`. The control asks the same Ray
build to render the same view with the supplemental directional form
withheld from the adapter. It retains the terrain probe. Compare the
two scene files to see exactly which input changed. The journey checks
physical flux, direction, the applied display colour and strength,
shadow mode and the change in brightness within the disc.

Then follow eight `motion` updates in the two-source run. At each
instant the adapter submits both lights together. Ray must complete
a frame with both directions and strengths before the session accepts
the new time. Compare `paused.png` with `both.png` to see the change
after a full scene reload at the last confirmed instant. The observer
remains in the same position relative to the body.

For a manual inspection launch `./splat 406 --with companions`.

```text
set exposure fixed 6
clock set 0
site p1.m1 -0.6753568 110.0095554
go p1.m1 -0.6753568 110.0095554 orbit
wait ready
survey
```

The camera in the recording then looks straight down from an altitude
of 2.3 body radii. The site reports physical irradiance before attenuation.
Scene intensities preserve relative visible strength at a display gain
chosen by the adapter. The second light contributes direct illumination
and local hard shadows. Climate and ground heating still use the primary
alone. The [companion model](https://github.com/splativerse/bodies/blob/main/system/README.md)
uses a wide circular orbit. Omitting `--with companions` retains the
original system and its separate observer saves.

## Measure atmospheric transmission

For a fixed reference, `survey` reports `terrain.zenith` in the event
log. Its direct transmission and diffuse estimate use a unit source
overhead. Ground reflection can illuminate a volume. It must scatter
again to return as skylight. In vacuum the three diffuse values are zero
and transmission is one. The signed-epoch `expedition` run checks this
at the airless moon and compares the source direction and angular radius
with the graph. A finite stellar disk can soften a shadow even in vacuum.

Run `./splat journey atmosphere`. It searches systems 16 and 5 for
a dry surface with a measurable gas column and a separate case beyond
Ray’s optical depth limit. Use `--seeds` with 2–12 generated systems
to change the sample. The fallback check runs when such a case exists.

Compare `column.png`, `half.png` and `absorption.png`. The first edit
halves surface pressure. The second adds optical depth in the red band
alone. The camera stops walking after landing so ground contact cannot
move it between measurements. Exposure, lens, pose and primary direction
stay fixed. The journey compares the survey with the rendered inputs,
integrates the path to the top of the atmosphere independently and
measures the sky in the saved pixels.

To try the pressure edit in system 16, run these commands in order,
waiting for the first view to settle before turning off walking.

```text
set exposure fixed 0
go p3 surface
ray walk off
survey
state p3.pressure 1.34291 bar
wait ready
survey
```

The [molecular model](https://github.com/splativerse/bodies/blob/main/system/atmosphere.md)
assumes one scale height. Ray uses three visible bands. Unknown absorption
remains unknown in the graph. The preview reports when it uses zero.
The red absorption control uses a deliberately exaggerated test spectrum.

## Float a reference solid

Run `./splat journey flotation` to test a small solid on an open ocean.
The search starts with systems 66 and 10. Use `--seeds` to choose another
set. The route requires a complete liquid sea with an available lighter
solid reference, an eligible physical radius and a renderer advertising
`planet radius-sea-full` and `local-solid box`. A partial
sea needs a separate surveyed placement. A frozen sheet supports contact
on its top surface.

The recording folder contains the generated graph rows, a private
`resources/` directory, the session log and the measurements. The program
places a 60 × 12 × 60 cm diffuse slab 25 cm above mean sea level at the
equator and prime meridian. Its density comes from `sea-solid-density`.
This is a reference specimen. Its presence says nothing about whether
ice would form or survive at that point.

1. Compare the body, Standpoint and `site` results at the anchor. Check
   the camera, hull and gas column against the body's radius. The
   `-rMETRES` suffix on the terrain token distinguishes placements made
   on the physical sphere from those made on a reference sphere.
2. State zero wind and compare the mean submerged volume fraction after
   settling with the ratio of solid to liquid density. Look for the
   separate density, volume and mass in `terrain.dynamics.bodies`.
3. Set wind to 4 m/s, select physical time zero and start `clock play`.
   Each of twelve `motion` events carries a completed frame. Check the
   applied wave time and the hull contact time against the session epoch.
   The solver's local age advances in fixed steps. Changing scenes
   releases a fresh specimen. Pausing reloads the fully resolved scene.

For the moving slab, inspect `contactPlane` in the frame diagnostics.
Ray clips the hull against the same filtered wave plane used for
displacement. The correction is local to one moving hull on the open
sea. Distant water, grazing rays and fixed scenery keep their existing
intersection rules. A sequence of explicit epochs describes snapshots. Drag uses the
still-water approximation for those samples. For an advancing wind or
animation clock, Ray can resolve the normal velocity of the wave plane
under a partially wet hull. The fluid current remains unknown in both
cases. From the Ray checkout, run `python3 tests/sea_drag.py NEW_OUTPUT`
to inspect the wind-clock samples and bounded impulse. These controls
exclude melting, fracture, wakes and transport by currents.

## Compare sea phase and wave response

Run from the application checkout with compatible sibling builds of
Bodies, Navigator and Ray, including Ray's `wind_fetch` target.

```sh
./splat journey shoreline
./splat journey shoreline --seeds 16002 23
```

By default the journey searches systems 10 and 707 for a complete
frozen ocean and a liquid coast. Supply 2–12 generated seeds to try
other candidates. The two sites can be on different worlds in one
system. A search with no qualifying pair stops with its provider
records intact.

Follow the route in `display.mp4`. The recorded checks compare graph
rows, Standpoint facts, offered destinations, the rendered frame, the
five-point survey and a point query. The camera should hold during site
inspection. The frozen ocean should have a surface view with no coast,
and a wave request should explain why ice rules out open water. Only
that refusal and its expected process status are accepted. The liquid
study compares a wind of 9 m/s with calm air at the same water point.
The journey then applies each observation and compares the rendered
spectrum with the report. Inspect `wind-9.png` and `wind-0.png` alongside
the movie to distinguish the first coarse terrain from the settled view.

Compare `matte.png` with `solid.png`. The first run withholds the
solid reflection capability from the adapter. The second applies the
refractive index and the assumed isotropic slope at identical camera
settings. The full ice cover remains stationary. No wave spectrum or
buoyancy is attached. To try rougher ice in system 10, enter
`state p13.sea-rms-slope 0.06` before `go p13 surface`. The reference
preview uses 0.015 per axis. Neither setting is a local measurement.

The final step checks the sampled depth before flying to the probe.
It requires more than one metre of water. If the coast is too shallow,
choose another seed pair. Inspect `immersion.png`, `floating.png` and the
windy capture `floating-epoch.png`. Both timelines in `checks.jsonl`
record mass, volume and submerged fraction. The ball travels forward
after release. At each step the test calculates the spherical cap below
the applied plane using `hullCenterWorld`, `atWorld` and `normalWorld`.
In calm water the settled ball should displace its mass in liquid.
Bottom contact can support part of the load in shallows.

Each hull samples the last sea packet. The solver filters short waves
by hull size before tilting and moving its local water plane.
`terrain.dynamics.bodies[].waves` reports the applied plane and
`sigmaM` when resolved. Lakes and unavailable packets use mean level.
A paused wave can support a stationary tilted hull. The model assumes
still-water drag and omits currents, wakes and orbital fluid velocity.

To try this in system 23, open `go p4 coast` and wait for the scene.
Use the chart centre and offsets recorded by the study for this coast.

```text
state p4.wind-latitude 42.054345
state p4.wind-longitude 131.4098924
state p4.wind-east 900
state p4.wind-north 0
state p4.wind-toward 65
state p4.wind-speed 9
wait ready
survey
state p4.wind-speed 0
wait ready
survey
```

The chart stays fixed as the camera moves. Set both offsets or omit
both to sample the centre. The bearing points downwind. Ray checks
the wet cell and traces five upwind bearings on a 32 m grid. The
Gaussian-weighted distance limits the wave spectrum. A clipped distance
is a lower bound. The survey identifies dry or invalid points and the
open-water fallback. One spectrum currently applies across the scene.

To choose a site manually, select a point on the Standpoint projection
or globe and choose **Inspect site**. The same query works at a prompt.
For example, use these commands in a generated system 10 session.

```text
site p13 0 0
go p13 surface
wait ready
survey
```

`site` uses the browsed host's graph, including edits. Its point is the
radial projection at the requested angles and session time. `survey`
joins Ray's displayed body with rendered terrain. A body can have a
known liquid phase while its exact shoreline is unknown. The probe
in a wind report uses Ray's approximate coast. These three observations
are useful together because each records its scope.

On a walk, inspect `survey.terrain.walkSupport` to see what holds the
observer up. A grounded walker on `mesh` or `object` has physical contact.
`safety` identifies the temporary fallback plane. Use this object's
`clearanceM` for eye height. The outer `survey.clearanceM` measures
the filtered ground or static water and can differ on steep terrain.

Over a sea, read `survey.terrain.center.waves` for the last submitted
wave sample. Check `status` first. Calm water can report `available`
with zero height and slopes. Frozen water reports `frozen` without
inventing values. `heightM` is displacement from mean sea level and
`slopeEast` and `slopeNorth` are dimensionless. Save `clock`, `seconds`
and the camera address with the result. The sample excludes unresolved
roughness and pixel filtering. Floating objects sample a second, hull-sized filter.

When Ray’s CPU probe is installed beside the selected engine, `site`
can also measure the corresponding built-in terrain at a 2 m filter
without opening a Ray window. The result under `sample.shoreline`
describes the projected terrain and reference radius. A dry measurement
there leaves the physical coverage estimate unchanged. Set
`SPLATIVERSE_TERRAIN_PROBE` to an empty string to omit this optional
provider. Lakes, terrain edits and external height maps are outside
its scope.

### Inspect a footprint

Start `./splat 190` and compare these three queries.

```text
site p12 27.694 -86.873
site p12 27.694 -86.873 within 100 filter 2
tool site-report
site p12 27.694 -86.873 within 100 filter 16
tool site-report
```

The centre is dry. The next two queries hold the radius at 100 m
and vary the width in metres used to filter terrain. In the reference
system this changes the count from two wet points to one. Choose
**Sample 100 m radius** on a selected map location for the 2 m survey.
These actions leave the camera where it is.

`tool site-report` saves the last successful inspection as an HTML
table and the full JSON observation. Use **Open report in browser**
to compare the two. A clock change, a camera move or an unsuccessful
query leaves the previous observation intact. The heading identifies
the sampled site and time. Inspect again for a fresh observation.
This report works with Ray closed.

A catalogue revision can cover many sites. Check `site.anchorStatus` to
see whether the sampler confirmed the selected latitude, longitude and
height in `sample.anchor`. This works for points and footprints even
when no terrain probe is installed. A mismatch rejects the observation.
An older sampler may omit the anchor. The command reply and HTML report
flag those readings as unconfirmed.

For a point inspection, a compatible sampler supplies `site.sources`
independently of the renderer and its scene files. Try
`./splat 406 --with companions --terminal`, then `clock set 43`,
`site p1.m1 0 105` and `tool site-report`. The report lists both stars,
their offsets in the local frame and irradiance in W/m² on a plane facing
each source before shading and atmospheric losses. A single star has one
row. Footprint requests omit point irradiance.

Read `sample.shoreline.points` for the centre and four compass points.
The field `ray.terrain.wet-share` gives the fraction of these five
points covered by the sea. Total wet area remains unknown. A point
property such as `bodies.sea-covered` reports `unsupported` for this
footprint. Check each field's status before reading its value. A
null uncertainty means the provider supplied no error estimate.
For a numerical bound, read the field's `method` and `validity`.
The bound uses the same unit as the field.
Compare measurements only after matching the reality, catalogue
revision, body, coordinates, seconds, radius and filter.

## Measure one shoreline

The first regional diagnostic already runs from a configured **Ray**
checkout. Keep the address and wind direction fixed and vary the speed.

```sh
cmake --build build --target wind_fetch
site='1-plates-sea0.11@27.6936909,-86.8752053,194.65,58.95,-11.30'
python3 tools/liquid/fetch.py "$site" --speed 9 --toward 65 -o inlet-9.html
python3 tools/liquid/fetch.py "$site" --speed 4.5 --toward 65 -o inlet-4.5.html
```

Open the two HTML files locally. The wind blows **toward** 65°. The maps
sample 320 × 320 cells at 32 m. Compare the same water mask and five
Gaussian-weighted upwind bearings. At this inlet both runs counted
22,748 water cells. The estimated waves differed. The 500 km reference
is a comparison for local wind fetch. This estimate assumes open liquid
water and Earth gravity. It excludes lakes, ice and swell propagating
from remote storms. See [Ray's map notes](https://github.com/splativerse/ray/blob/main/tools/README.md#shoreline-map).

## Filter session logs

Try this at any session prompt or put it in a command file. Start logging
before launching Ray to include startup messages.

```text
log level warn
log file startup debug shaders
go p12 orbit
wait ready
log
log file off
```

Warnings and higher appear in all connected consoles. Shader diagnostics at
debug and higher append to `$SPLATIVERSE_OUTPUT/logs/startup.log` even when
the console stays quiet. The launcher defaults to the application output
directory. Reopening the same name keeps previous runs. To close the file
on cancellation as well, put `defer log file off` immediately after opening
it in a command file. This setting belongs to the whole session.

Use `log level debug` and `log console on graph` to watch graph queries.
Use `log console on` for all sources or `log off` to stop both outputs.
See [live diagnostics](https://github.com/splativerse/navigator/blob/main/line/README.md#live-diagnostics)
for the source list and levels. Camera timelines and the raw session event
log remain independent of these filters.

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

## Investigate a moving defect

A still can show the dark edge of a shadow. A short clip can show
whether the edge follows the camera, stays on the surface or catches up
after the camera stops. Preserve the motion that distinguishes those cases.

For a constant-rate Ray or Navigator movie, add `--verify` to check the
whole log even when reviewing only a few seconds. This reads the declared
video count and average rate with ffprobe. It checks each zero-based movie
frame and timestamp against the corresponding row within one millisecond.
For example, from the recorded journey directory use the following command
with the launcher on PATH.

```sh
splat review departure-*.mp4 --at 3 --seconds 3 --frames 3 --verify
```

Repeated Ray source frame IDs can occur when the encoder reuses an image.
They are reported separately from missing log rows. The summary goes to
standard error so `--json` remains machine-readable. A matching timeline
does not establish that a physical display presented every frame.

1. **Start from a known view.** Record the system or authored scene,
   body, place, time or lighting preset, lens and relevant build revisions.
   Save `whereami` before moving. Its short address omits the roll and lens.
2. **Leave a lead-in.** In the session run `ray overlay navigation on`
   and `ray record shadow`. Hold still briefly, make one motion, reverse
   it and pause. Use `ray record stop` and wait for the saved paths. If
   the HUD might be involved, hide it for a comparison. The log continues.
3. **Find the transition.** Start with a sparse sheet. Narrow the time
   range until you have the last good and first bad samples. For example,
   use the following shell commands with the actual recording path.

```sh
take=output/TAKE.mp4
./splat review "$take" --at 0 --seconds 12 --frames 6 --sheet output/overview.png
./splat review "$take" --at 7 --seconds 1 --frames 10 --sheet output/transition.png
./splat review "$take" --at 7.40 --seconds 0.04 --frames 1 --json
```

4. **Check the evidence.** Sheets sample at even intervals. To check
   adjacent frames, read the matching JSONL rows and compare
   `frameNumber`, `sourceTimeMs`, `address` or `position`, `forward`, `up`
   and field of view. Two rows with the same source time represent one
   capture. The video clock and the simulation clock serve different
   purposes.
5. **Replay the cause.** Preserve the original clip and log together.
   Put the starting view and motion in a short command file when the
   commands can express them. For a flight, use `ray goto` for the start,
   set the same lens, issue `ray fly-to` and use `wait idle`. Replay
   against the fix and compare the same pose and direction of motion.
   A pose log alone cannot reproduce the exact input sequence, frame
   timing or cache history.

For a handoff, include the recording name, time interval, frame numbers,
what changed and the smallest replay you have. Keep raw recordings in
the output directory. Check for local paths before sharing camera logs.

## Read and change settings

Use `list settings` or press Tab after `get ` to discover keys.
The same commands work at the prompt and in a saved program.

| Operation | Navigator profile | Shared terrain cache |
| --- | --- | --- |
| Read the effective preference | `get land-wait` | `get cache.limit` |
| Save a value | `set land-wait 200` | `set cache.limit 16GiB` |
| Remove one override | `unset land-wait` | `unset cache.limit` |

Use `get` for a read without a prompt. The older interactive `set mode`
still asks for a value, and `set mode none` still clears it. Ray's
`reset` command acts on the physics scene. Use `unset` for preferences.

For automation, read `entry.details.property` on a successful completed
entry. The same fields appear after reads, writes, repeated writes and
unsets. For example, after `set cache.limit 2GiB` the result could be

```json
{"key":"cache.limit","scope":"cache","value":"2048MiB","saved":"2048MiB","source":"saved"}
```

`value` is the effective preference as text. `saved` is the override as
text or JSON null. `source` is `default`, `saved` or `environment`.
`scope` is `profile` or `cache`. Check for refusal before using a result.
For the point of effect and override order, see the storage and Ray
sections below. From a shell, `./splat cache get limit --json` returns
the record under `property`.

## Manage terrain storage

Inside Splat, run `cache status` for usage and protected bytes,
`cache verify` to check cached artifacts, and `cache prune` to remove
eligible entries down to the low-water mark. Verification records
damage. Re-entering a site requests repair. For shell scripts, use
`./splat cache status --json`, `./splat cache verify --json` or
`./splat cache prune --json`. Keep `SPLATIVERSE_TERRAIN_CACHE` set to
the same parent directory as your online session.

Use the following commands at the prompt, in a command file, or after
`./splat` in the shell. These examples change the shared disk policy.

```text
cache config
cache set limit 16GiB reserve 24GiB target 75
cache status
cache reset reserve
cache reset
```

Set any subset of the keys. Sizes are whole MiB or GiB, with
MiB assumed for a bare number. The limit must be positive, the reserve
can be zero and the target is a percentage from 1 to 99. A single
invalid value rejects the whole update. `cache config` shows the source
of each effective value. An environment override takes precedence over
the saved value in that process. `cache reset` clears all saved limits.

Changes apply at the next budget check across sessions sharing the
directory. A worker waiting for space retries when the effective policy
changes. To reclaim space immediately after lowering the budget, run
`cache prune`. An active prediction can finish before cleanup.

The producer also accepts `get cache.ram`, `get cache.vram`, and
`cache set ram 6GiB vram 4608MiB`. Those are the defaults. The RAM
limit applies to sampled process memory for terrain generation. The
VRAM limit caps Torch allocations on the selected GPU. Ray has its
own tile controls. Use `unset cache.vram` to clear just the saved GPU
override. Active predictions keep their starting limits.

`tool terrain-status` explains when a prediction has been deferred.
Speculative neighbours need more free memory than requested surveys.
The worker checks published surveys first, so you can still travel
through fully cached areas on a tight generation budget. Change the
budget or revisit the site after freeing memory to retry.

The default budget is 8 GiB across all generator versions, with 20 GiB
of free space reserved. Cleanup targets 80% of the budget. The worker
keeps live terrain and saved observer checkpoints. Protect older or
exported scenes with `./splat cache pin DIGEST`. Release that manual
reference with `./splat cache unpin DIGEST`. See the
[Planet storage settings](https://github.com/splativerse/modules/blob/main/planet/README.md#manage-the-online-terrain-cache)
for overrides, eviction order and deferred work.

### Terrain preferences for Ray

Use `list settings` to inspect the current Navigator profile. These
options apply when a new Ray process starts. Loading a different scene
in the same process keeps the previous values.

| Session command | Effect on the next launch | Environment fallback |
| --- | --- | --- |
| `set land-memory 750` | Allow 750 decimal MB for unused terrain tiles in system RAM. Active tiles stay resident as needed. | `RAY_LAND_MEMORY`, otherwise automatic |
| `set land-wait 200` | Give initial terrain detail 200 ms before showing available coarse land. | `RAY_LAND_WAIT`, otherwise 600 ms |
| `set cover-wavelets on` | Use wavelet detail in terrain cover. | `RAY_COVER_WAVELETS`, otherwise on |

Use `set land-memory none` to restore the launch environment or Ray's
automatic sizing. The same reset works for each preference.

## Tool registration and composition

With an installation that supplies Planet heights and a configured
[Q8 producer](https://github.com/splativerse/modules/blob/main/planet/README.md#prepare-terrain-during-an-approach),
start with `--online-terrain STUDIES`. Add `--terrain-gpu PYTHON` to use
a compatible GPU runner. After `go`, enter `tool terrain-status` to see
which terrain the last approach selected, what the worker has cached or
published, and any failure. A `joined` selection lists the local and
nearest neighbour digests first, followed by any additional corner
surveys. Saving a checkpoint protects every contributing survey.

For a live update, try `clock set 18000; at p2; go p2 30 -68 orbit` on
seed 704. Hold the flight camera steady at least 100 km above the
reference radius. Navigator prepares the full scene once the survey group
is complete. Moving more than 10 km along the surface and holding again
requests a new footprint. The old ground stays visible during preparation.
Check `whereami` for the terrain actually on screen. The status command
describes the latest provider request, which can be ahead of the view.
Re-enter a site to retry a failure or adopt the latest selection near the
ground. Restored checkpoints keep their saved survey until a new visit.

To replay the same descent and ascent on a display, use a fresh output
directory per visit. From this checkout with a configured installation,
run the following commands. Set `STUDIES` to the Studies checkout.

```sh
work=$(mktemp -d)
python3 tests/terrain_flight.py fir "$work/base"
python3 tests/terrain_flight.py fir "$work/cold" --studies "$STUDIES" --cache "$work/cache"
python3 tests/terrain_flight.py fir "$work/warm" --studies "$STUDIES" --cache "$work/cache"
python3 tests/terrain_frames.py "$work/cold/events.jsonl"
```

Use `--app` to select a workspace launcher. Repeat the pair with
`--gpu PYTHON` for GPU inference. The other site names are `wash`,
`coast` and `wet`. The last selects the brook coordinates only. To
replay its signed banks supply the matching pinned Planet profile and
height provider in the environment, point `--cache` at the corresponding
namespace and omit `--studies`.

Each run saves three screenshots, a session log, events and
`results.json`. Check the terrain digest, epoch, resolution and camera
before comparing runs. Add `--motion` on a separate run for pictures
during both legs. The flight report counts active frames from each
travel command through settling, ending before the screenshot at the
next hold. Extra captures during motion can affect frame intervals.
The standalone frame tool includes the whole log by default. On every
camera sample the flight checks that any current spans belong to the
reported terrain revision.
Ray's first handoff, the host's loading interval and active frame
percentiles measure different parts of the visit. The loading interval
uses the observed loading events, polled every 5 ms. It includes any
wait for camera confirmation. Idle timer resets are counted separately.
These timings stop short of desktop presentation.

The default clock is 18000 seconds. Use `--epoch 0` for a sunlit
sterile coast. Ray's `surface` arrival puts the camera 2 m above dry
ground or a surveyed current and 30 m above open water.
Use `--height 2` for a lower view
at sea level. This height is absolute above the reference radius.
For an explicit height above a brook, add the desired clearance to the
surveyed water level.

To measure the coast in the current **Ray view**, right-click Navigator's
session history and choose **List diagnostics**. **Insert** fills an
empty prompt with the operation name. Enter the arguments and press
Return. Use **Open report in browser** under the result to inspect each
local map. The reports follow the order of the two speeds.

You can also type `tool` in any
session prompt. Tab completes an installed name. With a coastline visible,
try these commands. The second speed is optional.

```text
tool wind-fetch 9 65 4.5
show
```

Speeds are in m/s from 0 through 60. The middle argument is the direction
the wind blows **toward**, in whole degrees clockwise from north (0–359).
The session takes one snapshot when the calculation starts. Browsing a
different system leaves the measurement on Ray's body. A missing live
camera, a dry map or a grid with no sea returns an error.

To reproduce the kept coast example from the application checkout, build
`wind_fetch` beside `ray` in the sibling Ray build directory. Run the
installed [wind study](wind-study.splat) from your shell.

```sh
cmake --build ../ray/build --target wind_fetch
./splat 190 --terminal --run wind-study --exit-after
```

The program goes to p12's coast. `wait ready` collects the live pose
after the camera commands. A flight still needs `wait idle` to reach its
destination. In an existing system 190 session use `run wind-study`.
An asynchronous program waits for its own results in order. Use
`run stop` to cancel it. Use `./splat journey --program wind-study` to
capture the window, events and reports in a private display run.

Open `wind-fetch-1.html` and `wind-fetch-2.html` in the new
`output/reports/wind-fetch-*/` directory. The host can override the
output root with `SPLATIVERSE_OUTPUT`. Pick the same water point on both
maps. At 900 m ahead in the kept example, the 9 m/s report showed 880 m
of open water directly upwind and 910 m across the five weighted bearings.
The grid is identical for both speeds. Compare wave heights and slope
variance. `wind-fetch.json` records the body, address, paused session
time, units, arguments, sampler and template hashes, terrain checksum
and wave tables. The HTML contains the grid. Reproduce either study
using its saved address and [the standalone tool](#measure-one-shoreline).

The [saved comparison](../diagnostics/README.md) follows a continuous
stretch of water across the chart. At each speed the sampler measures
both a short and a long upwind reach with the same wave model. The table
stays at the recorded bearing as you rotate the interactive map. An open
edge or a lack of contrast can leave the comparison unavailable.

The registered command requires a live liquid sea. Ice, missing state,
invalid material values and a mismatched terrain address stop the study.
The sampler uses the gravity, density and surface tension that Ray
applied. Each result records the initial probe's east and north offset
from the camera, direct and weighted fetch, clipping and wave statistics.
An edge means the distance is a lower bound. Map clicks after the initial
probe explore the saved wave table. For standalone replay supply
`--gravity`, `--density` and `--tension` from `inputs.model` as well as
the address, speed and bearing. A wind of zero requests a flat sea.
These study inputs leave the live wind unchanged.

### How to register another diagnostic

Add a trusted adapter and a fixed entry in [the application registry](../diagnostics/runner.py).
Implement `run(args, session, output, ray)`. The Ray path may be `None`.
Only tools that need a renderer resource should require it. Validate inputs before any
expensive work. Use fixed executables and argument lists. Keep child
processes in the worker's process group. Return a short `summary` and
a `details` object containing measurements and limitations. Write files
directly in the private output directory. Return absolute HTML paths in
`details.reports` and an optional record in `details.data`. Raise
`ValueError` with a corrective action on failure.

Navigator requests the catalogue once with `python3 -I RUNNER --list`.
It invokes `--run` with one JSON object on stdin containing `name`,
`args` and `session`. Requests can carry up to 128 KiB including the site grid. Replies stay below 64 KiB.
Allow at most 32 arguments and 4 KiB of argument text. The dispatcher
allows three seconds for discovery and 60 seconds per operation. Wind
sampling has a 45-second budget shared by both speeds. Cancellation can
leave partial files. Use the completed JSON result to identify a valid run.

The registry restricts what a command can select. Installed Python still
runs with the user's privileges. Review it as application code. Neither
`--programs` nor a tool argument can install an adapter or name an
executable. Keep standalone diagnostics usable independently.

### Keeping this guide current

When a capability lands, move it into the available section with an
example exercised against the shipping dispatcher. Cover direct and
scripted invocation, required providers, completion behavior, failure
and where the result goes. Update the relevant repository's
`AGENTS.md` when ownership or the verification workflow changes.
Use live command help and exported schemas for exhaustive vocabulary.

## Ownership

```mermaid
flowchart LR
    F[Command file] --> A[Timers and cleanup]
    A --> S[Session command dispatcher]
    T[Terminal, Navigator, Ray prompt] --> S
    S --> G[Graph query]
    S --> V[Ray viewer commands]
    S -->|Snapshot and arguments| P[Registered tool]
    P -->|Result or error| S
    P -->|Reports| O[Host output directory]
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
