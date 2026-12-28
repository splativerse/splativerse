---
contract: adr/v1
kind: decision
verb: add
capability: navigation
basis:
  - precedent: ADR-101
  - evidence: ADR-100
  - operator: aaronsb
    level: directed
    said: "the system navigator should afford us to move all the way up and down that taxonomy"
    via: Splativerse design discussion, 2026-12-26
  - operator: aaronsb
    level: guided
    said: "this means that the navigator becomes a rapid way to explore the universe without actually having to render it in full fidelity"
    via: Splativerse design discussion, 2026-12-26
observable:
  - 'see: Browse from a room to another supercluster without moving the observer or loading the destination in Ray.'
  - 'see: Stop between galaxies, save, reopen and recover the same pose.'
agent:
  name: codex
  model: gpt-6
considered:
  - operator: aaronsb
    said: "navigator sketch: yes, its only when you commit to it. we need to be able to remember where we were at, like a breadcrumb ghost or something though"
    via: Splativerse design discussion, 2026-12-26, after viewing the Navigator sketch, before adding the From breadcrumb
    covers: [browse]
status: accepted
date: 2026-12-26
deciders:
  - Aaron Bockelie
related: [ADR-100, ADR-101, ADR-103, ADR-104]
---

# ADR-102: Keep observer addresses independent of travel

## Summary

Let Navigator explore the reality graph independently of the camera. Only a committed visit moves the observer. Bookmarks, startup, tours and resumed sessions share one way to specify a pose, whether inside a moving vehicle or in empty space.

Keeping a separate browser selection and observer costs an extra indication of where you are. It lets you inspect another galaxy without leaving a room. This decision is **reversible** until we publish a saved address format. Changing frame semantics after that will require migration.

*Confident (browse):* Should browsing leave the camera in place until you commit to a visit?

**Inversion.** A browser that always follows the camera loses the branch you are exploring. A camera that follows every selection loses the view you came from.

## Context

[Navigator](https://github.com/splativerse/navigator/blob/19e49c9/line/README.md) already resolves `go p12 coast` and, at `p12`, `go coast`. Bodies supplies the viewpoint. Ray's landscape address identifies a recipe and a camera on it. Two instances can share the recipe. A room can move with its host. A stopped observer can be far from every host. We need to preserve what the explorer meant in all three cases.

The following describes a proposed interface. The [working examples](../../reference/scene-nodes-and-renderer-resources.md) exercise graph paths and standalone playback. They do not yet implement universal navigation or startup files.

## Decision

### Browse the graph without travelling

Navigator shows a small part of the graph at a time. Read the selected node, its ancestors, a bounded page of children, named places and typed links from the registered providers. Use labels, bounds and simple diagrams. Expand on demand and abandon obsolete requests on a change of selection. Browsing must work with Ray closed and must never require generating the destination's full scene.

Navigator also exposes the registry for inspection. Ask Latentverse which modules supply a kind, relationship, value or generator and let those providers evaluate it. Show the inputs, units, revision, time and provenance where available. For a statistic name the population and distinguish an exact count, a sample and an estimate. A count of ten planets among sixteen loaded objects says nothing about how many planets exist in the surrounding galaxy. Keep unknown or unevaluated values distinct from zero. A deterministic generator can still require sampling to estimate a population.

The sketch shows one reality root in two styles. The explorer can climb from a room to that root and descend into another supercluster while the camera stays by the emerald.

![Two branches under the same gridded torus, shown plain and with optional hatching. The camera and From breadcrumb remain at the emerald while crater-17 is selected.](figures/ADR-102-navigator.svg)

- Keep the selection path and a subdued **From** breadcrumb for the point of departure. Selecting the breadcrumb restores browser context. Keep the actual departure address for a return visit, even if the user stops halfway. A new committed journey replaces it. Browsing alone never overwrites it.
- Follow placement parents up to the implicit `world` and children down as far as providers allow. A path might include a supercluster, cluster, group, galaxy, star cluster, system, planet, moon, scene and place. Every intermediate kind is optional. Show cross-links such as `orbits` separately. A planet can orbit a barycenter while its parent remains the system.
- For periodic three-axis space, Navigator can draw the root as a gridded torus labelled T³. The icon hints at wrapping. It is a schematic of the topology, not an object in space. Navigator alone may read the optional startup preference `universe frosting` to overlay diagonal hatching on top. Leave it off by default. Keep the preference out of world data, addresses, generation and Ray. Other realities can use a plain root.

### Resolve a destination once

| Concept | Meaning |
| --- | --- |
| Address | A pose in a named frame of a particular reality and generation revision. |
| Place | A named address attached to an instance. A module may register authored or generated places. Personal bookmarks can live in a private overlay. |
| View | A camera rule such as orbit. Fit the entity's bounds to the field of view, with optional provider preferences. A teapot and a galaxy use the same rule. |
| Transition | How the observer reaches a resolved pose. Use eased travel for `go` and an immediate switch when ready for `snap`. |

The CLI, completion and graphical browser share a resolver. Resolve each token in the scope established by the preceding one. Start a relative lookup in the active context and an absolute path at the reality root. On ambiguity list candidates and stay put. Persist resolved instance IDs and frame identifiers so an alias or a change of selection cannot redirect a saved visit.

| Proposed input | Meaning |
| --- | --- |
| `go p12` or `orbit p12` | Frame the bounded planet from the current system. Orbit is the default for a bounded entity without a preferred view. |
| `go p12 coast` or `go coast` at `p12` | Resolve a named place supplied by the coastline provider. |
| `go p12 cornell-meadow emerald` | Visit a viewpoint in a particular instance of the room. |
| `go up` or `go home` | Visit the enclosing entity or the configured start. Browsing up alone moves only the selection. |
| `snap /s831/c16/g28/gal7021/sys983277/p4/m2/crater-17` | Visit a moon's crater from another supercluster. In that system `snap p4 m2 crater-17` resolves to the same pose. |

The paths are illustrative. Tab after `go p12 ` can list applicable children, places and views. A grouping with no bounds or camera can still be browsed. Offer a visit only when the destination can resolve a pose.

Later, render the same destination as a clickable label in Navigator or an OSC 8 hyperlink in a supporting terminal. Selecting the link should inspect the destination. Keep a readable plain-text address for copying. Never treat link text as an executable command.

### Keep a pose meaningful when its surroundings move

An address specifies **reality and revision**, **frame**, **position** and **orientation**. The frame identifies a stable instance and coordinate convention. A surface might use north and east degrees and metres above a reference sphere. A cabin can use local metres. Preserve roll as well as heading and pitch, or use a unit quaternion in the named frame. A target point is shorthand when the frame supplies an unambiguous up direction.

- **Follow** makes the local pose authoritative. Re-evaluate the anchor at the chosen simulation instant. A passenger stays aboard. Any spatial snapshot is evidence of where the passenger was at its recorded time. Report an unavailable revision or anchor before offering a fallback.
- **Hold** makes the pose in the reality's spatial frame authoritative. A ship can move away. No nearby entity is required. Keep simulation time and an optional contextual selection separate from the pose.

The [Bodies atlas](https://github.com/splativerse/bodies/blob/1e9d12c/atlas/space.h) demonstrates a periodic space with 2⁹⁰ metres per axis and 2³⁰ metres per cell. Each axis carries an integer cell and a local displacement in metres, such as `1827364517283612:123456.789`. Preserve both parts across serialization. Evaluate nearby transforms in a shared frame, subtract the local origin before sending coordinates to Ray and preserve orientation across changes of origin. A graph path alone supplies no physical displacement between galaxies.

### Keep one session for the terminal and windows

Keep the invoking terminal attached to the foreground session. A command typed in Kitty, a command typed in Navigator and a click on a graph node use the same command interpreter, selection, history and graph state. A new window receives a snapshot and then changes. Closing either graphical window leaves an interactive terminal usable. Quitting the session ends its children.

Print ordinary answers on standard output and diagnostics on standard error. Offer an explicit structured event log independent of terminal verbosity. Keep the prompt editable during background work. Slow generation, graphics startup and logging must eventually run outside the input loop. Some provider calls in the prototype still wait synchronously.

Build on Navigator's existing `ray_line` process. It holds a generated system today. Generalize its graph access behind the same session boundary so launchers and windows never need their own copies of the world model. Ray can be queried for capabilities before opening a render window. Keep its rendering process available across visits and let a subsequent visit reopen it after it closes.

### Let people and agents observe independently

A passenger can subscribe to a snapshot and changes, inspect a local copy of the data and ask for an image of the running renderer. A slow or disconnected reader must never hold up the operator. Bound outstanding captures and drop lagging subscriptions. Require a new snapshot on reconnect. Requesting a frame must leave camera, selection and pending input alone.

Keep observation separate from control. An invited controller uses the shared command path with visible attribution. An independent explorer needs its own selection and observer in the same reality. The first prototype supports local observation and a separate trusted control socket. Separate cameras, delegated permissions and frame identifiers tying each image to its pose and clock remain future work.

The [replaceable UI module](ADR-104-make-the-user-interface-a-replaceable-module.md) presents this state in windows, terminal output or optional overlays. Switching interfaces preserves the observer and world.

### Start and resume with the same resolver

Make `splat` the application entry point. Keep `world.jsonl` for what exists, `startup.json` for the authored opening and `session.json` for the explorer's private last successful state. These examples illustrate intent while the file format is still open.

The [Cornell meadow](https://github.com/splativerse/ray/blob/61138cc/scenes/planet/cornell-meadow.scene#L15-L36) currently puts the box and camera directly in landscape coordinates. Give the box a frame at the top centre of its floor, `[800, 221.34, -130]`, with axes unchanged. Subtracting that origin from the `front` camera and target yields this opening for a proposed anchored instance.

```json
{
  "reality": "showcase",
  "revision": 1,
  "observer": {
    "frame": "cornell-meadow",
    "position": [13, 3.2, -0.6],
    "target": [0, 1.8, -0.35]
  },
  "clock": {"seconds": 0, "paused": true},
  "resume": true
}
```

A world can instead name an opening view and let Navigator resolve it at startup.

```json
{
  "reality": "showcase",
  "revision": 1,
  "context": "system-190",
  "destination": "p12",
  "view": "orbit",
  "transition": "instant",
  "resume": true
}
```

1. Honour an explicitly supplied address or startup file first. Report an invalid explicit request.
2. Otherwise resume a compatible saved session when enabled.
3. Use the world's authored opening when there is no usable session.
4. Fall back to a minimal local scene if the world has no usable opening. Explain any failed restore and preserve the previous save.

Save the last successfully presented pose and clock atomically on normal exit. Do not persist an unfinished journey as an arrival. Navigator can edit the opening separately from private state.

### First implementation of an interrupted crossing

The [meadow to moon route](../../tutorials/meadow-to-moon.md) exercises a
bounded case of this decision. One local scene or passage is active in
Ray. The application supplies placement resources. The session currently
lives in Navigator's non-widget command service. The geographic renderer
address alone cannot identify a moon because several local views can use
the same terrain. Keep the catalogue, host and selected body with it.

```text
Spatial browse ──► session candidate ◄── Bodies neighborhood
                         │ explicit cross start
                         ▼
Bodies route ──► session route + sky ──► Ray world camera
                         ▲                     │ stop or Esc
                         │                     ▼
resume ────────► validate and rebuild ◄── saved pose + route identity
                         │ continue
                         ▼
                  destination marker ──► explicit moon view ──► site sample
```

A stop acknowledgement supplies the actual position, forward, up and
lens. The session atomically records a confirmed stop in
`sessions/<key>/crossing.json`. The graph profile and home reality
determine the key. Arrival marks that slot complete to prevent an old
stop from replaying. A restart validates the catalogue and home reality,
regenerates the provider output and checks its digest before starting
Ray. It restores numeric camera arguments in the regenerated scene.
The route holds a fixed clock and local Cartesian frame. The [recorded
crossing](../../../programs/README.md#record-a-crossing) checks the stop
across processes.

### Local measurements

A command barrier can request the live camera immediately after preceding
commands. The session validates that pose against the active Ray scene
and passes a copy of its observer and clock to a [registered diagnostic](../../../programs/README.md#tool-registration-and-composition).
The operation may finish after the observer moves. Its report stays bound
to the original site. A live sample cannot replace a completed frame in a
checkpoint. A report cannot issue commands.

```text
Ray live camera → session pose + host + clock → snapshot → tool → files
Navigator focus → possible destination → explicit travel → Ray
```

### Ordinary observer checkpoint

The session owns the association between the rendered scene and its
source. Navigator may already be browsing another system when Ray closes.

```text
Ray completes a frame  ──► pose + lens + frame + scene clock
                                      │
session binds home, host and recipe ──┴──► private session.json
                                                   │
next launch ──► rebuild anchor ──► compare revision ◄┘
                                         │ match
                                         ▼
                              restore camera in Ray
                                         │
                              completed frame ──► restored
```

A checkpoint names a generated body and place or a scene in the installed
catalogue. The session verifies the profile, home identity, checksum and
top-level scene digest before replaying numeric camera data. No saved
command or temporary scene path runs. A failed or unfinished load leaves
the existing checkpoint intact. The [recovery journey](../../../programs/README.md#check-observer-recovery)
covers both a successful restart and an interrupted replacement.

Completion means the GPU finished the frame. The optional [Wayland probe](https://github.com/splativerse/ray/blob/main/docs/presentation.md)
records surface timing separately. Transitive asset revisions, moving frames and a shared
simulation timeline remain open. A camera checkpoint carries the scene
clock and pause state. It cannot reconstruct an evolving physics history.

## Consequences

- With Ray closed, browse both ways through the [atlas example](https://github.com/splativerse/bodies/blob/1e9d12c/atlas/example.jsonl), then try a standalone scene directly under `world`. The selection path must work in both. Changing the root hatch must leave every graph query unchanged.
- For the first composition check, move the meadow's anchor and compare the front and looking-out views against the original, including the light through the roof and reflections. Two boxes sharing one asset must restore distinct bookmarks.
- Stop in a void, quit and resume. Check orientation, offsets and time across a periodic seam. These are integration checks for the proposed [travel contract](ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md).

## Alternatives considered

A single spatial triple loses the intent to ride with a moving object. A hierarchy alone cannot express a stop in empty space. Saving the last camera into the shared world would change the opening for every other explorer. Keeping the pose, browse selection and transition separate costs more state but lets each change independently.

## Live observer and persistence

The session host owns the latest valid live pose independently of any
open windows. Follow changes the map marker. Browsing a different system
leaves the observer attached to its original scene until travel begins.

```text
Ray camera ── live pose ──► SessionPose ──► watch clients
                               │
                               └── Follow on ──► Navigator marker
Ray GPU completion ───────► session.json     (ordinary exit)
Ray stop acknowledgement ► crossing.json    (interrupted journey)
```

A subscriber reads `now.session` and later session changes. During a
scene change or disconnection, absence of a pose means unavailable.
The shared epoch is currently paused at zero. Neither camera flight time
nor Ray's local animation clock advances it. Moving ephemerides and
arbitrary time control remain future work. Keep renderer time in the
ordinary checkpoint to restore animation playback.
