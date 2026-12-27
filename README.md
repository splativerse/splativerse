# Splativerse

A universe that grows from one graph, drawn at its real size: from a leaf to a planet as a whole and on to the stars, without a cut in between. The hope behind it is to give a little of the overview effect, what people feel who see the Earth from orbit.

This is the application entry point. It holds [worlds](worlds/showcase.jsonl), a [resource catalog](resources/README.md) and the contracts between the parts. The parts currently build from separate checkouts. A recursive clone of this repository alone does not install them.

The [scene and resource reference](docs/reference/scene-nodes-and-renderer-resources.md) describes the first prototype for attaching an authored scene or a generator to a body or another scene. The [proposed contract](docs/architecture/world/ADR-100-anchored-entities-and-point-queries.md) covers frame ownership, point sampling and standalone Ray compatibility.

## The shape of a world

A reality is one graph instance. The implicit root frame is called `world`. With no domain modules the graph can resolve a local scene. Ray supplies its rendering and simulation vocabulary. A camera, a sphere and a light make a complete example.

A seed and a set of stated facts give modules a starting point. A module offers candidates where they can belong and explains which ones exist. A young star might support a disk and forming planets. A rare engineered habitat might have its own eligibility rule. These are examples of the contract. Neither example is a population model in the current application.

Each instance has a frame. A scene can sit on a moon or ride inside another scene. At a point in that frame, modules can supply facts needed by other modules. A plant might ask how much light and liquid water reach it without knowing the shape of its world.

Navigator lets people ask, travel and inspect. Ray traces and simulates what the application supplies. Its existing landscape code still needs to move behind this boundary.

## Play a local scene

With the [prototype checkouts](docs/reference/scene-nodes-and-renderer-resources.md#interface-boundaries) built beside this repository, try the authored nodes in the example world.

```sh
./play minimal
./play --schema
./play gallery
./play studio
./play optics
./play cornell
./play gems
```

Use `./play gallery --inspect` to see which resource it selects. These views retain the scene's own camera and lights. They do not show the parent terrain.

## The parts and their intended boundaries

| Part | What it is | Knows nothing of |
|---|---|---|
| [ray](https://github.com/splativerse/ray) | The engine, Ray's Bouncy Castle (RBC): shapes, light, splats, streaming, physics | planets, plants, seeds |
| [latentverse](https://github.com/splativerse/latentverse) | The graph. It builds entries out of entries by rules, brings data from any source into one form, and gives the same answer wherever and in whatever order you look | what a star is |
| [navigator](https://github.com/splativerse/navigator) | The application: figures, a command line and windows, for the graph, the engine and every plugin | how a ray is traced |
| [bodies](https://github.com/splativerse/bodies) | Optional modules for spatial relationships, time, stars, planets and debris | life |
| [life](https://github.com/splativerse/life) | Plugin: what grows where, beginning with today's trees and grass. The name is not settled | the renderer |
| [structures](https://github.com/splativerse/structures) | Plugin: what life builds | the renderer |
| [events](https://github.com/splativerse/events) | Plugin: what happens, and when | the renderer |

A repository can supply several modules. Each module declares the kinds, relationships, properties and engine capabilities it requires. An unavailable requirement prevents that module from registering. Independent modules still work. A module can supply facts without having any geometry.

## Planned checkout layout

The following checkout layout is planned once the parts are pinned as submodules.

```sh
git clone --recursive https://github.com/splativerse/splativerse
```

- **Work happens inside a part.** Each submodule is a repository like any other, with its own branches, pull requests and tests. Several people or agents take a worktree each of the part that they change.
- **This repository says what fits together.** A commit here names one version of every part. A set is tried as a branch here, and it reaches `main` when it builds and passes its tests as a whole.
- **No worktrees of this repository itself.** Git's support for a repository with submodules in several worktrees is incomplete. To try two sets at once, clone twice.
- **Every part also builds and passes its tests alone.** If it needs another one for that, the line between them is in the wrong place.

## License

MIT, see [LICENSE](LICENSE). Lists of real stars and other data keep the licenses of their makers and are never part of these repositories.
