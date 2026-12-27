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

## Separating the light source from the receiving body

An observer can move between systems. At a location and time the graph
must be able to answer three independent questions. What emits light?
What lies along the ray? What is the surface made of? A classification
such as "ice world" can help a visitor find candidates. It cannot answer
any of those questions on its own.

```mermaid
flowchart LR
    C[Catalogue and seed] --> G[Resolved graph at time t]
    P[Registered physical models] --> G
    G --> S[Light sources in local frame]
    G --> M[Medium and surface]
    S --> A[Scene adapter]
    M --> A
    A --> R[Ray]
    G --> D[Standpoint regions]
    D --> N[Navigator map and palette]
    S --> N
    N --> H[Indexed colors, outlines and light directions]
    H --> R
    R -->|Live pose and picks| V[Session]
    V -->|Follow enabled| N
```

| Boundary | What crosses it | What remains local |
| --- | --- | --- |
| Neighborhood → system | Stable host recipe and the original catalogue frame | The provider estimates stellar properties. The session keeps the original frame for a return trip. |
| Geology → graph | Heat budget, ice thickness and a qualified melt result | The [ice model](https://github.com/splativerse/bodies/blob/main/system/geology.md) can decline a case. A possible buried ocean never implies a visible sea. |
| Graph → scene adapter | Source directions, apparent radii, incident light, local material and medium | The adapter maps supported quantities to Ray and reports approximations. A missing property and an explicit vacuum have different meanings. |
| Map → HUD | Region indices, palette, paths and directions in one geographic frame | Navigator assigns colors. Ray projects them over the reference sphere. A region tint never changes the surface material or a clean capture. |
| Ray → session | Live pose for the active scene, plus independent picks | Following can move a marker without issuing travel commands. The connection works with the command palette closed. |

### Compare one ridge under six skies

![Three pairs of Ray views of the same desert ridge under cool, solar-temperature and hot stars, with air on the left and vacuum on the right](figures/stellar-light.jpg)

Read across to remove scattering. The distant ridges remain lit in vacuum
while the bright horizon disappears. Read down to change the emitter.
The first column shows the current generic atmosphere. The second shows
how the light reaching the rock changes even with a black sky.

These are controlled Ray renders. Start with the resolved `desert` in
`bodies/system/kinds.jsonl`. Hold its incident bolometric flux, source
radius, orbit, surface camera and terrain fixed. Override the resolved
temperature with 3,900, 5,772 or 9,000 K and air retention with
`can stay` or `lost` before passing it to `looks`. This isolates the
rendering inputs. A freshly generated system would change several
quantities together. The [scene tests](https://github.com/splativerse/bodies/blob/main/looks/test.cpp)
also check that removing air preserves the source and terrain.

### Next cases

1. Vary molecular scattering, absorption, pressure and suspended particles
   separately at fixed light and viewing angle. Include a dust-free control.
   [NASA's account of Martian sunsets](https://science.nasa.gov/solar-system/planets/mars/what-does-a-sunrise-sunset-look-like-on-mars/)
   describes how fine dust affects the color near the Sun. Gas identity
   alone cannot specify a sunset color.
2. Supply two stars at distinct angles and temperatures. Compare each
   source alone and together at the same clock time. Check daylight masks,
   incident flux and the shadows of the same ridge. The map and HUD
   accept several light directions today. Procedural host generation and
   the terrain adapter still use one primary sun.
3. Request an unsupported medium or source count and verify that the
   adapter identifies the fallback. Preserve a vacuum scene and a local
   geometry scene as controls without any dependency on planetary physics.

## Observe, orient, decide, act

An observer has a current pose. A Navigator client can compare several
places while that pose stays put or continues to change under direct
flight controls. A picked point is a candidate destination. Store the
candidate separately from the last confirmed observer sample and from
any travel in progress.

```mermaid
flowchart LR
    A[Observe current pose and time] --> B[Orient with map and graph]
    B --> C[Decide on a candidate and expected change]
    C -->|Dismiss or inspect another| B
    C -->|Commit travel| D[Act through the session]
    D --> E[Observe progress and compare actual pose]
    E -->|Arrived, stopped or failed| A
    E -->|Pending| E
```

Ask what each input is allowed to change. During a stationary map check,
clicking changes the candidate. Esc clears it. Neither should move the
camera. For a moving observer, the equivalent expectation is continued
motion without a redirect. At commit, bind the intended destination,
record where the observer actually is and detect a stale candidate.
Use the resulting pose to decide whether travel achieved the expected
change. Cancellation preserves the actual stopping point. A loading
response leaves arrival unconfirmed.

![Navigator beside Ray before and after a Standpoint jump](figures/standpoint-journey.png)

In the top row Navigator has selected 1.2993198° N, 21.8827526° W.
Ray remains at 22° N, 47.1856614° W and 5,000 km. In the lower row,
after **Jump here**, the map marker and Ray agree on the selected
coordinates. Ray reports walking at 284.67 m above the reference
surface. This establishes coordinate agreement. The map and Ray still
have different shoreline models.

The [recorded journey](../../programs/README.md#drive-and-record-navigator)
uses the two clients' independent samples. It compares coordinates to
0.001° per axis, wrapping longitude, requires a change from orbit to a
low altitude and checks Ray's walking mode. It cannot prove which
camera frame the compositor presented. Keep presentation evidence and
persistent resume as separate work.

## Acceptance journey

**Runnable today.** The [explorer program](../../programs/README.md)
exercises the mapped orbital view, a local eased descent, a clean HUD
comparison, camera logging and automatic exit. Run
`./splat 190 --terminal --run explorer --exit-after`. The program uses the
same commands available in the session. It covers one part of the longer
journey below.

**Full journey target**

Resume inside the meadow's Cornell box. Walk out and ascend to orbit. Browse another system in Navigator while Ray retains the departure view. Start an eased journey, cancel in empty space, save and restart. Resume from that position and land on a distant moon. Run a surface diagnostic, inspect the report and retrieve the same view from a separate observer. Hide all UI and verify that direct flight and session persistence still work.

## References

- [ADR-105](../architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md) defines module selection.
- [ADR-100](../architecture/world/ADR-100-anchored-entities-and-point-queries.md) and [ADR-101](../architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) define composition and spatial selection.
- [ADR-102](../architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md), [ADR-103](../architecture/world/ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md) and [ADR-104](../architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md) cover observer state, scheduling and clients.
