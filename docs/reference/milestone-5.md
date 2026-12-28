---
id: 01.006.R
domain: world
mode: reference
related:
  - "[[ADR-105]]"
  - "[[ADR-106]]"
  - "[[ADR-107]]"
  - "[[ADR-108]]"
aliases: []
---

# Milestone 5 · Continuous worlds

[Milestone #43](https://github.com/splativerse/splativerse/issues/43) · [Work tree #10](https://github.com/splativerse/splativerse/issues/10) · [Previous measurements](milestone-4.md#replay-results--28-december-2026)

## The experience

Start with ordinary `./splat`. Discover an inhabited planet, choose a point
on its Standpoint map and land. Walk from the shore through a clearing into
a stand of trees. Inspect a plant. Accelerate the clock and watch the
sunset, stars and sunrise. Fly inland, climb to orbit, then land near the
plant from another direction. Restart and find it again.

**No more test patches.** Any supported location on a generated body
must use the same path. An empty beach or a barren moon is a valid result.
A route can select a seed, coordinates and time. It cannot supply scenery,
enable extra generation, or define the extent of the world. Choose another
landing site after the build to demonstrate this. Preserve the opening,
previous saves, historical captures and reference builds.

## 1 · Deliver continuous ground first

The first change must carry today's plants and ground beyond the old
176 m survey. Apply the same rules to mineral and frozen terrain. Ship
each step through the standard launcher. Keep resource use bounded as
travel distance grows.

1. Agree on identity, validity and time before splitting implementation.
   Key a region by reality, generation revision, host, surface frame and
   canonical spatial cell. Add provider revision, footprint, filter and
   epoch to sample validity as appropriate. Give each persistent root or
   fragment an identity independent of camera pose, draw budget, query
   order and transient weather. Key saved observations by host and ID.
2. Resolve shared edges and neighbouring influences deterministically.
   Assign each candidate to one owner. Sample beyond cell edges where
   roots, crowns, debris or soil affect a neighbour. Cross face seams and
   revisit in reverse order. Compare shared samples, IDs and transforms.
3. Let the application request visible and approaching regions while
   keeping the current view available. Bound queue depth, in-flight work,
   CPU memory and GPU residency. Prioritize visible ground over speculation.
   Cancel stale requests on travel and reject late results from another
   host, revision or incompatible time. Record misses and unavailable data.
4. Replace scene-wide placement lists with incremental updates. Ray should
   retain local tracing and switch representations without rebuilding the
   scene for every crossing. Remove the fixed coast and fragment extents,
   `SPLATIVERSE_SURFACE_PATCH` and hidden journey overrides from the live
   path. Retire the equivalent instructions in the programming guide.
5. Record provider release and Ray tile eviction separately. Travel until
   the original region has left both caches. Return from another direction
   and compare regenerated records at the same epoch. Verify a saved
   reference survives restart. Any authored change needs durable storage
   outside the cache. General editing and ecological evolution remain separate.

```mermaid
flowchart TD
    Camera[Observer and projected demand] --> Session[Application request budget]
    Session --> Graph[Latentverse sample identity and validity]
    Graph --> Ground[Bodies terrain, soil and fragments]
    Ground --> Plants[Optional Life community and forms]
    Ground --> Adapter[Scene adapter]
    Plants --> Adapter
    Adapter --> Ray[Ray geometry, splats and filtered fields]
    Ray --> Camera
    Graph --> Inspect[Navigator and CLI inspection]
    Saved[Saved references and authored changes] --> Graph
```

**First acceptance gate** — Walk across several boundaries, leave both
caches behind and return to the same individuals. Show bounded residency,
no duplicate roots or visible population edge, and no dependence on the
original landing point. A cache hit cannot prove regeneration.

## 2 · Parallel work after the contracts agree

| Owner | Work | Evidence |
| --- | --- | --- |
| [Life](https://github.com/splativerse/life/issues/3) | Extend existing tufts to low vegetation, shrubs, branching trees and litter. Use water transport, root and wind loads to constrain form. | Relate visible cover and parent links to [site mixtures](https://github.com/splativerse/life/issues/2). Compare two inhabited worlds and a sterile liquid coast. |
| [Bodies](https://github.com/splativerse/bodies/issues/8) | Resolve substrate, outcrops, blocks, gravel and fine material across mineral and frozen surfaces. | Compare contact, lamps and equivalent scales without Life. Isolate the [walking-height artifacts](https://github.com/splativerse/ray/issues/127) separately from genuine geological structure. |
| [Ray](https://github.com/splativerse/splativerse/issues/40) | Select geometry, splats and filtered detail by projected contribution. Merge optically equivalent distant groups. Keep provider rules outside Ray. | Inspect shadows, silhouettes, lamps, terrain contact, reversals and orbital transitions. Measure local tracing on standalone Cornell geometry. |
| Application and Navigator | Resolve selection through the same graph identity in the map, HUD and terminal. Explain unavailable fields. | Match one observer, one selected entity and one time across interfaces. Verify that browsing leaves the observer in place until travel is requested. |

Keep the branches converging on one ordinary journey. Assign independent
review of coupling, provider substitution and performance before merging.
Support the established water and carbon scenario. Preserve alternate
provider interfaces for later work.

## 3 · Finish with a recorded round trip

- Record the query, generation revision, selected point, wall time,
  simulation time, camera pose, visible frame, region events and entity
  observations. Use the same inputs an explorer can use. Keep footage
  and logs outside source control.
- Watch sunset through sunrise from the same footing. Include foreground
  plants, a distant horizon and the night sky. Pause, reverse briefly and
  resume. Check for lighting jumps, exposure pulses, frozen stars, moving
  roots and stalls. Replay the same instant to separate time from placement.
- Fly several kilometres and continue until telemetry confirms eviction.
  Ascend to orbit, descend and restart. Compare ground support and stable
  identities at matched times. Repeat on a second world and a location
  outside the original route. Use short mineral, ice and sterile controls.
- Compare median and p95 GPU time, displayed frame intervals, memory,
  outstanding work and first usable view at a stated resolution, device and
  cache state. Check that revisiting a route reaches a bounded working set.
  The [previous grass measurements](https://github.com/splativerse/splativerse/issues/40#issuecomment-8164860924)
  give a reference for the same camera, including the increase from 33 to
  104 distant Gaussians. Preserve optical differences when merging materials.
- Integrate compatible main revisions, verify from fresh checkouts with
  the standard launcher, and publish commands, evidence and limitations.
  Update the programming guide, decisions, contributor instructions and
  linked issues. Review a generated opening separately with the operator.

## Integration evidence

[First checkpoint](https://github.com/splativerse/splativerse/issues/43#issuecomment-8166131441)
covers the two inhabited coasts, the three-coast headless comparison,
rock and frozen controls and the accelerated night. On 5158/p3 the route
crossed five observed regions including open water. It returned to the
same 1,597 accepted placements and the same nearest tuft after 885
page releases and 112 renderer leaf retirements. The restored position
differed by 9.9 mm. The night route included 127 confirmed motion
endpoints with no sign mismatches. The original exposure obscured the
night sky. These are local integration results. Keep fresh main
acceptance separate from the development measurements.
