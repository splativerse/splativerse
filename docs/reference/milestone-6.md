---
id: 01.007.R
domain: world
mode: reference
related:
  - "[[ADR-105]]"
  - "[[ADR-108]]"
aliases: []
---

# Milestone 6 proposal · Continuous detail and planetary weather

[Tracking issue #44](https://github.com/splativerse/splativerse/issues/44) · [Work tree #10](https://github.com/splativerse/splativerse/issues/10) · [Baseline and limitations](milestone-5.md#acceptance-results--28-december-2026)

**Status** · Proposed for review. The current opening and saved observers stay in place.

## Goal

Follow a place from the ground to orbit and back without losing recognizable
features while the view refines. Then approach a mostly gaseous planet,
inspect a cloud deck, follow a storm through a change of light, reverse
time and find the same system again. Navigator, the terminal and Ray
should agree on the sampled place, epoch and physical evidence.

Keep ordinary `./splat` as the only exploration path. A journey may
choose where to go and when to observe. Every supported location must
work without a special scenery switch.

## Forest regression · Keep the far hillside populated

In the hillside review, a sparse stand ends along a sharp line. Whole
tiles of trees appear on approach. Closer in, individual crowns also
turn blurry while their silhouettes are still easy to distinguish.
Measure these two transitions separately.

The [earlier dense forest](https://github.com/splativerse/ray/blob/081cce491a08114ec5bac1d26d299fc214f49a97/src/apps/ray/live_land.cpp#L434-L489)
used stand Gaussians through level 9. The [streamed path](https://github.com/splativerse/ray/blob/3e58854d20a565321364923eade39d9788513fe5/src/apps/ray/live_land.cpp#L544-L548)
stops at level 2. At that level [uncached cells are skipped](https://github.com/splativerse/ray/blob/3e58854d20a565321364923eade39d9788513fe5/src/parametric/land/planet.cpp#L1781-L1797).
Use the older stands as the reference for reach and cost. Preserve
the population and gaps chosen by today's providers.

1. Supply bounded canopy estimates for unvisited cells from the same
   physical fields and placement rules as individual plants. Carry
   coverage, crown dimensions, height variation, material and validity.
   Distinguish a pending sample from verified open ground.
2. In Ray, preserve individual silhouettes while resolvable, then merge
   crowns into stand Gaussians and filter subpixel cover into the ground.
   Keep the parent visible until its replacement is ready. Transfer
   coverage and shadows once as finer detail arrives. Bound work without
   requesting every individual out to the horizon.
3. Record the first view, slow pan, approach, retreat and return from
   another direction after eviction. Compare sparse slopes and dense
   stands against the older view at matched lens, height and resolution.
   Vegetation should reach the visible horizon wherever supported.
   Reject a moving tree line, tile-sized jumps, premature crown blur or
   filled clearings. Check water and sterile terrain. Compare coverage,
   shadow continuity, frame intervals, resident memory and provider work.

### Compare stands on one planet

Run `./splat 5158 --with biosphere --no-session`. These controls share
the same planet and lineage pool. At epoch zero, sample `life.cover`
with an 8 m radius and 2 m filter. For each point, also sample four
neighbors at ±0.001° in latitude or longitude.

| Destination | Estimated canopy at centre | Range over five samples |
| --- | ---: | ---: |
| `go p3 22.6957669 -151.4166621` · dense grove 320 m west of the coast | 81% | 54–81% |
| `go p3 22.6957669 -151.5` · mixed cover | 14% | 14–49% |
| `go p3 22.7 -152` · sparse cover | 4% | 1–29% |

These are seasonal estimates. Compare them with accepted roots and
rendered silhouettes separately. The Milestone 5 inland recording
shows the dense grove at walking height. The other two sites are survey
candidates for the flight review.

## Parallel atmospheric proof · One cloud form on two worlds

Extend [the existing cloud types](https://github.com/splativerse/bodies/issues/9).
Start with a sheet or plume that Ray already draws. Use it for a
water-bearing atmosphere above land and for a layer in a deep envelope.
Change the material, altitude, optical depth and motion through data.
Use an envelope observation to decide whether a new shape is needed.

The first eligibility question is whether a provider can supply an
atmospheric column. A body classification alone cannot answer it.
For an envelope, report radius at a stated reference pressure and
the pressure or radial interval of each layer. A reference pressure
does not imply a solid surface. Offer orbit and inspection above the
deck and explain why walking is unavailable.

```mermaid
flowchart TD
    A[Body, frame, position, footprint and epoch] --> B[Atmospheric column provider]
    B --> C[Condensate and haze layers]
    D[Wind, rotation and shear] --> E[Weather features]
    C --> E
    E --> F[Sample with identity, validity and uncertainty]
    F --> G[Navigator and terminal inspection]
    F --> H[Scene adapter]
    H --> I[Ray shapes, motion, lighting and filtered detail]
```

1. **Bodies** supplies the pressure and temperature profile, gravity,
   composition, irradiation and rotation where known. Declare assumptions
   about internal heat, winds or missing chemistry. Mark unsupported
   columns explicitly. A clear sky is a valid physical outcome.
2. **Weather providers** use available constituents and local phase
   conditions to select candidate layers. Model haze independently.
   Use the wind profile and rotation to organize bands, sheared streaks
   and vortices. Keep weather identity stable in the body frame and
   evaluate its motion at the requested epoch. Start with a bounded
   approximation. Defer full fluid simulation.
3. **Latentverse** carries identity, sample dependencies, units and
   validity. **Navigator** exposes the same column and its provenance
   at the selected coordinates. Browsing leaves the observer untouched.
4. **Ray** consumes layer bounds, shapes, velocities and optical
   coefficients. Reuse [the layered cloud design](https://github.com/splativerse/ray/blob/main/docs/adr/ADR-025-clouds-of-all-kinds.md).
   Preserve silhouettes, translucency and self-shadowing across distance.
   Keep chemistry, species, climate and planet classification in providers.

### Observational checks

| Reference | What to look for |
| --- | --- |
| [Jupiter's cloud layers](https://science.nasa.gov/jupiter/jupiter-facts/) | Distinct levels, alternating bands and organized vortices |
| [Webb observations of Neptune](https://science.nasa.gov/asset/webb/neptune-nircam/) | High clouds emerging above a darker absorbing atmosphere in the appropriate spectral band |
| [Webb weather maps of WASP-43 b](https://science.nasa.gov/missions/webb/nasas-webb-maps-weather-on-planet-280-light-years-away/) | A hot case where day and night cloud coverage can differ |

Use these as qualitative checks. Keep wavelength and viewing geometry
explicit. At a fixed seed, perturb the temperature profile, abundance
and wind shear separately. Record which layer appears, shifts, vanishes
or changes motion and why. Include a dry clear control and an unsupported
composition. Avoid hardcoding one band texture or color for each class.

## Parallel work after the contracts agree

| Branch | First deliverable | Acceptance |
| --- | --- | --- |
| [Distance](https://github.com/splativerse/splativerse/issues/40) and [arrival](https://github.com/splativerse/splativerse/issues/36) | Generate representative cover before a visit. Merge optically equivalent groups and retain a coherent view during terrain, globe and scene changes. | Approach an unseen coast from orbit, revisit from another direction and compare silhouettes, cloud shadows and light response. Reduce long intervals and distant groups without erasing visible features. |
| [Clock](https://github.com/splativerse/splativerse/issues/42) and [exposure](https://github.com/splativerse/splativerse/issues/34) | Apply motion consistently through pause and reversal. Adapt to night while respecting manual exposure. | Check the last accepted epoch, stars, cloud drift and foreground through dusk, sunrise and rewind. No stale forward step after confirmed reversal, foreground dropout or limb flashing. |
| [Living forms](https://github.com/splativerse/life/issues/3) | Bound neighbor influence in physical units and resolve primary overlaps at rotated edges and cube vertices. Review the 52 m display ceiling against transport, anchorage and wind limits. Extend low growth and litter. | Compare mixed stands on two inhabited worlds, a small body and a sterile control. Preserve root IDs and parent links through eviction and reload. |
| [Geology](https://github.com/splativerse/bodies/issues/8) and [grain](https://github.com/splativerse/ray/issues/127) | Connect source material to blocks, chips, fines and veneers. Replace assumed flat ice and substitute radius where supported. | Reproduce 190/p5 and p4.m1 at walking height. Match the original lens and resolution, compare lamps and ascent, and repeat with Life absent. |
| [Inspection](https://github.com/splativerse/splativerse/issues/29) and [persistence](https://github.com/splativerse/splativerse/issues/13) | Check nearest candidates across boundaries, label incomplete searches and store explicit changes separately from regenerated data. Release unused scene files after the last reader exits. | Pick across a seam, evict, return and restart. Verify one explicit change and one untouched control. Measure temporary disk use through repeated clock pauses. |

## Delivery and review

Use independent provider and renderer reviews before integration. Keep
the current opening, prior saves, historical builds and experiments.
Record one representative journey per changed behavior. Reuse the
[existing camera and timing tools](../../programs/README.md#walk-inland-on-a-generated-coast).
Review the motion, pauses and recovery as well as the still frames.

Compare matched cameras on the same device at 800 × 600 and reproduce
the reported ground defect separately at 1869 × 1270. The initial
baselines include 148–151 ms worst paired inland intervals, 7,232
field splats at 20 km and 3.64 ms Cornell p95 GPU time. Record changes
in frame intervals, GPU time, memory, disk use and visual quality.
A lower count alone cannot establish equivalent detail.

Finish with a previously unvisited landing and an independently chosen
envelope, both reached from ordinary main builds. Restore the observer,
repeat the original physical queries, publish the evidence and update
the linked issues. Keep the [choice of a generated opening](https://github.com/splativerse/splativerse/issues/39)
for operator review.
