# Splativerse

Splativerse aims to let you travel from a leaf to a whole planet and on to the stars at their real relative scales. The smallest world you can open today is a camera, a sphere and a light.

This repository holds the [example worlds](worlds/showcase.jsonl), [resource catalog](resources/README.md), launcher and shared architecture. The prototype uses separate sibling checkouts. Follow the [build and checkout instructions](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries) first.

## Start an interactive system

Use the sibling checkouts in the [build instructions](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries), including Bodies for this mode. Build [Navigator](https://github.com/splativerse/navigator/blob/49b4eaf/line/README.md) and Bodies with their default CMake targets. From the application checkout, start the kept system 190 with a terminal and Navigator window.

```sh
./splat 190
```

Try `at p12`, then `why water`. Use `go p12 coast` to open Ray with its planet assets installed. In a running view, `frame` requests the current image for Kitty and Navigator. Ctrl+C cancels input. Type `quit yes` to end the interactive session. Closing either window leaves the terminal usable.

`--terminal` skips the initial Navigator window. `--log FILE` records events in a new file. `--session-help` lists the session options. Use `SPLATIVERSE_PARTS` for an alternate directory of sibling builds, or `--ray FILE` and `--scenes DIRECTORY` for a separate engine. The launcher requests up to 24 MiB of shader file read-ahead when supported. Disable it with `--no-prefetch`. Ray builds Vulkan pipelines when it opens the scene.

### Explore scale and inspect a graph

In Navigator, press **Ctrl+Shift+S** to show Powers of Ten in an existing layout. Use the wheel or arrow keys to step by a factor of ten and **0** to return to one metre. The two-metre explorer gives a human reference. The view uses system measurements where available and labels illustrative scopes. Changing scale leaves Ray's view alone.

Use `graph resolve cornell` in the terminal or Navigator. To explore the atlas, start `./splat 190 --profile atlas` and enter `graph path studio`. The profile supplies a graph for asynchronous inspection alongside the generated system. Queries leave the selected body and the camera in place. The current profile, pending query and last result or error are available under `graph` in the session snapshot. System generation can still block the console.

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

```sh
./splat graph --resolve cornell
./splat graph --profile planet --schema
./splat graph --profile atlas --path studio
./splat graph --with-ray --schema
```

The default profile uses Latentverse alone. The planet and atlas profiles select different extensions from one Bodies build. The last command asks Ray for its supported forms without opening a window. See the [profile reference](docs/reference/scene-nodes-and-renderer-resources.md#graph-profiles) for custom selections. These one-shot queries also work outside a live system. Run `python3 tests/session.py` after building the sibling projects to compare both paths without a display.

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
| [Navigator](https://github.com/splativerse/navigator) | Select a world and viewpoint, inspect the graph, check the resource catalog and convey Ray's capabilities to the graph. |
| [Ray](https://github.com/splativerse/ray) | Render and simulate local scenes. Ray owns geometry, light transport, dynamics and the meaning of its scene language. It can play scenes independently. |

A repository can supply several modules. Each declares the kinds, relationships, properties or engine forms it requires. A missing requirement blocks that extension. Independent modules remain usable. Repositories for future modules include [life](https://github.com/splativerse/life), [structures](https://github.com/splativerse/structures) and [events](https://github.com/splativerse/events).

Run `./play --schema` to see the vocabulary assembled for local playback. [Compare the three exports](docs/reference/scene-nodes-and-renderer-resources.md#compare-the-schemas) to see what the engine and the optional atlas each add. The executable declarations are the source of truth.

## Integration plan

The [integration roadmap](docs/reference/integration-roadmap.md) maps repositories to capabilities, shows gallery, meadow and settlement profiles, and defines the journey that will exercise the first integrated build. Each repository can supply several modules. A session selects the capabilities it needs.

## References

- [ADR-105](docs/architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md) defines how to select modules independently of repository boundaries.
- [ADR-104](docs/architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md) defines the UI module boundary and shows the four overlay presets.
- [ADR-102](docs/architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md) specifies a graph browser, universal addresses, bookmarks and startup behaviour.
- [ADR-103](docs/architecture/world/ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md) specifies cancellable travel and scheduling from predicted camera views.
- [ADR-101](docs/architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) explains why the reality graph, spatial index and rendering hierarchy evolve independently.
- [ADR-100](docs/architecture/world/ADR-100-anchored-entities-and-point-queries.md) specifies placements, point queries and the composition contract.

## License

MIT, see [LICENSE](LICENSE). Lists of real stars and other data keep the licenses of their makers and are never part of these repositories.
