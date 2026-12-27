---
id: 01.002.R
domain: world
mode: reference
related:
  - "[[ADR-105]]"
  - "[[ADR-104]]"
  - "[[ADR-103]]"
  - "[[ADR-102]]"
  - "[[ADR-101]]"
  - "[[ADR-100]]"
aliases: []
---

# Integration roadmap


The first integrated build should let an observer leave a room on one world, stop in empty space and resume a journey to a moon in another system. The stages below describe planned work. See the [working scene interface](scene-nodes-and-renderer-resources.md) for commands available in the prototype.

## Ownership and module selection

Group related implementations under a repository's `modules/<name>/` where useful. Keep independent entry points for registration and tests. The following map describes ownership. Exact names and directories may evolve.

| Repository | Responsibilities and examples |
| --- | --- |
| [Splativerse](https://github.com/splativerse/splativerse) | `splat`, session runtime, module profiles, trusted resources, authored worlds and shared decisions |
| [Latentverse](https://github.com/splativerse/latentverse) | Generic graph evaluation, schema export and registration. Shared scene, frame and place vocabulary. |
| [Bodies](https://github.com/splativerse/bodies) | Space, galaxies, systems, stars, planets, debris and history in the atlas. Surface providers and adapters, with atmosphere and liquids to follow. |
| [Life](https://github.com/splativerse/life) | Planned modules for what lives where, beginning with the trees, shrubs and grass currently produced in Ray |
| [Structures](https://github.com/splativerse/structures) | Planned modules for built entities, from stromatolites to orbital habitats. Authored assets and generative rules can have separate requirements. |
| [Events](https://github.com/splativerse/events) | Planned modules for occurrences and consequences over simulation time |
| [Ray](https://github.com/splativerse/ray) | Local rendering and simulation, including geometry, materials, lighting, dynamics, splats and shaders |
| [Navigator](https://github.com/splativerse/navigator) | Replaceable terminal, graphical browser, in-view overlays, program browser and reports |

### Example profiles

- **Gallery.** Register local scenes, frames and Ray's forms. Open the Cornell box without astronomical modules. A graph inspector can resolve the asset without opening Ray.
- **Meadow.** Add a surface and local environmental properties. A vegetation module can ask for light, temperature, water and gravity at the placement. An authored building can share that frame without depending on plant generation.
- **Settlement.** Add a generator requiring a suitable site and a builder population. Withhold the population provider and check that the generator reports the missing input while an authored building remains inspectable. A vegetation provider alone supplies no evidence of builders.

These examples illustrate selection. The [Bodies atlas](https://github.com/splativerse/bodies/blob/1e9d12c/atlas/main.cpp) already selects several modules from one binary. [Latentverse](https://github.com/splativerse/latentverse/blob/8d90657/graph.cpp) checks extension requirements before publishing a contribution. The first [graph profiles](scene-nodes-and-renderer-resources.md#graph-profiles) select extensions for headless queries. Applying the same selection to a running interactive session remains planned.

## A. Converge on main

Land graph registration and Ray's local surface gravity first. Follow with the Bodies providers, Navigator against those providers, then the application launcher and resources. Record compatible revisions and a repeatable build. Keep the previous launcher available until the integrated build has had visual review.

Check a standalone optical scene, the kept system 190, its coast and a live observer capture. Account for generated planet assets and local program files. Evaluate the wind diagnostics, shader caching, cloud traversal and lake reflection branches individually against the resulting baseline before cleanup.

## B. Deliver the first integrated experience

| Increment | Working result |
| --- | --- |
| 1. Runtime | One session owns the graph, clock, observer and command service. Inspect the selected modules. Start shader preparation without blocking the terminal. Resolve a scene with no UI. |
| 2. Addresses | Keep world, startup and private session state separate. Restore the displayed pose including roll. Resolve contextual places, generic orbit views, follow and hold. |
| 3. Composition | Place two instances of one resource in distinct local frames. Anchor the Cornell box on a surface. Resolve cameras and lights explicitly. Check joint reflections, local gravity and sampled weather and liquid properties. |
| 4. Clients | Keep direct flight controls. Attach the terminal, Navigator, configurable HUD and read-only observer independently. Support bounded diagnostic programs, reports and captures tied to the displayed view. |
| 5. Discovery | Place two systems across the periodic seam. Browse from the reality root to a moon without moving the observer. Retain the departure breadcrumb. Rebuild the spatial index and recover the same IDs. |
| 6. Travel | Support snap, eased flight and cancellation in empty space. Budget generation and rendering by predicted visibility. Protect the current view and keep refining after arrival. |
| 7. Performance | Compare local tracing, frame time and memory on representative geometry, water and orbital views. Evaluate wider-view reprojection separately before enabling it. |

Composition and clients can proceed independently once the session and address contracts are stable. Check local ray tracing throughout. A change in visible detail must preserve the entity, illumination and simulation time.

## Acceptance journey

Resume inside the meadow's Cornell box. Walk out and ascend to orbit. Browse another system in Navigator while Ray retains the departure view. Start an eased journey, cancel in empty space, save and restart. Resume from that position and land on a distant moon. Run a surface diagnostic, inspect the report and retrieve the same view from a separate observer. Hide all UI and verify that direct flight and session persistence still work.

## References

- [ADR-105](../architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md) defines module selection.
- [ADR-100](../architecture/world/ADR-100-anchored-entities-and-point-queries.md) and [ADR-101](../architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) define composition and spatial selection.
- [ADR-102](../architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md), [ADR-103](../architecture/world/ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md) and [ADR-104](../architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md) cover observer state, scheduling and clients.
