---
id: 01.009.R
domain: world
mode: reference
related:
  - "[[ADR-113]]"
  - "[[ADR-110]]"
  - "[[ADR-109]]"
aliases: []
---

# Milestone 7 · Atmosphere, landforms and living cover

[Proposal #50](https://github.com/splativerse/splativerse/issues/50) · [Work tree](https://github.com/splativerse/splativerse/issues/10) · [M6 flight review](milestone-6.md#final-flight-review)

[Independent modules and verification](module-delivery.md) sets the delivery
order. The field checks here define what those modules must explain together.
The [Ray study](#curved-gaussian-study-results) is complete.

## M7 goal register

**M7.8** · [Runtime terrain diffusion](module-delivery.md#m78-runtime-terrain-diffusion).
Complete the [six release gates](module-delivery.md#release-gates).
Join adjacent predictions and measure their memory cost first. Bound RAM
and VRAM, route precipitation through watersheds and lakes, verify
that all providers use the joined terrain, then upgrade
the active scene without re-entry. Replay the fir stand, dry wash,
sterile coast and wet watershed before recommending a default. Keep recovery, bounded disk
use and zero inference on a fully cached restart as regression checks.

**M7.7** · [Planet Lab field loop](module-delivery.md#m77-planet-lab-field-loop).
Reproduce the terrain and weather evidence first. Extend Geologist,
Atmos, Lithos, Botanist and Plantae against the same named sites. Use
contrasts between barren and living ground to improve Ray's shared
materials, representation choices and lighting. Record which observation
changed and what consumed it. Return a minimal independent case to
Studies whenever it exposes a reference defect.

The [online terrain checks](module-delivery.md#online-terrain-checks)
track the transition from prepared scenes to live travel. Preserve
signed coasts and level floors when adding detail below model resolution.

**M7.6** · [Studies capabilities through modules](module-delivery.md#m76-studies-capabilities-through-modules).
The catalogue and registration audit is complete. The first
[field case](module-delivery.md#first-field-results) traces dry substrate,
stones, competing understory and fallen material through to Ray. Extend
it to a warm stand, terminal growth stages and distant materials. Verify
each consumer separately and keep Studies independent.

**M7.5** · [Planet-driven weather checklist](module-delivery.md#weather-acceptance-checklist).
The provider migration retired Ray's duplicate weather generation.
Keep the [moving map comparison](module-delivery.md#moving-map-replacement)
for remaining direct-light changes.

**M7.4** · [Mixed coast control](module-delivery.md#m75-planet-driven-weather).
The integrated orbit-to-shore flight passed with pinned wind snapshots.
Keep the paired crossings, time advance, seek and replay for M7.5.

**M7.3** · [Resource delivery](module-delivery.md#m73-resource-delivery).
Start with procedural PBR textures and a headless material query from one
observation. Track executable GPU offers and other consumers separately.

**M7.2** · [Studies audit](module-delivery.md#m73-resource-delivery).
Catalogue and standalone execution checks passed. Use the two live ground
windows as placement controls while connecting new resources.

**M7.1** · [Independent modules and material foundations](module-delivery.md#choosing-a-test-world).
The named worlds and routes below document earlier runs. Choose equivalent
conditions in the current universe and pin each comparison to its inputs.

**In review** · [Inspect registrations and run bounded checks](../../programs/README.md#check-selected-modules)
for scene, catalogue and regional queries. Next exercise disabling a provider
and restoring a pinned selection in a separate profile. Follow the
[module plan](module-delivery.md#delivery-order).

**First port comparison** · [Place a stone, a tuft and a flower](module-delivery.md#one-patch-four-independent-providers)
using Lithos, Plantae and Botanist. Resolve their material contributions
with Materia and repeat with enrichment disabled. Check an authored finish
and the [ice boulder's buoyancy](module-delivery.md#ice-boulder-check) independently.
Use the [habitat review](#habitat-and-admission-review) and the
[continuous surface comparison](#continuous-surface-materials-and-object-to-material-decomposition)
as controls. Compare generation and rendering separately.

**Field evidence** · The [seed 190 baseline](#seed-190-baseline),
[live flights](#live-ascent-and-return) and [shore replay](#shore-replay)
cover part of goal 1. The [woodland](graph-first-generation.md#woodland-review)
and [rock silhouettes](graph-first-generation.md#fracture-variety-review)
supply additional controls. Track module independence in
[#33](https://github.com/splativerse/splativerse/issues/33), procedural
decisions in [#51](https://github.com/splativerse/splativerse/issues/51)
and [five field reviews](#five-review-points) in [#50](https://github.com/splativerse/splativerse/issues/50).

### Register a world before depicting it

Eight areas of work share the five review points below. Start each
with a question the graph can answer without a viewer. Use the
[region profile](../../programs/README.md#query-a-region-before-rendering)
to check contributions together. Keep missing evidence explicit.
The study names describe responsibilities. Only executable registrations
establish what is available.

| Work | First question | Review |
| --- | --- | --- |
| Physical atmosphere | Which medium and reference surface feed light and sound here? | 1 |
| Geography | Which seeded structures, material resistance and wear explain this valley? | 2 |
| Hydros | Where can liquid collect, freeze, drain or leave sediment? | 2 |
| Lithos | Which source and transport path explain the clasts or exposed bed here? | 3a |
| Plantae and Botanist | Which forms can grow here, and which individuals establish given available space, moisture and support? | 3b |
| Regional weather | Where are the fronts, cloud layers and precipitation at this epoch? | 4 |
| Ray | Which observations reach the actual scene, sound and detail levels? | 5 |
| Integration | Can independent queries recover the same causes, IDs and omissions after eviction? | All |

### What the clock changes

M7 covers days, weeks and years of motion. Bodies rotate and orbit,
shadows travel, cloud fronts move and water shifts. A storm can wet a
valley floor and raise the water over a gravel bar. When the water
recedes, the same stones should be there.

The seed and generation rules describe a geological snapshot. Providers
can infer past uplift, erosion, deposition and soil development in bounded
steps. Record the assumptions and revision needed to reconstruct them.
Even a jump across thousands of years leaves ridges, channels, deposits
and established roots in place. Clock speed never selects a different
world or triggers geological or biological evolution.

At high multipliers, providers can skip intermediate steps and evaluate
the requested epoch directly. Keep the playback rate out of generation
keys. Each provider should declare which observations depend on time
and which fine motions use a separate local clock.

For review, revisit one shore after a day, a week and a year. Compare
a direct jump with accelerated playback to the same epoch, then rewind
and reload. Check the declared time-dependent observations at each stop
and the identities and locations of the underlying features throughout.
Compare water extent separately from the phase of individual ripples.

### Shore replay

Run [the terminal check](../../tests/region_time.py) with the CPU terrain
probe available and the biosphere installed. Supply a new output directory.

```sh
python3 -B tests/region_time.py "$(mktemp -d)/shore"
```

At 5158/p3, 22.6957669°, −151.4135428°, the 960 m survey used a 2 m
filter. We played through one day, one week and 365 days at 86,400×,
604,800× and 1,000,000×, then reversed through day 364 at −86,400×.
The clock advances between requesting a pause and observing it. Replaying
each **reported** stop by direct jump in a fresh terminal reproduced the
entire site sample. Rewinding and reloading also recovered epoch zero.

Separate jumps to exactly days 0, 1, 7 and 365 gave primary elevations
of −59.06°, −3.20°, +13.31° and −39.64°. Only slope illumination changed
among the returned observations. Relief stayed at 29.997 m, catchment
area at 12,288 m², drainage length at 128 m and regolith depth at 0.500 m.
The lineage pool held through a further jump to day 365,000.

The wet share stayed at 0.60. The shoreline survey changed only its
timestamp. This establishes a repeatable land and water boundary for
this query. Testing moving water extent, cloud motion and individual
plant or stone identities needs separate observations. Column pressure
is unsupported at this survey radius. Query the point separately.

### Regional registration trial

On 5158/p3 the combined sampler registered 47 extensions and 106
observation providers with the CPU terrain probe. At the flower site
the point reported 136,648 Pa. The 8 m radius survey reported ground
and canopy cover of 31% and 71%. At 960 m these were 14% and 43%.
The layers can overlap. This is a scale comparison at a single site.

Of the 106 observations at 960 m, 42 were available, 43 unsupported,
15 unknown and 6 inapplicable. Pressure requires a point. Substrate
material stayed unknown. At 43,200 s the slope received direct light
after starting in darkness. Relief, contributing area, regolith depth
and lineage pool were unchanged. Reversing the profile list recovered
the same schema and original sample. Leaving Life unselected removed
its fields while preserving the tested terrain values. Omitting the
probe left cover missing and point pressure available.

This tests composition in one regional resolver. The atlas, generated
system, individual Life patch and rendering adapters still export
separate contracts. Linking a birth environment to a material inventory,
tracing a patch to individual plants and connecting the live sound input
remain separate checks. Structures and Events have design notes only.
Keep provider-specific measurements out of the host and the renderer
independent of graph evaluation.

### Integration review across four goals

1. The [paired graph query](../../programs/README.md#query-a-region-before-rendering)
   checks a common world, frame and epoch while preserving two footprints.
   At the test shore, point pressure was 136,648 Pa and temperature was
   unknown. The 960 m survey reported 60% wet taps and unsupported pressure.
2. On 16/p3 the optical provider supplied a 5,684.93 m scale height even
   with unknown point temperature. Ground transmission at 550 nm was
   0.664586, matching the 64 interval integration. The analytic value was
   0.664391. At 8 km Sonus used a unit base scaled to 0.24482. The scene
   template supplied 9 m/s wind. A measured local density and wind source
   remain open. Keep those assumptions visible alongside the
   [scalar comparison](#live-ascent-and-return).
3. The [diffusion comparison](../../tests/terrain_guide/README.md#limit-detail-where-downhill-routes-compete)
   preserved the tested drainage links under a local height limit. Noise
   passed the same test. Partition changes still moved internal heights.
   Keep the learned guide offline.
4. The [placement survey](../../tests/stand_field/README.md#compare-placement-diversity)
   found 10–12 primary lineages per living site and zero on the sterile
   coast. On 5158/p3 median canopy height ranged from 3.94 m on the
   hillside to 13.56 m inland. Most occupied canopy cells reached the
   six-stem limit. Removing fine mineral relief inputs preserved the
   tested plants while changing stone placement.

### Habitat and admission review

The [paired survey](../../tests/stand_field/README.md#compare-habitat-admission)
found that a fixed admission limit masked existing variation. The opt-in
`habitat-v1` profile keeps the native terrain, pool, root keys and number
of prototype slots. It adds cover-dependent canopy capacity, lineage
variation in grass, crowns and flowers, and surveyed chip supply.

| 5158/p3 sample | Median canopy per 16 m square, default → trial | Accepted canopy on the landing page, default → trial |
| --- | ---: | ---: |
| Flower stand | 6 → 9 | 384 → 573 |
| Hillside | 6 → 1 | 384 → 64 |

Each survey used nine pages. A separate return flight held each landing
page's digest through descent, ascent and return. Four private 800 × 600
recordings gave median GPU times of 5.56 → 5.71 ms in the stand and
5.33 → 4.99 ms on the hillside. These timings include recording overhead.
They do not predict display-resolution performance.

The stand supplied 11,481 entities on the trial page. Ray accepted 7,133.
Some requested flowers were absent at their coordinates even though the
page digest matched. Trace contact and display selection before increasing
ground density. Keep the profile optional and the learned relief guide
offline pending partition-independent drainage checks.

<a id="next--continuous-surface-materials-and-object-to-material-decomposition"></a>

### Continuous surface materials and object-to-material decomposition

First compare soil, thatch and mineral grit on native terrain while keeping
the same plants, stones and display budgets. Use the habitat profile on
5158/p3 near 22.784°, −151.512°, heading 321.4°. Record an approach,
an angled pause, a downward view and a return at 2020 × 1200.

The control page `5/53512/14168` matched the worker digest through 258
recorded frames. It supplied 16,872 ground plants and Ray accepted 6,216.
All 72 canopy plants, 339 chips and five blocks passed. Both small-object
budgets filled. The camera reported 0.624 fines and 0.749 organic mat.
These signals can overlap. They already include provider contributions
before display selection.

1. Evaluate material colour, surface slopes and roughness together as
   fine elements fall below pixel scale. Compare direct and grazing light.
2. Have providers register supported surface properties and coverage.
   Keep biological and geological rules with their owners. Preserve
   missing inputs, stable placement keys and archived resources.
3. Trace individual contact and selection decisions. Test the contribution
   of unresolved objects without counting the same cover or shadow twice.
   Preserve genuinely bare ground. Compare with a material-only view.
4. Recheck the same motion at full and reduced resolution, a dense stand,
   sterile minerals and ice. Check page boundaries, temporal stability,
   median and p95 GPU cost before deciding on defaults.

### Sparse checks by default

Use the tables as a menu of contrasts across the milestone. For an
ordinary change, pick one known regression for the affected process and
one rotating seed or region. Scan inexpensive graph summaries first.
Bias some visits toward a boundary such as a cliff toe, frost line,
cloud base or forest edge. Keep occasional unfiltered draws so surprising
cases have a chance to appear. Record how the sample was chosen.

Trace one result and a neighbouring gap deeply. For example, follow a
block to its source and explain why adjacent gravel was excluded. Revisit
after eviction. Render that pair only when appearance or delivery is in
question. Save a short lead-in, movement and hold for visible changes.
Record the seed, address, epoch, provider revisions and the smallest
query that can reproduce the result.

Run cheap contract checks for changed code. Expand around a mismatch,
a seam or a cost regression, then keep the smallest failing case as a
fixed control. Reserve broader comparisons for shared contracts and
integration reviews. Report the sample size and what remains untested.
A small sample cannot establish how common a feature is across worlds.

### What a sampled region must explain

Across a review point, compare two places on one body and a site on another.
Trace the available evidence from the large-scale environment through
stellar history, material inventory, orbit, spin and gravity to the
local medium, terrain, water and habitat. Vary one input at a time.
Keep missing links visible. A planet-wide class cannot answer a local
question about shade, moisture or a deposit. Use study atlases to
choose test cases and let registered providers supply the observations.

Each module owns its kinds, relationships, distributions and physical
responses. Latentverse checks the registrations. Query the same bounded
region before rendering, after subdivision and after eviction. Record
the source, revision, units, extent, epoch, stable IDs, chances, draws,
exclusions and unknowns. Separate current weather from accumulated
history. Preserve a way to address individual generated objects later.
Ray consumes the resulting geometry and fields. Changing a mesh, display
budget or camera must leave the survey intact.

### Five review points

| Goal | Scope and owners | Evidence for review |
| --- | --- | --- |
| 1. Atmosphere, light and sound | Bodies, Latentverse, Ray, Sonus and Navigator share a vertical reference. Include wet optics and impacts. | [Matched ascents](#proposed-first-journey) from vacuum to deep gas, including missing inputs. Measure transmission, limb brightness, wind amplitude and streak direction through reversal, exit and restart. |
| 2. Landforms and phase boundaries | [Terrain Diffusion](https://github.com/splativerse/bodies/issues/11) as a candidate regional guide. [Hydros](https://github.com/splativerse/bodies/issues/10) reports liquid identity, phase and boundaries on fixed terrain. | Follow a catchment across a rotated seam to a shore. Compare procedural, learned and compact guides at generated relief. Check drainage, phase limits, dry fracture, ice, contact, late anchors and regeneration cost. Check [moving runoff](module-delivery.md#watersheds-and-moving-water) in M7.8. Record a decision even if the procedural control wins. |
| 3a. Deposits and ground detail | [Lithos and substrate](https://github.com/splativerse/bodies/issues/8) connect source scale and exposure to deposit extent, size, shape, burial and wear. | Follow a scarp through a talus fan to sorted fines. Compare ice debris, exposed slabs beneath sand and dunes. Check size distributions by distance from source, repeat rates, open pockets and generation skipped under dense blocks. |
| 3b. Living cover | Compare Plantae and Botanist against Life. Resolve [local communities](https://github.com/splativerse/life/issues/2) from planet lineages and [growth limits](https://github.com/splativerse/life/issues/3) from transport, gravity and wind. | On one planet compare a patchy meadow, an opening and a dense stand. Inspect short grass below tall blades, flowers, shrubs, mixed canopy heights, litter and clear soil. Repeat the water and shelter changes on a second body and retain sterile controls. |
| 4. Regional weather | [Atmos and Bodies](https://github.com/splativerse/bodies/issues/9) connect moving fronts, moisture, lift, shear and pressure layers. | Track one front across pages and over the ridge. Reverse wind, inspect cloud shadows, check for doubled layers and compare a dry control with an independent gas deck. Rewind without relocating established plants or rocks. |
| 5. Integration and cost | [Detail selection](https://github.com/splativerse/splativerse/issues/40), [arrival](https://github.com/splativerse/splativerse/issues/36) and [time](https://github.com/splativerse/splativerse/issues/42) across all providers. | Fly from the front over the ridge to the fan and grove. Hold and resume, reverse time, evict and return. Compare cached parent refinement, near geometry, grouped splats, horizon shadows and local lighting at small and desktop viewports. Repeat with a provider missing and from a clean restart. |

Goals 3a and 3b share the same [placement rules](#placement-in-the-gaps).
Check their combination against a full enumeration of one small patch. Compare
generated and avoided work, resident bytes, first useful frame, median
and p95 frame time, visible coverage and shadow across transitions.
Retain the camera log, inputs, synchronized sound and matched images.
Record remaining defects before moving on. The M6 carryovers remain
linked below. Camera focus, a general curved Ray primitive, animal life
and exotic biochemistry stay outside this delivery plan.

## Proposed first journey

Fly the same profile on an airless moon and a world with a thin atmosphere.
Start still, accelerate, cross the limb, reverse and stop. Check what
the observer sees, hears and can inspect at each height. Repeat on a
dense surface world and in a deep atmosphere where altitude needs a
pressure reference. Include an unknown column and a missing provider.

| Case | Visual check | Wind check |
| --- | --- | --- |
| Explicit vacuum | No atmospheric rim or gas attenuation | Silent even in rapid flight |
| Trace gas | Faint extinction can accumulate on a grazing path | Below audibility where local density is negligible |
| Thin cloudy sky | Compare gas alone with suspended particles at the same pressure | Compare stationary, co-moving and crosswind samples |
| Dense air | Resolve distinct vertical layers without saturating the limb | Compare equal relative speeds at different densities |
| Deep envelope | Match view and lighting across a declared pressure level | Follow local density through the deck |
| Unknown or missing input | Report validity and any approximation | Remain silent with an explanation |

Use one epoch, reference frame and provider revision per comparison.
Hold the light and camera fixed before testing automatic exposure.
Pair optical and acoustic telemetry with the observer pose. A silent
movie cannot verify wind. Measure the isolated output of the synthesizer
and check transitions for residual sound. Test contact sounds separately.

### Seed 190 baseline

At epoch zero, ask for the column at each saved landing. The heights
below start at the scene reference sphere. Terrain height and observer
height above ground are different quantities.

```text
clock set 0
site p5 column -7.3377269 -28.3366886
site p12 column 26.3638710 -47.3892361
```

On p5 the pressure provider reported **inapplicable** because no gas
was retained. Bodies emitted `(air 0)`. On p12 the graph supplied
4,166.32 Pa, 9.9974 m/s² and 416.74 kg/m² above the surface.
Temperature was **unknown**. The scalar scene used `(air 0.040333844)`
from (pressure in bar / 1.01325) × (9.80665 / gravity). That is a
relative column mass. It cannot tell us local air density without
additional assumptions. The graph radius was 6,588,378.52 m, while
the p12 scene used 6,371,000 m. The p5 scene used 2,095,517 m.

Use [the offline control](../../tests/medium_baseline.cpp) with
Ray 88e6061b and its C++17 headers. It uses the emitted scalar values
and haze 0.000025 per metre. For each height it queries Ray's optical
tables and renders one second of stereo samples with a fresh Sonus
synthesizer. The input reproduces the scalar branch in `smooth.cpp`
using an assumed 8 km scale height and the 100 km cutoff. A zero liquid
input isolates wind. No audio device or window is needed.

```sh
survey=$(mktemp -d)
c++ -O2 -std=c++17 -I../ray/src/apps/ray tests/medium_baseline.cpp -o "$survey/medium"
"$survey/medium" > "$survey/medium.csv"
```

| Body | Height (km) | Zenith transmission at 550 nm | Horizontal transmission at 550 nm | Wind RMS at 90 m/s |
| --- | ---: | ---: | ---: | ---: |
| p5 | 0, 8, 40, 100 | 1 | 1 | 0 |
| p12 | 0 | 0.993477 | 0.758450 | 0.000586 |
| p12 | 8 | 0.997424 | 0.931190 | 0.000215 |
| p12 | 40 | 0.999969 | 0.998828 | 0.00000392 |
| p12 | 100 | 1 | 1 | 0 |

Zero relative speed gave zero wind throughout. The saved Ray ground
zenith diagnostics match the control in all three bands. An abrupt
switch from p12 surface air to vacuum at 90 m/s left a fading signal.
Successive one-second RMS values were 0.000112, 2.54 × 10⁻¹¹ and zero.
These are digital sample amplitudes. This run exercises the tables and
synthesizer directly. It leaves live mixer delivery, perceived loudness,
limb brightness, liquid impacts and synchronized ascents unverified.

### Live ascent and return

The private instrumented build of Ray 88e6061b recorded camera frame
numbers, the optical table supplied to the renderer, Sonus inputs and
the stereo PCM accepted by Qt. At each seed 190 landing above, enable
the windscreen, fix exposure at 0, use a 30 mm lens, heading 90° and
pitch −6°. Fly through the heights below, reverse at 105 km and hold
each stop for at least 1.35 s. Compare the last half second of each
hold. Both films used 800 × 600 at 25 fps with a private audio sink.

| p12 height (km) | Zenith transmission at 550 nm | Horizontal transmission at 550 nm | Sonus air input | Wind RMS up / down |
| --- | ---: | ---: | ---: | ---: |
| 0.4 | 0.994028 | 0.788464 | 0.038367 | 0.000150 / 0.000156 |
| 1.2 | 0.994837 | 0.830803 | 0.034716 | 0.000139 / 0.000148 |
| 8 | 0.997424 | 0.931190 | 0.014838 | 0.000055 / 0.000057 |
| 40 | 0.999969 | 0.998828 | 0.000272 | 0 / 0 |
| 105 | 1 | 1 | 0 | 0 |

On p5 both transmissions stayed at one. All 2,686,848 stereo frames
were zero despite a reported 9 m/s relative speed at rest. On p12
the resting speed was 8.91 m/s. Motion below 1.2 km raised RMS to
0.000718 outbound and 0.000731 inbound for speeds above 90 m/s.
No liquid contact occurred. Every audio block matched its source frame.
The recordings measure signed 16-bit output at submission. The p12
signal was already silent at 40 km while its air input was still positive.
The 100 km cutoff alone cannot explain the audible range. These runs
leave device playback, perceived loudness and liquid impacts untested.

Both scenes used the scalar path. Ray projected scene wind into the
local frame and subtracted it from smoothed observer velocity. Sonus
used the 8 km fallback and capped each velocity component at 1,000 m/s.
At the turnaround, looking horizontally from 105 km gave unit table
transmission while a lower line of sight still crossed the bright limb.
A table lookup alone cannot predict the brightness of that view.

**Next decision.** Keep gain and defaults unchanged. Compare a point
with an explicit vertical profile to one with missing temperature.
Trace the reference radius, column source, scale height and local
wind through the graph and the actual scene. Preserve unknowns.
Use the same epoch and location to join the point to the regional
survey and explain changes in available growing space. Moving water over terrain remains deferred.

### Wet optics in motion

Fly through liquid precipitation, accelerate, strafe, reverse and stop.
At high relative speed test short-lived streaks along the apparent
flow. Near rest let beads drain downwards. Compare the same pass at
different frame rates and exposure durations. Stop new impacts on
leaving the rain and let existing beads clear. Verify clean optics
with the effect disabled and check impact sound independently.

## How does a region fill in?

A cold front, a fault and a forest stand each organize smaller features.
The graph should let us ask **why here, why this size, and what else
could fit?** Each provider answers for its own process. A few regional
observations should explain both the distant shape and the local detail.

| Regional feature | What shapes it | What a closer view should reveal |
| --- | --- | --- |
| Cold front hundreds of kilometres long | Temperature contrast, moisture, lift and shear | A moving cloud band with gaps and clusters of vigorous convection where conditions allow |
| Faulted ridge extending 40 km | Fault direction, relief, material and exposure | Offset blocks, scarps, erosion channels and connected fans of fallen material |
| Talus hundreds of metres high and kilometres long | Source cliff, fracture scale, slope and runout | Large blocks, pockets of loose stone, fines and bare faces. Ice can supply the fragments |
| Dune field | Available grains and transport direction | Aligned crests, sheltered gaps and exposed substrate |
| Meadow and forest edge | Available water, substrate, light, exposure and local lineages | Variable blade height and cover, bare soil, shrubs, fallen limbs, litter and regeneration in gaps |

Treat these dimensions as examples. Preserve generated relief. Compare
a moist windward slope with its sheltered side, then reverse the wind.
Relief can organize lift and precipitation. Accumulated wetness and
erosion can influence deposits and vegetation. Canopy changes local
light and shelter. Keep weather at the sampled time separate from
longer-term history so reversing a gust cannot relocate a forest.

### Placement in the gaps

1. Query an overlapping region in a stable body frame. Keep the source
   feature, seed, revision, extent, observation time and uncertainty.
   Give a moving front a trackable identity as it crosses query boundaries.
2. Place the largest features first. Measure the footprint that excludes
   the next size class and the space still available at that scale.
   A trunk occupies ground. Its crown changes light above that ground.
3. Let the provider estimate a placement chance for each stable candidate.
   For example, a 40% chance on suitable exposed soil at half suitability
   gives 20%. Reject physical overlaps separately. Draw once from the
   candidate identity. Repeating or subdividing a query must preserve
   the result, including the empty places.
4. When boulder coverage passes the deposit's exclusion threshold, skip
   loose-stone generation in that patch entirely. Check the threshold
   against space a stone could actually occupy. Preserve open pockets
   in neighbouring patches. Fines may still contribute to the material.
   Under trees, use the remaining light and ground to let shrubs, grass
   and debris compete or coexist according to their requirements.

Before expanding a patch, ask the provider for a conservative bound
on eligible space and expected cover at the requested scale. Skip a
whole branch when exclusion is certain. If the detail is too small to
resolve, use a surface or aggregate that preserves coverage, shadow and
transmission. Keep the fine query available for contact and inspection.
Count avoided generation work separately from avoided draws. Compare
time, peak memory and resolved results against a full small-area query.

Keep candidate density per unit area stable across subdivisions. Count
shared footprints once. Resolve neighbours across page edges with a
stable priority. A zero chance should avoid generating child detail.
An unknown observation should remain inspectable. Keep generated
identities discoverable after eviction. A renderer dropping detail under
load must never change what the next survey finds.

### When the material becomes the surface

Follow a fractured slab into a sand sheet formed from weathered rock.
Keep the slab continuous beneath the deposit. Represent sand as one
textured surface with a smooth windward slope and a distinct crest
where transport supports dunes. Resolve grain detail in the material.
Reserve individual objects for exposed fragments large enough to matter.

At a fixed site vary sediment supply from bare rock to partial burial
to complete cover and back. The same outcrop should emerge with the
same identity if only the sand changed. Survey height, walking contact,
visible material and shadow should agree at the boundary. Buried area
cannot seed loose stones on the exposed slab. A deposit with its own
source of transported stones may support them independently. Verify
that deeper sand does not increase the number of grain instances.

### One connected survey

Follow a front across a ridge, descend past the source cliff to the
talus toe and walk through a grove into a clearing. Compare the page
with its neighbours and the coarse view with the resolved cover,
including shadows. Record candidate counts, rejection reasons, occupied
area, size distribution and regenerated IDs. Check zero small stones
in excluded patches, survivors in gaps, undergrowth in suitable shade
and real bare ground. Replay after eviction, with reordered requests
and across seeds. Repeat the relevant parts on a dry airless slope,
an icy surface, a world without Life and a groundless atmosphere.

Latentverse validates registrations and dependencies. Providers own
processes, exclusions and uncertainty. Navigator and the CLI inspect
the same results that Ray receives as geometry and optical detail.
A weather provider can work without terrain. A rock provider can work
without air. An absent Life provider leaves terrain and weather intact.

### Erosion and the regional guide

In the [M6 drainage trial](milestone-6.md#what-the-first-guide-preserved)
learned detail alone preserved 3 of 96 exact paths. Checking each
drainage link preserved 96. Start with deterministic relief and compare
erosion alone, a learned regional guide and a compact version of the
guide. Inventory the available trainers, data licences, scales and
coverage before choosing a training subset or downloading checkpoints.
Test held-out regions, including dry fracture and ice processes where
liquid erosion would be inappropriate. Measure relief, drainage,
deposition, seam continuity, disk and memory cost and regeneration time.
Model a seeded snapshot of prior erosion. Keep shorelines, protected anchors and contact reproducible. Keep the
model offline until it improves on the procedural control.

## Curved Gaussian study results

[Ray #134](https://github.com/splativerse/ray/issues/134) compared
geometry, ellipsoids, tapered cubic Bézier and rational sweeps in a
metre-high prairie, with twig, leaf and landscape controls. The
[measurements and reproduction instructions](https://github.com/splativerse/ray/tree/88e6061b/tools/curves)
cover the RTX 4060 Ti and RX 7900 XTX in a separate OpenGL study.

Keep curve controls in providers and geometry for near petals. Plain
ribbons were faster in the tested stand. Defer a general Ray primitive.
Switching directly to grouped cover visibly closed gaps. Check the
transition in motion when testing living cover. These timings describe
the study on those devices. Production Vulkan performance remains open.

## Existing limits

Ray already scales wind by relative motion and a local air estimate.
The synthesizer test covers zero air at 90 m/s. The estimate can use
an 8 km fallback scale height and the optical tables end at 100 km.
Neither proves a generated moon supplies the right input. A large
reported relative speed by itself says nothing about audibility.

Keep pressure, temperature, gravity, composition, density and their
uncertainty in the providers. Latentverse validates registrations and
dependencies. Ray consumes numerical optical properties. Sonus uses
the local medium and relative velocity. Navigator and the terminal
inspect the same observations. Keep standalone rendering available.

## Carryovers

[The issue checklist](https://github.com/splativerse/splativerse/issues/50)
retains all nine open M6 items, their dependencies and the separate
opening review. It also records the remaining canopy transition and a
possible trial of velocity-matched Bézier motion for Gaussian centres.
The first comparison used one seed in the
[Cosmos study](https://github.com/splativerse/studies/tree/7a46141/cosmos).
Across five encounters, midpoint p95 position error was 1.84–3.08 pc
with cubic motion and 18.31–18.71 pc with equal-storage piecewise
linear motion. Covariance changes, rendering cost and interruption
still need evaluation. This experiment has no effect on saved positions.
