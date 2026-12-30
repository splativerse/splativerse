---
id: 01.001.R
domain: world
mode: reference
related:
  - "[[ADR-100]]"
  - "[[ADR-101]]"
aliases: []
---

# Scene nodes and renderer resources

The default graph resolves an authored scene in a local frame. The host registers the selected Ray build's rendering and simulation forms. Bodies is optional. The prototype opens each scene with its own camera and lighting. The [meadow trip](../tutorials/meadow-to-moon.md) combines one local assembly with generated terrain and changes scenes for the crossing. General composition and uninterrupted rendering between frames remain future work.

## Geographic attachment

The optional [Structures adapter](https://github.com/splativerse/structures/tree/8c476d9)
can resolve a geographic scene with Bodies and compose one fixed asset
group with a surface. The host selects a trusted manifest and the adapter
appends a placement and local include. The asset can use the ordinary
surface camera and lighting. See the [survey marker](https://github.com/splativerse/structures/tree/8c476d9/examples/marker)
and [verification plan](module-delivery.md#what-exists-today). The augmented
graph is available for inspection separately from the session catalogue.
Multiple simultaneous placements and independent picks remain open.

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

Use sibling checkouts named `splativerse`, `latentverse`, `navigator` and `ray`. Use `main` in each repository. From the parent directory, build and query Latentverse with CMake and a C++17 compiler. These commands need neither Navigator nor Ray.

```sh
cmake -S latentverse -B latentverse/build
cmake --build latentverse/build --target scene
latentverse/build/scene --resolve minimal < splativerse/worlds/showcase.jsonl
```

The resolver returns the source `showcase/minimal`, its path from `world` and an empty capability list. To inspect the selected file or open the scene, install Python 3 and follow [Ray's build instructions](https://github.com/splativerse/ray#quick-start) on `main`. The launcher uses Navigator's Python helper directly. Only interactive playback and screenshots require graphics. Run these commands from the same parent directory.

```sh
./splativerse/play gems --inspect
./splativerse/play minimal
```

Navigator obtains engine capabilities from `ray --forms` and passes them to the graph. The graph returns the source, placement path and capabilities. Navigator checks the [catalog](../../resources/catalog.json), then passes the trusted file to Ray. Only some forms advertise individual fields. Ray remains responsible for parsing and simulating its scene language.

The [default world](../../worlds/showcase.jsonl) also offers `cornell`, `gallery`, `studio` and `optics`. Use `--ray FILE`, `--graph FILE` or `--world FILE` to change the engine, resolver or input. Set `SPLATIVERSE_PARTS` to change where the launcher looks for Navigator. The helper looks beside Navigator for Latentverse and Ray by default. Ray's own `./play` still works without the graph.

## Optional domains

Add a sibling `bodies` checkout on `main`. Its `atlas` command adds named frames and typed references without loading the physical generator. Its `sample` command extends the existing star system and needs Qt 6 Core. The original `system` command retains its star root and saved worlds.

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

## Interactive system build

With the sibling layout above, configure Ray using its build instructions first. Install NumPy for the Python interpreter used by CMake and allow it to write to Ray’s planet scene directory. The `planet_models` target generates vegetation and town resources omitted from Git. The interactive session also requires Qt 6 and the Bodies programs.

```sh
cmake --build ray/build --target ray planet_models wind_fetch
cmake -S bodies -B bodies/build
cmake --build bodies/build
cmake -S navigator -B navigator/build
cmake --build navigator/build
./splativerse/splat 190
```

For [the living coast](../tutorials/sky-and-coast.md), clone
[Life](https://github.com/splativerse/life) beside Bodies. From the common
parent, replace the Bodies configure line with
`cmake -S bodies -B bodies/build -DLIFE="$PWD/life"`. Finish the builds
in the order shown and select `--with biosphere` on launch. The weather
example works without Life.

For a different Ray location, set `RAY` to its executable and `SCENES` to its scenes directory for `splat`. Pass `--ray FILE` to `play`. See the [crossing build](../tutorials/meadow-to-moon.md#build-the-siblings) for the current compatible set. The earlier standalone interface used [Latentverse](https://github.com/splativerse/latentverse/commit/f97be30), [Bodies](https://github.com/splativerse/bodies/commit/1e9d12c), [Ray](https://github.com/splativerse/ray/commit/61138cc) and [Navigator](https://github.com/splativerse/navigator/commit/21ea8ad).

## Interactive startup

The launcher chooses the initial request. The session owns the work.
Navigator can open before a body exists, as allowed by
[ADR-104](../architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md).
Neither the animation nor a timer decides when to advance.

```mermaid
sequenceDiagram
    participant T as Terminal
    participant S as Session
    participant N as Navigator
    participant B as Bodies
    participant R as Ray
    S->>N: Opening snapshot, system pending
    S->>B: Resolve initial system on a worker
    T->>S: help
    S-->>T: Commands
    B-->>S: Bodies and places
    S-->>N: Publish system
    opt Authored orbit
        S->>B: Prepare opening scene on a worker
        N->>S: Inspect another body
        S-->>N: Change focus
        B-->>S: Scene and resources
        S->>R: Dispatch the original orbit through go
        R-->>S: Acknowledge the view
        S-->>N: Loading complete
    end
```

The ordinary launcher first tries a compatible saved observer. The session
regenerates its scene on the initial worker. If no compatible save exists,
kept systems 190, 278 and 1797 supply opening orbits. Use `--browse`
to defer the first render. A terminal-only, headless, scripted, explicit
scene or resumed start leaves the opening decision to its caller.
Piped terminal-only and headless clients receive a complete first system.

An interactive client can see `startup.phase` progress from `system` to
`scene`, or miss a phase entirely if it attaches later. Read the current
snapshot before listening for changes. An empty body list is valid during
generation. The command queue holds dependent requests until providers
are available. Each worker hands its result back to the session thread.
Later system changes, edits, scene builds and crossing preparation use a
single provider worker. A newly attached client can read `preparing` in
its snapshot. Dependent commands queue behind the request. Help, log
inspection and cancellation remain available. The session applies results
in order and can combine intermediate live edits into one rendered view.
Explicit `cross resume` validation and final export writes still take place
on the session thread.

Once dispatched, follow Ray's `loading` result separately. On a compatible
direct switch Ray can retain the device, pipeline cache and previous
image. A held image still belongs to the previous camera. Scene resources
and pipeline objects rebuild, and vegetation can refine after the first
frame. See the [recording procedure](../../programs/README.md#check-interactive-startup)
and [Ray cache contract](https://github.com/splativerse/ray/blob/main/docs/shader-startup.md).

## Graph profiles

Use the [graph inventory and repeatable baseline](graph-first-generation.md#what-works-today)
to distinguish an exported schema, an authored placement path, a
calculated property and a bounded population. Each answers a different
question about the world.

`splat graph` starts a resolver for one query. It needs Python 3 and the selected graph executable. It runs without the terminal editor, Navigator or a display. Add `--with-ray` to register the configured engine's forms.

| Profile | Resolver | Modules | Default world for queries |
| --- | --- | --- | --- |
| `local` (default) | Latentverse scene | Base frames and scenes | Application showcase |
| `planet` | Bodies atlas | Planets and moons | Application showcase |
| `region` | Bodies sample | Landscape, regional ice and biosphere | Explicit `--world` required for instances |
| `atlas` | Bodies atlas | Seven named extensions | Bodies atlas example |

Select one of `--schema`, `--path ID`, `--resolve ID` or `--inspect ID.PROPERTY`. Schema export reads no instances. Its `extensions` list gives the registered names and requirements. Other queries accept `--world FILE` to override the example. A module makes a kind available. The selected world still has to supply or generate the instance.

For a custom selection, pass `--profile FILE.json` with the same two keys as the [planet profile](../../profiles/planet.json). For example, this profile enables just stellar and planetary frames.

```json
{"graph":"bodies.atlas","modules":["bodies.stars","bodies.planets"]}
```

The [region profile](../../profiles/region.json) selects registered
providers in a Life-enabled Bodies build. A custom profile such as
`{"graph":"bodies.sample","modules":["bodies.landscape"]}` works without
Life. An empty sampler selection keeps its base providers. Use
[`--sample`](../../programs/README.md#query-a-region-before-rendering)
for a point or footprint. All sampler instance queries require
a world file, including custom selections.

Custom atlas and local profiles default to the showcase. The application maps provider IDs to installed binaries. Profiles cannot name executables. An empty atlas selection is an error because the underlying atlas command would enable every module. A local scene requires an empty extension list. Run `python3 tests/profiles.py` in the application checkout with Latentverse and Bodies built to verify profile selection. These profiles currently apply to graph queries only. The generated system session and catalog playback keep their own configurations.

## Compare the schemas

After building the optional atlas, run these commands from the parent directory. Each command renders the schema exported by the selected executable as a local HTML page. Omit the pipe and redirection to inspect JSON directly.

```sh
latentverse/build/scene --schema | python3 latentverse/schema.py > local.html
./splativerse/play --schema | python3 latentverse/schema.py > ray.html
./splativerse/play --graph bodies/build/bin/atlas --schema | python3 latentverse/schema.py > atlas.html
```

| Export | What to check |
| --- | --- |
| `local.html` | The only kinds are `frame` and `scene`. There are no engine capabilities. |
| `ray.html` | Only `capabilities` changes. Even if Ray advertises a `planet` form, the graph still has the same two kinds. |
| `atlas.html` | The selected extensions add kinds, properties and relationships. Ray's advertised forms stay the same. |

The schema describes legal relationships. To see actual instances, inspect `studio` with the atlas command above. Its path goes through the planet `home` under the system `binary`. The planet's `orbits` reference points to `centre`, which does not become its parent.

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

- [ADR-100](../architecture/world/ADR-100-anchored-entities-and-point-queries.md) specifies placement and point queries.
- [ADR-101](../architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) separates the graph, spatial index and rendering hierarchy.
