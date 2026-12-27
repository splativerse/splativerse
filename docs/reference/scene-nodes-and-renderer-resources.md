---
id: 01.001.R
domain: world
mode: reference
related:
  - "[[ADR-100]]"
aliases: []
---

# Scene nodes and renderer resources


The default graph resolves an authored scene in a local frame. The host registers the selected Ray build's rendering and simulation forms. Bodies is optional. The prototype opens each scene with its own camera and lighting. Joint composition, procedural asset generation and continuous travel between frames are future work.

## Scene entry

A world is JSON Lines. These two entries have everything the graph needs to locate a box and a second scene ten metres away.

```json
{"id":"cornell","kind":"scene","asset":"showcase/cornell"}
{"id":"gems","kind":"scene","parent":"cornell","asset":"optics/gem-spectrum","x":10,"y":0,"z":0}
```

| Field | Meaning |
| --- | --- |
| `id` | Unique instance ID that survives a change of resource |
| `kind` | `scene` |
| `parent` | Defaults to the implicit `world` frame in the local graph. A scene can parent another scene. |
| `asset` or `generator` | Exactly one logical ID. Only trusted catalog assets are playable. |
| `x`, `y`, `z` | Parent metres. Supply all three or omit all three for the local origin. |
| `latitude`, `longitude`, `height` | Only the Bodies sampler supports these. It requires either a full Cartesian triple or a geographic triple on a planet or moon. Use degrees north, degrees east and metres above its reference sphere. |

## Interface boundaries

Use sibling checkouts named `splativerse`, `latentverse`, `navigator` and `ray`. The prototype uses `docs/point-properties` in the application and `feat/point-properties` in Latentverse and Navigator. Ray works from `main`. Use a C++17 compiler, CMake, Python 3 and a built Ray. Only interactive playback and screenshots require graphics. Run these commands in the parent directory.

```sh
cmake -S latentverse -B latentverse/build
cmake --build latentverse/build --target scene
latentverse/build/scene --schema
./splativerse/play --schema | python3 latentverse/schema.py > scene-schema.html
./splativerse/play minimal
./splativerse/play gems --inspect
```

The first export shows the plain graph. The second adds engine capabilities. Navigator obtains them from `ray --forms` and passes them to the graph. The graph returns the source, placement path and capabilities. Navigator checks the [catalog](../../resources/catalog.json), then passes the trusted file to Ray. Only some forms advertise individual fields. Ray remains responsible for parsing and simulating its scene language.

The [default world](../../worlds/showcase.jsonl) also offers `cornell`, `gallery`, `studio` and `optics`. Use `--ray FILE`, `--graph FILE` or `--world FILE` to change the engine, resolver or input. Set `SPLATIVERSE_PARTS` to locate component checkouts elsewhere. Ray's own `./play` still works without the graph.

## Optional domains

Use the matching `feat/point-properties` checkout of Bodies. Its `atlas` command adds named frames and typed references without loading the physical generator. Its `sample` command extends the existing star system and needs Qt 6 Core. The original `system` command retains its star root and saved worlds.

```sh
cmake -S bodies -B bodies/build
cmake --build bodies/build --target atlas
bodies/build/bin/atlas --with planets --schema
bodies/build/bin/atlas --path studio < bodies/atlas/example.jsonl
./splativerse/play studio --graph bodies/build/bin/atlas --world bodies/atlas/example.jsonl --inspect
cmake --build bodies/build --target sample system
bodies/build/bin/sample gallery 0 0 0 0 0 studio satellite home < splativerse/worlds/anchored.jsonl
bodies/build/bin/system - --inspect p4.m1.gravity < bodies/system/kept-190.jsonl
```

The atlas example contains a binary system with a shared barycenter. The [sampler example](../../worlds/anchored.jsonl) places a gallery 100 metres above a moon's reference sphere. Its studio is 25 metres west in the local frame. No terrain height correction is applied. These examples share assets and use different placement rules.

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
