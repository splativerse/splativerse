# Splativerse

Splativerse aims to let you travel from a leaf to a whole planet and on to the stars at their real relative scales. The smallest world you can open today is a camera, a sphere and a light.

This repository holds the [example worlds](worlds/showcase.jsonl), [resource catalog](resources/README.md), launcher and shared architecture. The prototype uses separate sibling checkouts. Follow the [build and checkout instructions](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries) first.

## Start an interactive system

Use the sibling checkouts in the [build instructions](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries), including Bodies for this mode. Build [Navigator](https://github.com/splativerse/navigator/blob/ac12202/line/README.md) and Bodies with their default CMake targets. From the application checkout, start the kept system 190 with a terminal and Navigator window.

```sh
./splat 190
```

Try `at p12`, then `why water`. Use `go p12 coast` to open Ray with its planet assets installed. In a running view, `frame` requests the current image for Kitty and Navigator. Ctrl+C cancels input. Type `quit yes` to end the interactive session. Closing either window leaves the terminal usable.

`--terminal` skips the initial Navigator window. `--log FILE` records events in a new file. `--session-help` lists the session options. Use `SPLATIVERSE_PARTS` for an alternate directory of sibling builds, or `--ray FILE` and `--scenes DIRECTORY` for a separate engine. The launcher requests up to 24 MiB of shader file read-ahead when supported. Disable it with `--no-prefetch`. Ray builds Vulkan pipelines when it opens the scene.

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

`at` is the selection and can differ from what Ray shows. Observers share the session's history and local paths. Keep the separate command socket for trusted controllers. See the [protocol and capture limits](https://github.com/splativerse/navigator/blob/ac12202/line/README.md#observe-a-session).

This session still uses the generated system model. The general graph browser, independent cameras, universal startup and continuous travel are proposals. Use the separate launcher below for authored graph scenes.

## Play a local scene

From this checkout, try the following with Latentverse, Navigator and Ray available. Bodies is optional.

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

A repository can supply several modules. Each declares the kinds, relationships, properties or engine forms it requires. A missing requirement blocks that extension. Independent modules remain usable. Potential providers include [life](https://github.com/splativerse/life), [structures](https://github.com/splativerse/structures) and [events](https://github.com/splativerse/events).

Run `./play --schema` to see the vocabulary assembled for local playback. [Compare the three exports](docs/reference/scene-nodes-and-renderer-resources.md#compare-the-schemas) to see what the engine and the optional atlas each add. The executable declarations are the source of truth.

## What to build next

1. **Compose two local scenes.** Place a second instance of one asset beside the first. Define how their cameras and lights combine. Compare local hits, reflections and frame cost against standalone Ray.
2. **Select nearby instances.** Build a spatial index that can be discarded and rebuilt. Move the observer across a cell boundary and verify the same IDs and local offsets. Keep graph queries outside the ray tracing loop.
3. **Connect surface providers.** Ray still has built-in landscape logic. Move domain facts behind providers and adapters. Check that a surface query and a rendered scene agree at the same place and time.
4. **Travel between bodies.** Switch from distant light to local geometry without moving the object or changing its illumination. Verify that teleporting and returning at a fixed simulation time preserves the world.

## References

- [ADR-104](docs/architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md) defines the proposed UI module boundary and shows the four overlay presets.
- [ADR-102](docs/architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md) proposes a graph browser, universal addresses, bookmarks and startup behaviour.
- [ADR-103](docs/architecture/world/ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md) proposes cancellable travel and scheduling from predicted camera views.
- [ADR-101](docs/architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) explains why the reality graph, spatial index and rendering hierarchy evolve independently.
- [ADR-100](docs/architecture/world/ADR-100-anchored-entities-and-point-queries.md) specifies placements, point queries and the proposed composition contract.

## License

MIT, see [LICENSE](LICENSE). Lists of real stars and other data keep the licenses of their makers and are never part of these repositories.
