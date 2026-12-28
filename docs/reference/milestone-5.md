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

[Build and replay](#replay-from-main) · [Measured results](#acceptance-results--28-december-2026) · [Remaining limitations](#limits-and-follow-up)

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

## Development checkpoint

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

## Replay from main

The recorded builds used these revisions. Later documentation and the
offline timing reader can be used with the same recordings.

| Checkout | Revision | Responsibility |
| --- | --- | --- |
| Latentverse | [7d9cd4d](https://github.com/splativerse/latentverse/commit/7d9cd4d) | Graph contracts, identities and query units |
| Life | [b6d7d4d](https://github.com/splativerse/life/commit/b6d7d4d) | Suitability, growth budgets, tuft and woody geometry |
| Bodies | [9bcfa8c](https://github.com/splativerse/bodies/commit/9bcfa8c) | Terrain and substrate, owned regions, provider delivery |
| Ray | [3e58854](https://github.com/splativerse/ray/commit/3e58854) | Local contact, detail selection, rendering and recovery |
| Navigator | [3ccab04](https://github.com/splativerse/navigator/commit/3ccab04) | Session, survey, regional inspection and scene index |
| Application | [fcec22b](https://github.com/splativerse/splativerse/commit/fcec22b) | Launcher, profile and recorded routes |

Use sibling checkouts of [Splativerse](https://github.com/splativerse/splativerse),
[Latentverse](https://github.com/splativerse/latentverse), [Life](https://github.com/splativerse/life),
[Bodies](https://github.com/splativerse/bodies), [Navigator](https://github.com/splativerse/navigator)
and [Ray](https://github.com/splativerse/ray). Install each project's
build dependencies, including [Ray's Vulkan and physics dependencies](https://github.com/splativerse/ray#quick-start).
The recorded journeys also use Linux, KWin, Xwayland, FFmpeg and Python.
The clean build used Release, Ninja, the installed Bullet library and
a local copy of Jolt 5.7.0 sources. Ray can fetch Jolt during configuration.

From their common parent, build the normal targets. Bodies builds the
selected Life and Latentverse libraries.

```sh
cmake -S latentverse -B latentverse/build -DCMAKE_BUILD_TYPE=Release
cmake --build latentverse/build --target scene --parallel
cmake -S ray -B ray/build -DCMAKE_BUILD_TYPE=Release
cmake --build ray/build --target ray planet_models wind_fetch --parallel
cmake -S bodies -B bodies/build -DCMAKE_BUILD_TYPE=Release -DLIFE="$PWD/life"
cmake --build bodies/build --parallel
cmake -S navigator -B navigator/build -DCMAKE_BUILD_TYPE=Release
cmake --build navigator/build --parallel
cd splativerse
./splat 17305 --with biosphere --no-session
```

Enter `go p2 coast`. Walk inland, enable `ray hud maximum` and enter
`survey`. Match the suffix under **Region nearest** with the full ID in
the terminal and the **Surface entities** section of Navigator's report.
A body, a generation revision and an ID together give the observation
its scope. The observer can stand over a valid region with zero plants.

### Recorded routes

Run one route at a time with a new output directory. The first route
includes an additional landing chosen after the build. Replace its
coordinates to inspect another region. All landing sites use the
provider selected at startup. See the [programming guide](../../programs/README.md#walk-inland-on-a-generated-coast)
for the observations to compare.

```sh
./splat journey regions --walk-regions --landing 39.26012 -71.0053 --output output/walk
python3 -m runtime.coast_compare --journey output/walk > output/coasts.json
python3 -m runtime.region_metrics output/walk/orbit.log output/walk/inland-*.jsonl
./splat journey regions --seed 5158 --output output/other
SPLATIVERSE_CLOCK_BLEND_MS=148 ./splat journey coast-cycle --output output/cycle
python3 -m runtime.clock_metrics output/cycle
./splat journey coast-orbit --output output/orbit
./splat journey coast-grass --output output/detail
./splat journey sterile --output output/sterile
./splat journey reference --output output/reference
```

For a provider substitution, use a second checkout of Bodies alongside
Latentverse, Ray and Navigator. Configure it with `-DLIFE=` and build
its default targets. From the application, point `SPLATIVERSE_PARTS` at
that second parent for `./splat journey fragments`. Keep the first build
for the biological control. The frozen control requires a material of
`water` in the `solid` phase. Treating ice as a separate substance
would lose information about the phase transition.

### Reading the evidence

`checks.jsonl` pairs observations with elapsed time. Inspect `display.mp4`
for window changes and the HUD. The camera movie and its JSON lines
pair the scene, position, orientation, lens and regional measurements.
For the region and cycle routes, the frame log also records renderer
intervals and GPU timings. The private display recording samples at
6 Hz. It cannot establish physical scanout latency or rule out a
one-frame glitch.

```mermaid
sequenceDiagram
    participant O as Observer
    participant P as Resolved page cache
    participant R as Render leaves
    O->>P: Save region, digest and nearest ID
    O->>R: Record leaf generation
    O->>O: Walk across boundaries and fly 4.5 km
    P-->>O: Release count increases
    R-->>O: Retirement count increases
    O->>P: Approach from another direction
    P-->>O: New generation, identical placements
    R-->>O: New leaf at original position
    O->>O: Restart and compare the original reference
```

## Acceptance results · 28 December 2026

### Returning to a fixed location

The 17305/p2 walk crossed two boundaries on foot. Its path through
face 1 went from (46660, 3008) to (46659, 3008) and then (46659, 3009).
The additional landing at 39.26012°, −71.0053° reached (46599, 3029)
and accepted 6,944 placements. On 5158/p3 the 4.5 km stop was over
water. The page resolved successfully with zero terrestrial roots.

| Observation | 17305/p2 | 5158/p3 |
| --- | ---: | ---: |
| Journey checks passed | 34 | 30 |
| Accepted on arrival, return and restart | 6,757 | 1,597 |
| Initial → returned page generation | 22 → 1,740 | 8 → 1,160 |
| Initial → returned renderer leaf | 4,476 → 14,911 | 3,785 → 12,182 |
| Cumulative page releases at return | 1,444 | 886 |
| Cumulative leaf retirements at return | 176 | 112 |
| Horizontal separation after restart | 7.72 mm | 7.24 mm |
| Vertical settling after restart | 19.03 mm | 23.53 mm |

Generation numbers depend on scheduling. Compare identity and the
digest within a run. At the first coast the survey retained
`shoot-1-2355781221493020605`, its parent `growth-1-16582483311649512224`
and its height of 0.230 m. The HUD showed the matching suffix
`21493020605`. The second coast retained `growth-1-15550216665474767034`,
a 0.721 m tuft. The second woodland had a denser canopy. The headless
comparison revisited nine surveys in six regions on the first world.

Two early runs exposed an important distinction for replay. Refining
support can settle the walker before the first session event. A few
millimetres of lateral motion can also change a seven-decimal address.
The journey checks the checkpoint exactly and checks live contact,
orientation, lens, epoch, plant and page separately. It repeats the
original site query using the original latitude and longitude.

### Performance and residency

The device was a Radeon RX 7900 XTX using Mesa RADV 26.3.1. Each journey
used a private display, an 800 × 600 Ray view, temporary user settings
and reusable system caches. There was no forced shader cache purge.
The first orbit was visible 11.44 and 11.42 seconds after journey start,
including both 20,000-system searches. From saving the orbit to seeing
it took about seven seconds. The first populated ground observations
arrived at 14.86 and 15.10 seconds respectively.

The following values use the camera clips' distinct recorded frames
paired to renderer timings by scene and frame number. A missed timing
stays missing. Each time column gives median and p95 in milliseconds.
The two inland routes differ in length. Only the first includes the
longer walk on foot and the extra landing.

| Camera clip | Paired / sampled | GPU | Renderer interval |
| --- | ---: | ---: | ---: |
| 17305/p2 inland | 1,160 / 1,270 | 6.13 / 10.36 | 11.90 / 16.89 |
| 5158/p3 inland | 565 / 643 | 6.85 / 11.12 | 9.61 / 16.78 |
| 190/p5 lamp | 112 / 112 | 2.88 / 4.18 | 16.64 / 17.02 |
| 10/p13 lamp | 112 / 112 | 1.69 / 2.80 | 16.66 / 16.76 |

The longest paired inland intervals reached 151 and 148 ms. Both
landscapes reached 320 resident pages and peaked at 24 and 23 pending
requests. The camera samples reported zero stream failures or delivery
omissions. Once-per-second process samples across travel and restart
peaked at 3,210 and 3,206 MiB of Ray resident memory. The summed worker
resident sizes peaked at 185 and 184 MiB and can double-count shared
pages. Device-wide VRAM usage rose by about 5 GiB above the desktop
baseline. Other applications can affect that figure. The residency
limit bounds page counts. It is not a fixed process memory limit.

### Orbit and reference frames

The 66-check round trip took 187 seconds. The observer walked from the
waterline into denser canopy, placed a lamp, watched sunset and rewound,
then rose to 5,000 km above the terrain. The globe command cuts to a
different camera and a coarser map. Focus, translating and inertial
steps preserved the physical pose on reversal. The return to terrain,
descent and restart recovered the original shoreline and regional
population. The globe and terrain views still differ in appearance.

### Lighting and detail

The cycle completed sunset, darkness, sunrise, reversal and replay
at the confirmed epoch. The 148 ms blend recorded 126 endpoints,
1,117 intermediate frames and three renderer intervals above 33.3 ms.
The median and p95 intervals were 16.65 and 17.47 ms. GPU times were
8.46 and 11.20 ms. One update moved forward at the start of reversal.
The estimated p95 largest step per update was 2.37 centre pixels.
A prior main run without blending measured 19.80 pixels. The runs had
different timing and software revisions. These estimates describe
primary-light motion and exclude camera motion and display latency.

The foreground and horizon were visible through sunset. At normal
exposure the night image was nearly black. Looking up at +16 stops
revealed stars in openings between dark clouds. Pausing for a full
scene solution could briefly leave a bare foreground during refinement.

The separate grass ascent on the first main build showed lit blades,
shadowed soil and a transition to grouped coverage. At 1,250 m the
field contained 29,446 groups. At 20 km it contained 29,406 groups,
with 7,232 selected in the frame log. Preselection group counts can
overstate actual drawing. The field still costs more than a few splats.

The independent build without Life passed ten checks across mineral
ground and frozen water. It accepted 1,331 and 1,536 placements at
the two sites. Lamp light reached the surface at both. Grain detail
was visible at 180 mm, including at the four-way ice junction.
9354/p6 returned a sterile liquid coast. Standalone Cornell rendering
measured 3.25 ms median and 3.64 ms p95 over 60 GPU samples. The
reference route also opened systems 190, 278 and 1797. The opening
and existing user saves remain unchanged.

### Limits and follow-up

- The single neighboring ring limits crowding and spread. It cannot
  settle every primary overlap or a diagonal beyond a cube vertex.
  Rotated seam checks cover ownership, secondary spacing and parent IDs.
- Distant grouped cover uses recently visited pages. The coarsest
  canopy depends on available cached inputs. Some arrivals visibly
  refine and some altitude transitions remain abrupt.
- The living profile uses the current water-dependent scenario. Woody
  silhouettes use simplified sprays and a 52 m display limit. The
  organic material and litter estimates do not simulate a life cycle.
- Ice uses a substitute display radius and assumed level support. Its
  distant surface remains very uniform. Grains use filtered material.
  Rock types, veneers and the original high-resolution cellular pattern
  need further independent work.
- Inspection is local to the observer's current region. A nearer item
  can lie across its boundary. Edits to generated entities need durable
  storage before they can survive eviction. Distinct loaded scenes can
  consume temporary disk space until the session exits.
