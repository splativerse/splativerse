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
The [Ray interlude](#proposed-ray-interlude-before-m7) is a separate
proposal for evaluating curved Gaussians before the milestone starts.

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

## Proposed Ray interlude before M7

Can one curved optical primitive preserve a blade's taper, silhouette
and shadow at less cost than a chain of splats? The
[Cosmos spatial study](https://github.com/splativerse/studies/blob/main/cosmos/BEZIER.md)
distributes Gaussian density along a cubic Bézier curve. The motion
study below moves a centre through time. Evaluate the spatial case first.

Use the same curved blade, twig and bent leaf in four representations.
Compare close geometry, current ellipsoids, a cubic Bézier sweep and
a rational B-spline (NURBS) sweep. Start with a clamped cubic with equal
weights as an equivalence check. Vary weights and knots only where the
shape needs them. Separate curve weights from optical depth. Test a
tapered, oriented cross-section so an edge-on blade can look thin.
Check total extinction when resampling by arc length.

Then fly across a fixed meadow and forest floor with identical placement.
Compare silhouette, transmitted light, shadow and wind motion through
the change to distant groups. Record frame time, bytes per visible
feature and close tracing cost at two viewport sizes. Keep the simplest
representation that earns its cost. The experiment can proceed without
a new graph type or a change to the default Ray scene format.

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
