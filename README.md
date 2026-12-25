# Splativerse

A universe that grows from one graph, drawn at its real size: from a leaf to a planet as a whole and on to the stars, without a cut in between. The hope behind it is to give a little of the overview effect, what people feel who see the Earth from orbit.

This is the meta repository. It holds no code of its own. It ties the parts together as submodules, in versions that work with each other, and it is the place to clone.

**It is being set up.** Today everything still lives in [aaronsb/ray](https://github.com/aaronsb/ray). The work under way there gets finished first, and then the parts move here one by one, with their history.

## The parts

| Part | What it is | Knows nothing of |
|---|---|---|
| **ray** | The engine, Ray's Bouncy Castle (RBC): shapes, light, splats, streaming, physics | planets, plants, seeds |
| **latentverse** | The graph. It builds entries out of entries by rules, brings data from any source into one form, and gives the same answer wherever and in whatever order you look | what a star is |
| **navigator** | The application: figures, a command line and windows, for the graph, the engine and every plugin | how a ray is traced |
| **bodies** | Plugin: stars, planets, moons, from dust to galaxies | life |
| **life** | Plugin: what grows where, beginning with today's trees and grass. The name is not settled | the renderer |
| **structures** | Plugin: what life builds | the renderer |
| **events** | Plugin: what happens, and when | the renderer |

A plugin has two contracts. With latentverse it shares facts: it reads the graph and adds to it under its own name, and it changes nothing that another has said. With ray it answers one question in the engine's own words: what stands in this box at this size, and what stands in for it from afar? Take a plugin out, and everything else is as before.

A first version of a plugin may look like programmer's art. What counts is that it reacts to its causes.

## How to work here

Once the parts are in:

```sh
git clone --recursive https://github.com/splativerse/splativerse
```

- **Work happens inside a part.** Each submodule is a repository like any other, with its own branches, pull requests and tests. Several people or agents take a worktree each of the part that they change.
- **This repository says what fits together.** A commit here names one version of every part. A set is tried as a branch here, and it reaches `main` when it builds and passes its tests as a whole.
- **No worktrees of this repository itself.** Git's support for a repository with submodules in several worktrees is incomplete. To try two sets at once, clone twice.
- **Every part also builds and passes its tests alone.** If it needs another one for that, the line between them is in the wrong place.

## License

MIT, see [LICENSE](LICENSE). Lists of real stars and other data keep the licenses of their makers and are never part of these repositories.
