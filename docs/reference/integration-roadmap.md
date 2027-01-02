---
id: 01.002.R
domain: world
mode: reference
related:
  - "[[ADR-113]]"
  - "[[ADR-107]]"
  - "[[ADR-106]]"
  - "[[ADR-105]]"
  - "[[ADR-104]]"
  - "[[ADR-103]]"
  - "[[ADR-102]]"
  - "[[ADR-101]]"
  - "[[ADR-100]]"
aliases: []
---

# Integration roadmap

**Integration priority** · Compare the [local Studies](https://github.com/splativerse/studies)
with ordinary visits across the range of generated systems. Trace each
capability from a reproducible experiment through its provider and graph
registration to a visible or audible result. Look for lost variation
between world generation, orbital views and nearby geometry and materials.
Use the [M8 river cases](module-delivery.md#m8-deterministic-environmental-diversity)
for flow and replay regressions only. Keep
[online terrain](module-delivery.md#m78-runtime-terrain-diffusion) opt-in
and retain its separate [release gates](module-delivery.md#release-gates).

**Field controls** · [M7.7 Planet Lab field loop](module-delivery.md#m77-planet-lab-field-loop).
Compare the same site in Studies, the graph, the worker and Ray. Start
with Q8 relief, a coastal fan and an Atmos rain shadow. Carry that
evidence into substrate and recruitment decisions, then test how well
Ray preserves each landscape from a walk to orbit. Keep the
[M7.6 registration checks](module-delivery.md#m76-studies-capabilities-through-modules)
and [fir stand](module-delivery.md#first-field-results) as controls.
Keep the [weather controls](module-delivery.md#weather-acceptance-checklist)
and the [delivery order](module-delivery.md#delivery-order) for regression
and retirement checks.

[Online terrain checks](module-delivery.md#online-terrain-checks) retain
the current approach and re-entry behavior as a comparison for live travel.

The [M7 goal register](milestone-7.md#m7-goal-register) retains the field
checks for atmosphere, terrain, deposits, living cover and regional weather.
[Query a world before rendering it](graph-first-generation.md) supplies
the flower, neighbouring gap and shared ground controls.
[Ray #134](https://github.com/splativerse/ray/issues/134) closed with a
recommendation to defer a general curved primitive.

[Sixth milestone · Continuous detail and planetary weather](milestone-6.md) · [Shared main checkpoint](milestone-6.md#shared-main-checkpoint)

[Fifth milestone · Continuous worlds](milestone-5.md)

[Fourth milestone · Honest procedural generation, objects on surfaces and motion](milestone-4.md)


The [first recorded route](../tutorials/meadow-to-moon.md) connects a room on one world, a stop in empty space and a moon in another system. The stages below include longer-term goals beyond this route. See the [working scene interface](scene-nodes-and-renderer-resources.md) for commands available in the prototype.

## Ownership and module selection

Group related implementations under a repository's `modules/<name>/` where useful. Keep independent entry points for registration and tests. The following map describes ownership. Exact names and directories may evolve.

| Repository | Responsibilities and examples |
| --- | --- |
| [Splativerse](https://github.com/splativerse/splativerse) | `splat`, session runtime, module profiles, trusted resources, authored worlds and shared decisions |
| [Latentverse](https://github.com/splativerse/latentverse) | Generic graph evaluation, schema export and registration. Shared scene, frame and place vocabulary. |
| [Bodies](https://github.com/splativerse/bodies) | Space, galaxies, systems, stars, planets, debris and history in the atlas. Surface, atmosphere, liquid and mineral providers, with placement and scene adapters. |
| [Life](https://github.com/splativerse/life) | Optional native plant lineages, growth forms, placement evidence and optical detail. See the [flowering stand](../../programs/README.md#check-a-flower-and-a-nearby-gap). |
| [Structures](https://github.com/splativerse/structures) | Rust adapter for one geographically anchored asset group. A future construction generator can require a builder population independently. |
| [Events](https://github.com/splativerse/events) | Planned modules for occurrences and consequences over simulation time |
| [Ray](https://github.com/splativerse/ray) | Local rendering and simulation, including geometry, materials, lighting, dynamics, splats and shaders |
| [Navigator](https://github.com/splativerse/navigator) | Replaceable terminal, graphical browser, in-view overlays, program browser and reports |

### Example profiles

- **Gallery.** Register local scenes, frames and Ray's forms. Open the Cornell box without astronomical modules. A graph inspector can resolve the asset without opening Ray.
- **Meadow.** Add a surface and local environmental properties. A vegetation module can ask for light, temperature, water and gravity at the placement. An authored building can share that frame without depending on plant generation.
- **Settlement.** Add a generator requiring a suitable site and a builder population. Withhold the population provider and check that the generator reports the missing input while an authored building remains inspectable. A vegetation provider alone supplies no evidence of builders.

These examples illustrate selection. The [Bodies atlas](https://github.com/splativerse/bodies/blob/1e9d12c/atlas/main.cpp) already selects several modules from one binary. [Latentverse](https://github.com/splativerse/latentverse/blob/8d90657/graph.cpp) checks extension requirements before publishing a contribution. The first [graph profiles](scene-nodes-and-renderer-resources.md#graph-profiles) select extensions for headless queries. Changing a running session’s provider selection remains planned. Follow the [lifecycle rules](module-delivery.md#lifecycle-rules) for staged updates and replay.

## A. Converge on main

Start with the [combined main checkpoint](milestone-6.md#weather-and-land-on-one-build).
Use the [seasonal sky and coast guide](../tutorials/sky-and-coast.md)
to inspect two worlds. The [observer controls](../../programs/README.md#adjust-the-observer)
add optional [local sound](../architecture/world/ADR-110-observe-local-sound.md)
and [optical effects](../architecture/world/ADR-111-offer-optional-observer-optics.md).
The wider provider contracts in those proposals remain open.

The [meadow to moon route](../tutorials/meadow-to-moon.md) exercises the integrated session. Keep the standalone optical scene, system 190, its coast and a live observer capture in the comparison. Account for generated planet assets and local program files.

Ray owns [persistent Vulkan cache data and shader worker limits](https://github.com/splativerse/ray/blob/main/docs/shader-startup.md). The launcher can hint file reads. The application records [scene changes](../../programs/README.md#record-scene-changes) without parsing driver data. Scene switches can still recreate a device and load terrain assets. Track those costs separately from startup in [#22](https://github.com/splativerse/splativerse/issues/22). Keep older experiments and reference builds available for review.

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

## C. Compare a physical observation across clients

Use [physical samples](../architecture/world/ADR-106-resolve-physical-samples-before-rendering.md)
and [the session clock](../architecture/world/ADR-107-resolve-the-session-at-a-paused-epoch.md)
to compare one place at one time. The [programming guide](../../programs/README.md)
describes the evidence generated by each route.

| Run with `./splat journey` | What the comparison establishes |
| --- | --- |
| `shoreline` | Selected footprint, applied sea material, fetch, hull displacement and frozen control |
| `atlas` | Map and globe picks, site report, night hatching and projected HUD colour at a fixed orbit |
| `thermal`, `atmosphere` | Emission and transmission against controlled alternatives |
| `binary`, `envelope`, `debris` | Lighting, orientation and physical scale of resolved objects |
| `epoch` | Acknowledged lighting changes, camera continuity and full-scene recovery |
| `flotation` | Liquid and companion solid densities, displaced volume and wave timestamps on completed frames |
| `attachment` | Follow a rotating focus during playback and through pause and restart, then hold world coordinates |
| `exploration`, `expedition` | Interrupted travel, restart, mesh contact and local analysis |
| `startup`, `reference` | Time to first image and standalone geometry tracing cost |

For CPU-only coverage run [the provider substitution checks](../../tests/physical-contracts.md).
They exercise required dependencies and optional measurements with
the UI and renderer absent.

On the ground, playback updates one or two directional lights and
anchored waves. In a supported distant view, an attached observer can
follow one rotating focus. Pause to evaluate a complete snapshot. Matching the
clock alone cannot establish that a camera, map cell and collision
hull sampled the same footprint.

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
   accept several light directions. The optional companion provider and
   the bare height-map adapter support a second directional source.
   Secondary heating and a companion-only reference remain open.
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

## What changes when I navigate?

One question drives the [recorded comparison](../tutorials/inspect-a-planet.md#compare-two-planets-while-holding-orbit).
Can I study another world, find the observer again and recover my investigation?
Treat these as separate pieces of state.

```mermaid
flowchart LR
  Click[Select p4] --> Pick[Candidate in session]
  Pick -->|System view| Browse[Navigator focus p4]
  Browse -->|Ray at p12| Home[Navigator focus p12]
  Home -->|Back| Browse
  Pose[Ray observer over p12] -->|shown body| Home
  Pick -->|Explicit travel| Move[Change observer]
  Terminal[Terminal] -->|Inspect or act| Session[Same session]
  Session --> Pick
```

| Question | Owner | How to check |
| --- | --- | --- |
| Which system gives p4 its meaning? | Session and graph | Read the breadcrumb. A short name in a different system needs a fresh resolution. |
| What am I studying? | Navigator | A single click selects. Entering a scope changes the diagram. Up follows the parent. Back retraces visits. |
| Which point could I travel to? | Selection | Compare the crosshair with the card coordinates. A new pick replaces the candidate. |
| Where is the observer? | Ray | Read the HUD or `whereami`. **Ray at p12** uses the live session’s shown body to locate it in a different local diagram. |
| What changes the observer? | Explicit travel or direct Ray input | Compare the camera log before and after a command. The terminal and both palettes are clients of the same session. |

### What does a pick change?

Try the [controls journey](../../programs/README.md#pick-and-orbit-in-ray).
The session keeps the last command target. Each window can retain its
own highlight. This lets someone inspect p4 in Spatial while circling p8
in Ray. A camera report names the reference body and any local pick
separately. This example starts with Follow and Sync off.

| Action | Navigator highlight | Ray highlight | `$selection` |
| --- | --- | --- | --- |
| Pick p8 in Ray and orbit it | None | p8 | p8 |
| Pick p4 in Spatial | p4 | p8 | p4 |
| Pick p8 again in Ray | p4 | p8 | p8 |
| Enable Sync | p8 | p8 | p8 |

The last three actions leave the camera in place. The check reads
`held` from Spatial and `picked` from Ray, then checks the session event
and orbital address. Follow can also bring picks from Ray into Navigator.

The command panel is a separate window. The display recorder sees it
while the Ray movie continues to record the scene. Here the terminal
starts a question and Ray cancels it. The operator then recalls a
terminal command in Ray and tests the quit reminder.

![Ray command panel after cancellation and after recalling where](figures/controls-panel.png)

### Gaps to test next

Design references suggest questions to test. Keep each check independent of
the other applications' shortcuts and layouts.

- **Can I change my aim while keeping a reference frame?** OpenSpace stores
  [an anchor, reference frame and optional aim](https://github.com/OpenSpace/OpenSpace/blob/30d87e49f3c5efdf12a60c8d6ee92468d2f0bc3e/src/navigation/navigationstate.cpp#L46-L86).
  Its [orbital navigator](https://github.com/OpenSpace/OpenSpace/blob/30d87e49f3c5efdf12a60c8d6ee92468d2f0bc3e/src/navigation/orbitalnavigator/orbitalnavigator.cpp#L1310-L1364)
  handles retargeting separately. Try selecting a moon in Navigator while
  orbiting the parent in Ray. With selection sync off, verify that a right
  drag still orbits the last target picked in Ray. Independently aiming the
  camera at a second moving body remains future work.
- **Can I tell whether I am looking, following or travelling?** SpaceEngine's
  [controls FAQ](https://spaceengine.org/manual/faq/) and
  [scenario commands](https://spaceengine.org/manual/making-addons/scenario-scripts/)
  distinguish selection, centering and travel. [Gaia Sky](https://gaia.ari.uni-heidelberg.de/gaiasky/docs/3.7.0/Camera-modes.html)
  distinguishes focus and free movement from tracking. Verify that cancelling
  a flight leaves a usable location and that freeing the pointer leaves the
  orbit target intact. Follow Ray in Navigator describes which display updates.
  It does not attach Ray’s camera to a moving frame.
- **Does the same ridge survive the trip from orbit?** SpaceEngine's
  [early terrain experiment](https://spaceengine.org/news/blog100531/)
  derived geometry and lighting normals from an elevation field.
  Bruneton’s [planet terrain work](https://evasion.inrialpes.fr/~Eric.Bruneton/)
  describes generating local detail under regional constraints.
  In Splativerse, query one seeded region at two footprints, then compare
  the same crater rim on the map, distant globe and local terrain. Bodies
  should own the field. Ray should sample it at the visible footprint.
  Today the p8 portrait and distant globe share relief. Local ground
  still uses substitute terrain.
- **How much of the world must exist before the observer arrives?** The
  [Hello Games world generation talk](https://www.gdcvault.com/play/1024265/Continuous-World-Generation-in-Noby)
  follows terrain generation through meshing, texturing and population.
  For our p4 orbit, request the distant surface and lighting first. Measure
  which terrain meshes, vegetation and collision resources are prepared
  before the first visible frame. Delay local work only when the graph
  can still answer height and landing queries without those resources.
- **What remains visible while a finer region loads?** OpenSpace's
  [tile provider](https://github.com/OpenSpace/OpenSpace/blob/30d87e49f3c5efdf12a60c8d6ee92468d2f0bc3e/modules/globebrowsing/src/tileprovider/tileprovider.cpp#L142-L210)
  can search ancestors for available data. Its [globe renderer](https://github.com/OpenSpace/OpenSpace/blob/30d87e49f3c5efdf12a60c8d6ee92468d2f0bc3e/modules/globebrowsing/src/renderableglobe.cpp#L1479-L1509)
  considers repeated unavailable tiles when adapting detail during recorded
  playback. Test holding a coarser sample of the same region until its
  replacement is ready. Require the same identity, surface revision and
  coordinates. During a scene change, record the whole display so the
  loading interval cannot disappear between two successful frame captures.

## Acceptance journey

**Runnable today.** The [explorer program](../../programs/README.md)
exercises the mapped orbital view, a local eased descent, a clean HUD
comparison, camera logging and automatic exit. Run
`./splat 190 --terminal --run explorer --exit-after`. The program uses the
same commands available in the session. It covers one part of the longer
journey below.

Run `./splat journey exploration` to exercise the interrupted route. Its
checkpoint restores the stopped crossing. The integrated trip uses explicit
scene handoffs and a fixed clock. General startup, seamless frame changes
and arbitrary points of departure remain open.

**Full journey target**

Resume inside the meadow's Cornell box. Walk out and ascend to orbit. Browse another system in Navigator while Ray retains the departure view. Start an eased journey, cancel in empty space, save and restart. Resume from that position and land on a distant moon. Run a surface diagnostic, inspect the report and retrieve the same view from a separate observer. Hide all UI and verify that direct flight and session persistence still work.

## References

- [ADR-105](../architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md) defines module selection.
- [ADR-100](../architecture/world/ADR-100-anchored-entities-and-point-queries.md) and [ADR-101](../architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) define composition and spatial selection.
- [ADR-102](../architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md), [ADR-103](../architecture/world/ADR-103-use-camera-trajectories-to-schedule-rendering-and-generation.md) and [ADR-104](../architecture/world/ADR-104-make-the-user-interface-a-replaceable-module.md) cover observer state, scheduling and clients.
