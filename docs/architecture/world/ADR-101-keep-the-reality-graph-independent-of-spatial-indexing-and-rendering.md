---
contract: adr/v1
kind: decision
verb: constrain
capability: entities
basis:
  - evidence: ADR-100
  - evidence: https://github.com/splativerse/latentverse/blob/f0675bc/scene/test.py
  - evidence: https://github.com/splativerse/bodies/blob/e7906ec/atlas/test.py
agent:
  name: codex
  model: gpt-6
status: accepted
date: 2026-12-26
deciders:
  - splativerse
related: [ADR-100, ADR-105]
---

# ADR-101: Keep the reality graph independent of spatial indexing and rendering

## Summary

Keep three questions separate. The reality graph answers *what exists and why*. A spatial index answers *what might be nearby or visible*. Ray decides *how to represent, simulate and trace the selected objects*. The same entity can occupy several index cells and appear as a point, a surface or many primitives while retaining one identity.

This costs a translation step and explicit rules for refreshing derived data. Changing the division is still practical while the examples are the main consumers. Changing the meaning of an address becomes expensive once people save worlds.

## Context

A camera, a sphere and a light are a complete local scene. A gallery on a moving moon needs more information, but the gallery's geometry still has the same dimensions. A planet in a binary system can belong to the system and orbit its barycenter. Neither the way we find the gallery nor the way we trace it should dictate those relationships.

The [three schema exports](../../reference/scene-nodes-and-renderer-resources.md#compare-the-schemas) let us check the vocabulary boundary today. They leave open how much work it will take to maintain a useful neighborhood during rapid travel.

## Decision

### Compose a reality from registered modules

See [the registration and query plan](../../reference/graph-first-generation.md)
for the current inventory, conditional draws and proposed checks. Schema
inspection, spatial search and explaining an individual decision can
each run at a different level of detail.

A reality is one graph instance. Latentverse supplies identity, relationships, evaluation and provenance. Its local scene vocabulary needs only the implicit `world` frame and named scenes. A universe needs no additional root node. A scene can name an authored resource or a generator. The same asset can serve many instances.

A repository may supply several independently selectable modules. Each declares its requirements and contributes kinds, relationships, properties or providers. Validate required kinds, parent edges, properties with units and engine forms before installation. Reject an unsatisfied extension without partially changing the graph. Report the missing requirement to its dependents and keep unrelated queries usable. A module that supplies only facts can run without Ray. Export the assembled schema from the registered declarations. Keep the formulas in code and inspect actual evaluations to see which inputs they used.

Domain modules such as those in Bodies own eligibility, generation and physical facts. One placement parent locates each non-root instance. Typed references such as `orbits` can cross the placement tree. Changing a reference does not move the entry to another parent. Reject cycles in placement and property evaluation. Each relationship specifies which references it allows.

### Derive the view from stable identities

| Structure | Responsibility | What may change independently |
| --- | --- | --- |
| Reality graph | Resolve an entity by ID within a reality and revision. Explain its placement, properties and dependencies. | A new observation can change which facts are requested. |
| Spatial index | Find candidate IDs and bounds for a region and time. Deduplicate results by identity. | Cells can split, wrap, overlap or be rebuilt. |
| Ray's local scene and acceleration structures | Trace geometry and light, simulate local interactions and select suitable detail. | A distant approximation can give way to detailed geometry. |

Navigator selects the observer, clock and trusted resources. The host asks for a bounded neighborhood and resolves placements in a shared local frame. Adapters translate selected instances to forms Ray supports. Keep graph walks and population generation outside the per-ray path. A cache miss can delay detail. It cannot establish that an entity is absent.

Ray owns the meaning of its rendering and simulation forms. Today Navigator registers the output of `ray --forms` on Ray's behalf. A legacy `planet` form advertises a scene instruction. Only a domain module can add a planet kind to this graph. Keep standalone Ray playback available without Latentverse.

## Consequences

- Remove all astronomy modules. A local scene must still resolve and play with its own camera, geometry and light. Remove Ray too and graph inspection must still work.
- Add the atlas. Inspect the studio's placement through the moon and the planet. The planet's orbital reference must leave its placement under the binary system intact.
- When spatial selection and joint rendering arrive, rebuild the index, change detail and return to the same place. Check identity, local offsets, lighting and hit precision. Compare frame cost against direct Ray playback.

The first two checks exercise the prototype. Joint rendering, index maintenance and migration of Ray's built-in landscape logic remain implementation work. The [placement and query contract](ADR-100-anchored-entities-and-point-queries.md) defines the data these steps exchange.

## Alternatives considered

A single tree for ownership, search and rendering would make a cell split or a detail change affect saved paths. A mandatory star system would impose unrelated dependencies on a physics scene. Expanding every sample into a graph node would put camera-dependent work into persistent world state. Separate structures let each change at its own rate.
