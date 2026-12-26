---
id: 01.001.R
domain: world
mode: reference
related:
  - "[[ADR-100]]"
aliases: []
---

# Scene nodes and renderer resources


The first implementation is an opt-in prototype across five repositories.
It evaluates a scene's location and opens its **local view**.
Rendering multiple nearby scenes together, changing which body owns the camera and running procedural generators remain future work.

## Scene entry

A world is JSON Lines. Append named instances to the input of the Bodies `sample` program.
The ordinary `system` command does not accept scene entries.

```json
{"id":"gallery","kind":"scene","parent":"satellite","asset":"showcase/basic","latitude":15,"longitude":-30,"height":100}
{"id":"studio","kind":"scene","parent":"gallery","asset":"showcase/lighting","x":-25,"y":0,"z":0}
```

| Field | Meaning |
| --- | --- |
| `id` | Unique instance in this world. Keep it stable when changing the asset. |
| `kind` | `scene` in the extended module |
| `parent` | Frame of a star, planet, moon or scene. The root star is the default. |
| `asset` or `generator` | Exactly one ID. Asset IDs select entries from the trusted application catalog. Generator IDs are descriptive only. |
| `latitude`, `longitude`, `height` | All three on a planet or moon. Degrees north in [−90, 90], degrees east in [−180, 180], metres above the reference sphere. The scene axes are east, up and south. |
| `x`, `y`, `z` | All three in parent metres, inheriting the parent axes. Mutually exclusive with geographic coordinates. |

The local origin of the gallery is 100 metres above the reference sphere of the moon named `satellite`.
The studio is 25 metres west of that origin.
Height does not account for terrain, tides or swell.

## Interface boundaries

| Part | Prototype interface | Limit |
| --- | --- | --- |
| Latentverse | `Module::attach`, `Providers::add`, `Sample::get` | C++ registration at startup. Use `Module::offer` for generated candidates. |
| Bodies | `sample FRAME X Y Z SECONDS RADIUS TARGET...` on JSON Lines | Body and scene offsets, distance, height and individual gravity in the caller's frame. Point queries only. |
| Splativerse | [world](../../worlds/showcase.jsonl), [catalog](../../resources/catalog.json) | Trusted local files under the application resource root |
| Ray | `ray --forms`, `ray --scene FILE` | Trusted local scenes retain their own camera, ground and lighting. |
| Navigator | `python3 line/play.py NODE [--inspect]` on JSON Lines | Separate command, independent of the interactive prompt and Ray's own `./play`. |

Use sibling checkouts named `splativerse`, `latentverse`, `bodies`, `navigator` and `ray`.
The prototype uses `docs/point-properties` in the application repository and `feat/point-properties` in Latentverse, Bodies and Navigator.
Ray works from `main`. The sampler requires Qt 6 Core, a C++ compiler and CMake. Playback also needs Python 3, a built Ray and a Vulkan display.
Run the following in the parent directory.

```sh
cmake -S bodies -B bodies/build
cmake --build bodies/build --target sample
bodies/build/bin/sample gallery 0 0 0 0 0 studio satellite home < splativerse/worlds/showcase.jsonl
./splativerse/play gallery --inspect
```

The studio offset is approximately `[-25, 0, 0]` metres. The height relative to `satellite` is 100 metres.
Omit `--inspect` to open the authored scene. Playback has no parent terrain. Use `studio` for spotlights or `optics` for the glass teapots.
Set `SPLATIVERSE_PARTS` to the directory containing the component checkouts if they live elsewhere. Pass `--ray FILE` or `--sample FILE` to select alternate builds.
Ray's original `./play showcase/basic` remains usable from its own checkout without a graph.

## Inspect the graph

```sh
bodies/build/bin/sample --schema > scene-schema.json
bodies/build/bin/system - --inspect p4.m1.gravity < bodies/system/kept-190.jsonl
```

The first export lists registered kinds, possible parent relationships, rules, units, conversions, extension prerequisites and point providers.
The second shows the inputs actually read for this moon. A missing declaration prevents a dependent extension from registering. A present property can still have no value for a particular instance.
A scene entry holds an asset ID and a relationship to its parent. The geometry inside the asset remains in Ray's scene language.
For example, the Cornell box is placed in the star's frame with no planet as parent. The gem scene is placed ten metres away in the box's frame. Each opens independently.

## Directory responsibilities

| Location | Owner and contents |
| --- | --- |
| `splativerse/worlds/` | Authored instances, anchors and saved choices |
| `splativerse/resources/` | Trusted catalog, example scenes, shared assets and includes |
| `splativerse/cache/`, `splativerse/output/` | Reserved for disposable generated data and user-visible reports respectively. Neither is tracked. |
| Module repositories | Domain rules, data, generators and their own adapters |
| `ray/include/rbc/`, `ray/src/`, `ray/shaders/` | Library, rendering implementation and GPU programs |
| `ray/scenes/` | Independent engine examples and regression fixtures, including the legacy planetary examples |

## References

- [ADR-100](../architecture/world/ADR-100-anchored-entities-and-point-queries.md) defines the proposed ownership and coordinate rules.
