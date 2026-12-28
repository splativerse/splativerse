---
contract: adr/v1
kind: decision
verb: constrain
capability: presentation
basis:
  - precedent: ADR-101
  - precedent: ADR-102
  - operator: aaronsb
    level: directed
    said: "I'd say that the entire ui is a module"
    via: Splativerse design discussion, 2026-12-26
  - operator: aaronsb
    level: directed
    said: "it could be swapped out for something else if desired"
    via: Splativerse design discussion, 2026-12-26
observable:
  - 'see: A replacement client can inspect a session and request the same view without importing Navigator widgets.'
  - 'see: A headless session can resolve an address with no menu, terminal editor or HUD present.'
agent:
  name: codex
  model: gpt-6
considered:
  - operator: aaronsb
    said: "otherwise we're going to get code coupling we dont want"
    via: Splativerse design discussion, 2026-12-26, after the four-mode HUD sketch and before the formal probe
status: accepted
date: 2026-12-26
deciders:
  - Aaron Bockelie
related: [ADR-101, ADR-102, ADR-103, ADR-105]
---

# ADR-104: Make the user interface a replaceable module

## Summary

Make the entire user interface replaceable. Treat Navigator's windows, the terminal editor, menus and in-view graphics as presentations of one session. A different UI can keep the same world, observer, renderer and command meanings.

This costs an explicit boundary between actions and their presentation. The choice is **reversible** while the clients ship together and expensive once external clients depend on a published interface.

*Confident (replacement):* Should replacing the entire UI leave the graph and rendering engine usable without the original interface?

**Inversion.** Replacing only the theme leaves behaviour coupled to widgets. Giving each interface its own world model makes clients disagree. Share the session and let each interface choose how to present it.

## Context

The [existing session host](https://github.com/splativerse/navigator/blob/ac12202/line/main.cpp) already lets a terminal, Navigator windows and a local observer share a generated system. It also wires up the terminal editor, pictures and child processes in one place. Ray has a separate workspace. Putting graphical policy into the graph or renderer would require changing them every time a new control surface appears.

## Decision

### Define the boundary by what can disappear

| Owner | Responsibilities |
| --- | --- |
| Session host | Resolve commands and addresses, manage observers and the clock, expose snapshots and changes, coordinate work and enforce permissions. Keep the host usable without graphical or terminal presentation. |
| Latentverse and registered providers | Expose the available vocabulary and evaluate queries, including value provenance, bounds and frame directions. A UI choice must never affect generation. |
| Ray | Render and simulate, accept camera actions, report actual view state and return images. Support a small optional drawing surface over the rendered frame. Keep standalone playback. |
| UI module | Map input to actions. Format answers and diagnostics. Own layouts, menus, diagrams, overlay composition, visibility and styling. Offer only the surfaces the client needs. |

The host selects a compatible UI module or runs without one. A module declares the actions, queries and drawing capabilities it needs. Attach to a session by reading its current snapshot, then follow changes. Submit typed requests through the same validation path as terminal commands. Detaching releases input focus, subscriptions and presentation resources without altering the world. Ending the session is an explicit host action.

A client can use the data interface directly. A headless agent needs no widget toolkit, terminal escape parser or simulated mouse clicks. A replacement UI must never have to scrape a human-readable table. Keep Qt widgets, Kitty graphics sequences and menu identifiers on their respective presentation side. A UI module is an application dependency. It adds no required kinds to the reality graph.

The [navigation contract](ADR-102-keep-observer-addresses-independent-of-travel.md) defines selection, observer state and access for passengers. The existing session is a starting point. A stable plugin ABI, dynamic library loader and in-process hot swapping are outside this decision.

### Attach during startup

Treat system availability, scene preparation and renderer readiness as
separate events. A client can connect while providers are working. It can
answer commands and display progress using the session snapshot, then
offer inspection as data arrives. Browsing must leave an already requested
observer destination intact. A progress animation may disappear immediately.
See the [interactive startup sequence](../../reference/scene-nodes-and-renderer-resources.md#interactive-startup).

### Keep the default Ray view unobstructed

Ray retains its direct controls and standalone operation. A local camera change must supersede stale guidance. Treat the actual displayed pose as authoritative for handoff. Browsing an unrelated object must never steer the camera. Navigator keeps the star system diagrams, registry, tables and reports.

Use familiar Common User Access menu behaviour and keyboard shortcuts for discovery. Repurpose the menus around exploring, framing a target, capturing a view and finding controls. The original editor layout, menu contents and workflows can all change.

Four presets provide starting points for the same independent layers. The sketch holds the scene and camera fixed.

![None leaves a clear scene. Minimal adds a selected moon tag, readout and control hint. Full shows a translucent menu. Maximum shows a solid menu, orbit path, places and compass.](figures/ADR-104-portal.svg)

| Preset | Initial layers |
| --- | --- |
| None | Unobstructed scene with direct controls still active. |
| Minimal | Compact status, a tag on the clicked object and a contextual control hint strip. |
| Full | Minimal plus the menu bar across the top. |
| Maximum | Full plus projected orbit paths, points of interest and an orientation guide. |

Allow any combination, such as a compass and orbit paths without a menu or labels. Hide all temporarily and restore the exact previous mix. Keep solid or translucent menu backgrounds a separate preference with opaque text and focus highlights. Draw over the scene without resizing the viewport. Keep overlays out of lighting and distinguish a clean scene capture from one that includes the UI.

Keep the implementation small. Each layer consumes available data independently and emits a bounded set of paths, markers, labels or hints. Cull and thin crowded labels while retaining the selection. The UI module owns presentation preferences. Ray projects these shapes using the live camera. Navigator can use the same data for diagrams. Neither renderer needs to reproduce provider formulas or enumerate every kind of world.

### Ask the active frame for orientation

A frame provider may supply named directions and their validity at the observer's position and time. These examples are suggested labels. Exact conventions belong to the provider.

| Frame | Useful orientation cues |
| --- | --- |
| Local scene or Cornell box | Local X, Y, Z axes. |
| Body surface | North, east and their opposites where defined, plus the local surface normal. |
| Star system | Direction to the selected star or barycenter and a declared reference plane with its normal. |
| Galaxy | Coreward and outward, spinward and opposite, plus a disk normal when meaningful. |
| Periodic space | Positive and negative X, Y, Z in the reality frame. Show a bearing to a selected destination using periodic displacement. No privileged centre or edge. |

Fall back to labelled frame axes when a direction is undefined, for example at a pole or in a galaxy without a coherent disk. Switching the guide must never rotate the camera or change a saved address.

## Consequences

- Start without a graphical module. Inspect the registered schema and a property. Attach a second client and compare identities, units and provenance. Detach and verify the first client still works.
- Replace the default UI with a small client that selects a target, requests a view and reads the frame. No change to a domain provider or Ray's tracing code should be necessary.
- Toggle each overlay and hide all. At a fixed clock and pose, verify that the scene image, camera and selected target remain unchanged. Remove the orientation provider and check the local axes fallback.
- Today the session supports a terminal, Qt windows and observation over local sockets. Extract presentation dependencies incrementally as a second client needs them. The presets and generic overlay interface remain proposals.

## Alternatives considered

A fixed interface with replaceable colours cannot replace a control scheme. Embedding the Navigator widget tree in Ray couples the renderer to the graph inspector. Requiring every client to implement navigation and evaluation duplicates state and makes independent clients hard to reconcile.

## References

- [Ray's workspace menus](https://github.com/splativerse/ray/blob/61138cc/src/apps/ray/workspace.cpp#L193-L273) illustrate the interaction style. The original menu contents are replaceable.
- JcDent, [Tiny Combat Arena preview in 7 screenshots](https://www.barreldrill.com/tiny-combat-arena-preview-in-7-screenshots/), 2022. The exterior views illustrate compact status text near the edge and small markers near the subject.
