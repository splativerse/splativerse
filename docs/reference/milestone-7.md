---
id: 01.009.R
domain: world
mode: reference
related:
  - "[[ADR-110]]"
  - "[[ADR-109]]"
aliases: []
---

# Milestone 7 · Atmosphere, landforms and living cover

[Proposal #50](https://github.com/splativerse/splativerse/issues/50) · [Work tree](https://github.com/splativerse/splativerse/issues/10) · [M6 flight review](milestone-6.md#final-flight-review)

The first journey tests atmosphere through sight and sound. The second
asks how weather, landforms and plants organize a region across scales.
The [Ray study](#curved-gaussian-study-results) is complete.

## M7 goal register

**Queued for review.** The [flower and gap](graph-first-generation.md#shared-ground-results)
and [rock silhouettes](graph-first-generation.md#fracture-variety-review)
give us measured controls. The next check in [#51](https://github.com/splativerse/splativerse/issues/51)
is the ordinary meadow and forest edge flight. Keep that review separate
from the five M7 goals below. Track each result in [#50](https://github.com/splativerse/splativerse/issues/50).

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
| 2. Landforms and transport | [Terrain Diffusion](https://github.com/splativerse/bodies/issues/11) as a candidate regional guide. [Hydros](https://github.com/splativerse/bodies/issues/10) tracks liquid and phase exchange. | Follow a catchment across a rotated seam to a shore. Compare procedural, learned and compact guides at generated relief. Check drainage, mass balance, phase limits, dry fracture, ice, contact, late anchors and regeneration cost. Record a decision even if the procedural control wins. |
| 3a. Deposits and ground detail | [Lithos and substrate](https://github.com/splativerse/bodies/issues/8) connect source scale and exposure to deposit extent, size, shape, burial and wear. | Follow a scarp through a talus fan to sorted fines. Compare ice debris, exposed slabs beneath sand and dunes. Check size distributions by distance from source, repeat rates, open pockets and generation skipped under dense blocks. |
| 3b. Living cover | Life resolves [local communities](https://github.com/splativerse/life/issues/2) from planet lineages and [growth limits](https://github.com/splativerse/life/issues/3) from transport, gravity and wind. | On one planet compare a patchy meadow, an opening and a dense stand. Inspect short grass below tall blades, flowers, shrubs, mixed canopy heights, litter and clear soil. Repeat the water and shelter changes on a second body and retain sterile controls. |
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
Keep shorelines, protected anchors and contact reproducible. Keep the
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
