# Splativerse

Splativerse is a prototype universe simulator. Start in a meadow, climb into orbit, and fly to a moon in another star system. The goal is to keep distances and sizes consistent from individual leaves to entire planets.

This repository contains the launcher, [example worlds](worlds/showcase.jsonl), [resource catalog](resources/README.md), and shared architecture. The renderer, navigation tools, and world generators live in separate repositories. The [setup guide](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries) shows how to build them side by side.

## Walk from the meadow to a star flight

Follow [From the Cornell meadow to another system](docs/tutorials/meadow-to-moon.md)
to build the five projects and fly the route yourself. On Linux,
`./splat journey exploration` records the walk, Navigator visit, interrupted
crossing, restart, moon landing and field report on private displays.

## Compare two worlds

[Explore a seasonal sky and a living coast](docs/tutorials/sky-and-coast.md).
Compare ice above the pole and equator on 704/p2. With Life enabled,
return to a flowering plant beside a bare patch on 5158/p3.

## Explore an unfamiliar system

Try `./splat 2612097`. Select a planet with an orbit under **Travel in Ray**
to establish a starting view. Use **Explore → Find nearby** to inspect
neighbors. Ray stays in orbit until you choose to travel.

Follow [the flight guide](programs/README.md#find-a-moon-and-fly-there)
to stop between stars, restart and land on a moon. For a recorded run
use `./splat journey expedition`. The [discovery comparison](programs/README.md#compare-generated-systems)
checks that switching seeds keeps each saved observer separate.

## Record a flight

Run `./splat 190 --terminal --run explorer --exit-after` to record an
orbital descent and camera samples in `output/`. Or enter `run explorer`
in system 190 to stay interactive. See [command files, recording and
review](programs/README.md) for waits, cleanup and selecting video segments.

## Start an interactive system

Use the sibling checkouts in the [build instructions](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries), including Bodies for this mode. Build [Navigator](https://github.com/splativerse/navigator/blob/main/line/README.md) and Bodies with their default CMake targets. From the application checkout, start the kept system 190 with a terminal and Navigator window.

```sh
./splat 190
```

With no arguments, `./splat` uses your pinned opening if available.
Otherwise it selects 190. A valid saved camera can resume in the chosen
system. An explicit seed bypasses the pin. Add `--no-session` to skip
normal camera restore and saving.

The terminal accepts `help` while Navigator draws the system. A moving
trace on the torus indicates that the diagram is still being prepared.
You can browse as soon as it appears. On first launch Ray opens p12
in orbit. Systems 278 and 1797 open p4. A new graphics card or an empty
cache can make the first render take longer.

Fly and roll in Ray, then enter `quit yes`. Run `./splat 190` again to
return to that camera, even if you inspected another body in Navigator.
Use `--fresh` to start at the opening orbit and replace the save on exit,
`--no-session` to leave your save untouched, or `--browse` to open just
Navigator and the prompt. Explicit scenes, programs and resumed crossings
keep their own starting views. See [observer recovery](programs/README.md#check-observer-recovery).

Try `at p12`, then `why water`. Use `go p12 coast` to move Ray to the coast. In a running view, `frame` requests the current image for Kitty and Navigator. Ctrl+C cancels input. Type `quit yes` to end the interactive session. Closing either window leaves the terminal usable.

[Inspect a planet and its night side](docs/tutorials/inspect-a-planet.md) walks through a map pick, travel and two lighting snapshots from the same camera. Use `whereami` to report a view without copying anything to the clipboard.

`--terminal` skips the initial Navigator window. `--log FILE` records events in a new file. `--session-help` lists the session options. Use `SPLATIVERSE_PARTS` for an alternate directory of sibling builds, or `--ray FILE` and `--scenes DIRECTORY` for a separate engine. The launcher requests up to 24 MiB of shader file read-ahead when supported. Disable it with `--no-prefetch`. Ray builds Vulkan pipelines when it opens the scene.

With a current Navigator, interactive startup shows the graph profile,
generator parts, tool registrations and the first scene Ray acknowledges.
Graph and sampler counts appear when the session reads their schemas.
Use `--startup-report quiet` to hide these messages or
`--startup-report verbose` for names and provider revisions. Piped and
JSON sessions are quiet by default. Explicit verbose output for these
sessions goes to standard error. Registration alone does not establish
that a provider has answered a query.

For the prairie route, run `./splat 5158 --with biosphere --run prairie`.
The [four commands](programs/prairie.splat) leave the viewer at the second
stop. The selected surface provider determines the vegetation.

To explore a generated binary, run `./splat 406 --with companions`.
Select `s1` in System or Spatial and open Light to examine its spectrum.
Use `clock set 7500` and `site p1.m1 5 12` to inspect irradiance from each
source at the selected point. The generator chooses which systems receive
a companion. Reuse the same `--with` options to resume a saved observer
or crossing. The ordinary seed and graph profile remain independently usable.

### Explore scale and inspect a graph

System, Spatial and Light share the session. Use the strip in System or Spatial to move between objects and powers of ten. Click a number to compare lengths. In Reality, drag to trace a closing path through periodic space. In Spatial, drag to turn the model or Shift-drag to trace. The preview seed changes the illustration only.

Run `./splat 190 --profile atlas`. Click **Atlas** at the left of the strip to find the nearest placed frame at the example origin. Or enter `graph browse spiral` for a barred spiral with two arms, a core and a star cluster. In System, click to highlight, then double-click to open. In Spatial, turn the grid and wheel up over a marker to enter that frame. The parent inset shows the focus among its peers. The rail remembers the branch when you go up. Backspace goes to the parent. Esc or **Local** returns to the generated system.

Use `at p12` to see a planet in the generated system. Click a point on the globe or its map to inspect the location, or right-click for actions. **Travel here** and **Orbit here** send the coordinates through `go` on bodies with supported ground. The rendered landscape can differ from the diagram.

Use `graph resolve cornell` in the default profile or `graph path studio` in the atlas. The profile supplies a graph for asynchronous inspection alongside the generated system. Queries leave the selected body and the camera in place. The current profile, pending query and last result or error are available under `graph` in the session snapshot. During system edits and scene generation, try `help` or press Esc at the terminal to cancel the request. See [startup and frame readiness](docs/reference/scene-nodes-and-renderer-resources.md#interactive-startup).

### Attach to a running session

Start a service with no initial windows or terminal input. Use fresh socket paths in your private runtime directory.

```sh
./splat 190 --headless --socket "$XDG_RUNTIME_DIR/splat-control" --watch-socket "$XDG_RUNTIME_DIR/splat-watch"
```

Run `./splat attach "$XDG_RUNTIME_DIR/splat-control"` in a second terminal to open Navigator. You can close it and reconnect without losing the selection. Type `quit yes` in the attached console or send SIGTERM to the service to stop it. For an interactive terminal with the same reconnect support, replace `--headless` with `--terminal`.

The command socket grants full control. Reserve it for trusted clients. The separate watch socket accepts frame requests and streams session data.

### Observe without steering

To let another local client follow along, start the session with a private socket.

```sh
./splat 190 --watch-socket "$XDG_RUNTIME_DIR/splat-watch"
```

From another terminal in this checkout, inspect the current system, request a temporary PNG path from a running Ray, or follow changes until Ctrl+C.

```sh
./splat observe "$XDG_RUNTIME_DIR/splat-watch" stats
./splat observe "$XDG_RUNTIME_DIR/splat-watch" now
./splat observe "$XDG_RUNTIME_DIR/splat-watch" frame
./splat observe "$XDG_RUNTIME_DIR/splat-watch" events
```

The session sends a snapshot followed by changes on connection. The client computes `stats` locally by counting objects in that snapshot. `now` prints the snapshot, including property origins and units where available. `events` follows the stream. Only `frame` sends a request back. Copy the PNG before the next four captures or session exit.

`at` is the selection and can differ from what Ray shows. Observers share the session's history and local paths. Keep the separate command socket for trusted controllers. See the [protocol and capture limits](https://github.com/splativerse/navigator/blob/49b4eaf/line/README.md#observe-a-session).

This session still uses the generated system model. The general graph browser, independent cameras, universal startup and continuous travel are planned. Use the separate launcher below for authored graph scenes.

## Inspect a graph without a window

[Check selected modules](programs/README.md#check-selected-modules) with
`./splat module list --profile region` or run `./splat module verify --all`
to test the local scene resolver. Both work without a display.

[Query a world before rendering it](docs/reference/graph-first-generation.md)
walks through the current checks from the atlas to a flower and a gap.
It also records what a single query cannot yet explain.

```sh
./splat graph --resolve cornell
./splat graph --profile planet --schema
./splat graph --profile atlas --path studio
./splat graph --profile atlas --browse spiral
./splat graph --profile atlas --near galaxy 0 0 0
./splat graph --with-ray --schema
```

The [region profile](programs/README.md#query-a-region-before-rendering)
combines the installed atmosphere, landscape and living cover providers.
Use `./splat graph --profile region --schema` to inspect the registrations.
This profile requires the Life-enabled Bodies sampler.
The [consolidated build instructions](programs/README.md#try-the-consolidated-build)
explain how to build [splativerse/modules](https://github.com/splativerse/modules)
and select its providers for one shell.

The default profile uses Latentverse alone. The planet and atlas profiles select different extensions from one Bodies build. The example positions and classifications come from Bodies. The atlas scans its small named world, measures distance to each placed frame and returns at most 128 children and 128 siblings. Unplaced entries can still be opened by name. Use `graph near any 0 0 0` to start a fresh path or replace `any` with a kind and supply three `CELL:METRES` axes. The example origin is independent of the live camera.

The last command asks Ray for its supported forms without opening a window. See the [profile reference](docs/reference/scene-nodes-and-renderer-resources.md#graph-profiles) for custom selections. These one-shot queries also work outside a live system. Run `python3 tests/session.py` after building the sibling projects to compare both paths without a display.

## Play a local scene

Use `./splat play cornell` or the standalone `./play` launcher. From this checkout, try the following with Latentverse, Navigator and Ray available. Bodies is optional.

```sh
./play minimal --inspect
./play minimal
./play cornell
./play gems
```

Inspection shows the placement path and selected resource. Playback uses the scene's own camera and lighting. You can also open `gallery`, `studio` and `optics`. A nested scene currently opens on its own, without its surroundings.

## How a world fits together

A reality is one graph instance. Its implicit `world` frame can hold a scene directly. Modules can add a galaxy, a planetary system or a vehicle carrying the same scene. Placement answers where the scene is. Other relationships can describe what an object orbits or what supports it.

| Component | Responsibility |
| --- | --- |
| [Latentverse](https://github.com/splativerse/latentverse) | Resolve identities and relationships, evaluate properties and explain their origin. Export the registered vocabulary. |
| [Bodies](https://github.com/splativerse/bodies) | Supply optional modules for astronomical entities, space and time. The physical system generator is one particular configuration. |
| [Life](https://github.com/splativerse/life) | Supply optional plant growth, lineages and cover. [Build with Life and select the biosphere](programs/README.md#discover-and-pin-a-generated-coast) to inspect living sites. |
| [Structures](https://github.com/splativerse/structures) | Attach a local asset to a geographic scene through an optional Rust adapter. |
| [Navigator](https://github.com/splativerse/navigator) | Select a world and viewpoint, inspect the graph, check the resource catalog and convey Ray's capabilities to the graph. |
| [Ray](https://github.com/splativerse/ray) | Render and simulate local scenes. Ray owns geometry, light transport, dynamics and the meaning of its scene language. It can play scenes independently. |

A repository can supply several modules. Each declares the kinds, relationships, properties or engine forms it requires. A missing requirement blocks that extension. Independent modules remain usable. [Events](https://github.com/splativerse/events) is a proposed provider for occurrences over time.

Run `./play --schema` to see the vocabulary assembled for local playback. [Compare the three exports](docs/reference/scene-nodes-and-renderer-resources.md#compare-the-schemas) to see what the engine and the optional atlas each add. The executable declarations are the source of truth.

## Integration plan

The [module delivery plan](docs/reference/module-delivery.md) starts with
capability checks, then covers profile changes, Rust generators and retiring
duplicate code. The proposed `splat module` commands are pending.

The [integration roadmap](docs/reference/integration-roadmap.md) maps repositories to capabilities, shows gallery, meadow and settlement profiles, and links the journeys that exercise the integrated build. Each repository can supply several modules. A session selects the capabilities it needs.

## References

- [ADR-105](docs/architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md) defines how to select modules independently of repository boundaries.
- [ADR-104](docs/architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md) defines the UI module boundary and shows the four overlay presets.
- [ADR-102](docs/architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md) specifies a graph browser, universal addresses, bookmarks and startup behaviour.
- [ADR-103](docs/architecture/world/ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md) specifies cancellable travel and scheduling from predicted camera views.
- [ADR-101](docs/architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) explains why the reality graph, spatial index and rendering hierarchy evolve independently.
- [ADR-100](docs/architecture/world/ADR-100-anchored-entities-and-point-queries.md) specifies placements, point queries and the composition contract.

## License

MIT, see [LICENSE](LICENSE). Lists of real stars and other data keep the licenses of their makers and are never part of these repositories.
