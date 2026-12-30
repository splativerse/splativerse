---
id: 01.007.R
domain: world
mode: reference
related:
  - "[[ADR-109]]"
  - "[[ADR-105]]"
  - "[[ADR-108]]"
aliases: []
---

# Milestone 6 · Continuous detail and planetary weather

[Tracking issue #44](https://github.com/splativerse/splativerse/issues/44) · [Work tree #10](https://github.com/splativerse/splativerse/issues/10) · [Baseline and limitations](milestone-5.md#acceptance-results--28-december-2026)

**Status** · M6 shipped. [Independent landing and orbit](#independent-landing-and-orbit) replayed on eight clean main checkouts. The nine unfinished checks moved to the [M7 proposal](https://github.com/splativerse/splativerse/issues/50).

## Final flight review

The new renderer is [Ray fe2602ce](https://github.com/splativerse/ray/commit/fe2602ce).
The application at [8204539](https://github.com/splativerse/splativerse/commit/8204539)
includes the regional ice checks. The opening, saved observers and
standalone scene format are unchanged. See the
[seventh milestone proposal](milestone-7.md) for the remaining work.

The clean build paired these revisions with Bodies `383fae3`, Life
`a40866a`, Navigator `3b6d574`, Latentverse `25fa836`, Structures
`74944ea` and Events `af2bd72`. All nine focused Ray tests passed.

With `SPLATIVERSE_CLOCK_BLEND_MS=148`, `./splat journey coast-orbit`
passed 68 checks. The restored observer had the same coordinates and
view angles at the displayed precision. Height changed from 13.20 m to
13.19 m. All 2,242 recorded frames matched telemetry across four clips,
including 33 repeated Ray frame IDs. Both descents in
`./splat journey deck --wind-source ascent` matched all 1,003 frames
without repeated IDs. The visual review covered sampled frames from
each clip.

### Where did the square in the forest come from?

![Forest during descent with a bright square on the left and continuous cover on the right](figures/descent-shadow-190.jpg)

On 190/p12 a local shadow map advertised 5.9 km of ground coverage
with just two pages of casters. The old test used distance from the
camera in three dimensions. At altitude that left almost the entire
ground footprint empty. The new test still uses altitude to decide
when to switch on the grid, then collects pages across its horizontal
footprint. The first 5.9 km map had 111 pages in the new 800 × 600 run.

The images show two moving replays at 2,526 and 2,403 m above the
datum. The bright rectangle disappeared. We also inspected the flight
at 2464 × 1408. The underlying canopy still changes visibly as the
renderer replaces distant stands with crowns. Ray uses the actual
swapchain height and lens. The extra magnification for visible pages
starts above 1,200 lines at 30 mm. Coast refinement separately uses the
angle of a pixel. The two sizes have different aspect ratios.

To repeat the descent in a fresh profile, launch `./splat 190 --no-session`
and enter `go p12 orbit`. Once the view opens, run the following commands.
Let the starting view settle before the final command.

```text
set exposure fixed 0
ray lens 30 6 0
ray goto 1-plates-sea0.11@33.776,35.239,46000,230.3,-89.9
ray fly-to 1-plates-sea0.11@33.776,35.239,930,230.3,-89.9
```

### What happened to the grove on ascent?

![Two moments during the old ascent above two after the horizon fix](figures/grove-ascent-17305.jpg)

The upper row shows the first frame at 869.56 m and five video frames
later. A distant tile crossed the horizon test. While it loaded, Ray
replaced the entire branch with a level 14 ancestor. That ancestor
has no forest. The camera log recorded zero submissions and then
630,493. This explains the [earlier ambiguous frame](#from-the-grove-to-orbit-and-back).

The lower row shows the same crossing after the change. Ray still
requests the page. When all four quarters of the pending page remain
beyond the horizon, visible siblings continue drawing. The new frames
report 643,364 submissions each. The two runs had different wind times
and page histories. Compare continuity within each row.

Use `RAY_LOG_FRAMES=1 RAY_LOG_SHADE_TILE=1,46660,3008` on the
[17305/p2 flight](../../programs/README.md#walk-rewind-fly-and-return).
For a slow crossing, hold latitude 39.2745246°, longitude −70.9222159°,
heading 269.10° and pitch 2.85°. Step from 820 to 869.56 m above the
datum. Inspect `shade-visible` between video samples. A single video
frame can miss the entire replacement.

### How much of the atmosphere is visible?

![Four 190/p12 orbital views before and after the meter and upper air changes](figures/orbit-rim-190.png)

Each row shows the previous camera response on the left and the new
one on the right. The camera moved from a sunlit crescent to two grazing
views and a closer horizon. With automatic exposure the sparse meter
sometimes missed a thin illuminated arc. Ray now estimates the light at
16 points around a resolved limb before tone mapping. Integration of
the legacy upper air reaches the existing 100 km table boundary.
The meter leaves fixed exposure alone.

At 1254 × 1248, a central 200 × 95 patch of the third view had 1,034
pixels with a channel at or above 250 before the change and none after.
The first row retained a peak of 247. These are samples of a reconstruction
at 30 mm and camera exposure +0.5, with the third view at
`1-plates-sea0.11@-10,-161.4,12400000,0,-90`. The lowest row still
shows a broad blue edge. Cloudy worlds can still select a fallback sky.
A common physical profile across worlds remains open.

### How do the drops move?

![Sun on opposite sides of a wet lens above two frames within a cloud](figures/wet-flight.jpg)

Use `set wet-lens on` with [Clear optics](../../programs/README.md#adjust-the-observer).
Each bead displaces the image behind it. In the lake recording a bead
centred at x = 350 moved its brightest point from x = 345 to 355 as the
primary crossed the view. During a vertical flight at 100 m/s over 99%
of tracked bead movements were outward on both legs. Over 97% moved
down at rest. The two recordings matched 547 camera samples and 18
stills. They carried no sound. The glints currently follow one primary.

## Review the evidence

| Question | Findings |
| --- | --- |
| Where does the ice come from? | [Dry gas and ascent](#where-does-the-dry-gas-mass-come-from) · [Regional support](#which-latitudes-can-supply-ice-now) · [Rendered comparison](#regional-clouds-in-ray) |
| How does wind change a cloud? | [Depth and shadows](#does-redistributing-cloud-detail-through-depth-help) · [Shared outline and measured cost](#can-two-winds-move-one-cloud-outline) · [Independent haze](#can-haze-exist-without-a-cloud) · [Ascent and rotation](#how-fast-does-the-upper-layer-fall-behind) · [Two stated winds](#what-changes-when-the-upper-wind-differs) |
| Can I try the original studies? | [Interactive laboratories and reference checks](#replay-the-four-studies) |
| What can I see in Ray? | [Block sizes](#what-fits-below-a-bank) · [Boulder placement](#where-do-boulders-collect) · [Two forests](#two-stands-with-384-trees-each) · [Exposure after a jump](#daylight-after-an-instant-jump) · [Ice particles](#does-particle-size-change-the-view) · [Inside a cloud deck](#what-is-inside-the-cloud-deck) |
| What survives travel? | [A frozen sea at its own radius](#a-frozen-sea-at-its-own-radius) · [Stem spacing across page edges](#stem-spacing-across-page-edges) · [One root through orbit and restart](#one-root-through-orbit-and-restart) · [A walk under a cloud](#restoring-a-walk-under-a-cloud) |
| Which experiments stayed offline? | [Boulder wear](#what-rounded-the-rock) · [Banks across a seam](#can-the-guide-keep-the-same-boulders) · [Terrain Diffusion](#regional-terrain-diffusion) · [Material transport](#can-we-learn-a-shorter-solver) · [Cloud fitting](#can-a-learned-update-replace-four-cloud-fitting-passes) |
| What remains open? | [Delivery and review](#delivery-and-review) · [Progress and linked issues](https://github.com/splativerse/splativerse/issues/44) |

### Replay the four studies

The [interactive studies](https://splativerse.github.io/studies/) let
you vary one input while keeping a seed fixed. The checks below used
[Studies 5c60a43](https://github.com/splativerse/studies/tree/5c60a432d6cf5dd9823599e06a3f9946393c3cb4).
Each study is optional. Ordinary exploration uses the native providers.

| Study | What we reproduced from the published sources |
| --- | --- |
| [Plantae](https://splativerse.github.io/studies/plantae/dist/plantae.html) | Life's reference capture matched 87 specimens, 26 arrays, 12 stands and 15 litter cases byte for byte. |
| [Lithos](https://splativerse.github.io/studies/lithos/dist/lithos.html) | The Bodies capture matched 137 specimens, 64 wear cases, three deposits and 28 arrays byte for byte. |
| [Atmos](https://splativerse.github.io/studies/atmos/dist/atmos.html) | The 2,755 kernels in `lift-35` gave 5.31 percentage points of mean absolute error for distributed lamps. The [finite ray check](#how-far-should-a-cloud-splat-reach) also ran on the 10,830-kernel packet. |
| [Hydros](https://splativerse.github.io/studies/hydros/dist/hydros.html) | Across 18 cases, none of the three kernel budgets beat the direct grid for height, slope or change. See the [liquid comparison](#repeat-the-liquid-comparison). |

These checks reproduce reference inputs and experiments. They do
not establish visual parity with the browser. From the parent of the
participating checkouts, use Node.js 26 with npm and Python with
NumPy and SciPy. Use a fresh directory for the study checkout.

```sh
git clone https://github.com/splativerse/studies.git studies-m6
git -C studies-m6 checkout --detach 5c60a432d6cf5dd9823599e06a3f9946393c3cb4
(cd studies-m6/plantae && npm ci --ignore-scripts)
(cd studies-m6/lithos && npm ci --ignore-scripts)
node life/plantae/capture.mjs studies-m6/plantae --check
node bodies/modules/lithos/capture.mjs studies-m6/lithos --check
python3 splativerse/tests/atmos_chords.py studies-m6/atmos/examples/lift-35.zip
python3 splativerse/tests/atmos_transmission.py studies-m6/atmos/examples/convective-complex.zip
node splativerse/tests/hydros_transfer.mjs studies-m6/hydros
```

## Goal

Follow a place from the ground to orbit and back without losing recognizable
features while the view refines. Then approach a mostly gaseous planet,
inspect a cloud deck, follow a storm through a change of light, reverse
time and find the same system again. Navigator, the terminal and Ray
should agree on the sampled place, epoch and physical evidence.

Keep ordinary `./splat` as the only exploration path. A journey may
choose where to go and when to observe. Every supported location must
work without a special scenery switch.

## First delivery · Environmental variety

Start by asking what can be measured at the same place at different
scales. Then use that evidence to constrain generated shapes and their
distribution. [Proposed ADR-109](../architecture/world/ADR-109-keep-natural-features-independent-of-their-render-representations.md)
describes the handoff from independent providers to Ray.

- [x] Compare [seven generated controls](https://github.com/splativerse/bodies/blob/main/sample/regimes_test.py)
  with the biosphere profile present and absent. The set includes
  airless mineral ground, a mixed icy moon, a frozen sea, unresolved
  cold and hot surfaces, uncertain methane inventory and a deep envelope.
- [x] Compare [a living landscape](../../programs/README.md#compare-ground-shape-at-two-scales).
  On 5158/p3 the same seven fields matched across 17 sites at three
  radii with Life enabled and removed. Five sites changed curvature sign
  between the smallest and largest radii.
- [x] Preserve the input range of [Plantae](https://github.com/splativerse/life/tree/main/plantae)
  and [Lithos](https://github.com/splativerse/bodies/tree/main/modules/lithos).
  Native growth covers 24 controls and 23 studies. Native material and
  wear evaluation covers 15 controls and 24 studies. Native Lithos geometry
  now covers six resolutions with dimensional and vertex checks on 137
  specimens. [Native plant meshes](#native-plants-at-close-range) match
  the reference triangle counts on 87 specimens. One [flowering form](#flowering-ground-plants)
  now grows on ordinary generated landscapes.
- [x] [Use native rock and ice shapes](#native-rock-and-ice-shapes) on
  dry worlds, frozen seas and suitable coasts. Use the same rocky shore
  contact rule for placement and local inspection.
- [x] [Measure potential drainage and terrain shadow](../../programs/README.md#trace-a-potential-drainage-route).
  Sample a bounded height grid once for both providers. On 5158/p3,
  distinguish night from a low primary behind a ridge, then direct light.
  Rewinding the clock restores the original sample.
- [x] [Survey a shelf and open water](../../programs/README.md#find-the-shore-from-the-water).
  Preserve lower bounds, exposed material uncertainty and zero-depth contact.
- [x] [Trace two coastal catchments](#two-coastal-catchments) and compare local conditions with the regional chart.
- [ ] [Evaluate a regional Terrain Diffusion guide](#regional-terrain-diffusion) across a cube seam.
  [First CPU trial](#what-the-first-guide-preserved) deferred live use.
  [Two GPU replays](#can-the-guide-keep-a-basin) now cover opposite
  face origins and unsupported mineral and ice controls. The [bank test](#can-the-guide-keep-the-same-boulders) found changes even at a preserved outlet. Direct
  face-local generation, live cost and root contact remain untested.
- [x] [Compare one hypothetical downhill exchange](#what-might-move-downhill)
  with existing rooting support at matched crests, hollows and wet controls.
- [ ] Resolve deposition and support at a ridge, hollow and shore on
  contrasting worlds. Compare evidence across seams.
  Retain unknown values outside the supported physical ranges.
- [ ] Measure the generated mixture, accepted placements and visible
  features separately across regions and seeds. Include sparse stands,
  dense stands, exposed material and genuine gaps. Check stable IDs and
  shadows across refinement, eviction and restart.

### Reading a landscape at several scales

Look for the relationship between the foreground and the land behind it.
The same silhouette can belong to a pebble or a mountain. Use the camera
log and measured distances for scale. These visual references suggest
tests of the generator. They supply no material, atmosphere or life data.

| Reference | What to look for | Test in a generated region |
| --- | --- | --- |
| Comet | Broken edges make smaller silhouettes against larger faces. | Move sideways past a ledge. Check occlusion and the irregular outline against the sky. |
| Pluto | Long shadows describe ridges well into the distance. | Hold the light low during ascent. Check that ridge direction and shadow direction remain legible as fine detail merges. |
| Basin and Range | Inclined bands cross several faces above a low plain. | Trace a band across a tile edge. Disable Life and check that the underlying land stays the same. |
| Titan | Rounded pieces in groups alternate with open stretches. | Compare spacing and the size of empty patches along the ground. Keep the gaps during refinement. |
| Mars | Flat ledges break into plates beside pockets of fine material. | Compare exposure, fragment orientation and fine cover on both sides of a ledge. |
| Venus | Overlapping angular pieces form a rough surface. | Check silhouettes and contact shadows where fragments meet, including under diffuse light. |

Start with a pair of sites on the same substrate. Hold seed, light and
camera scale fixed. Vary only measured slope and account for exposed
ground, loose fragments and fines together. Then repeat on a different
material. A similar pattern in mineral and ice terrain can be valid.
Require independent evidence for rounding, bedding or transport before
claiming a cause. A change in tint alone cannot pass this review.

### Separate the history of a world from its present conditions

The [survey of alternatives to plate tectonics](https://worldbuildingpasta.blogspot.com/2020/01/an-apple-pie-from-scratch-part-vb.html)
offers a useful question for the independent study. Could two rocky
worlds with the same mass, radius and stellar forcing retain different
records of impacts? Compare an old, mostly inactive lid with a surface
that has undergone local volcanic burial. Keep the impact history
fixed. Measure which rims survive, where flows end and how relief
changes across the boundary. Leave the history unresolved where the
evidence cannot distinguish burial from erosion. A terrain provider
could supply those observations. Ray need only see the resulting shapes
and materials. This comparison remains a proposal.

For climate, [Bodies varies the tilt of a circular orbit](https://github.com/splativerse/bodies/blob/d98cd43/climate/README.md#can-the-equator-receive-less-sunlight-than-the-poles)
based on [VPLanet’s ice belt example](https://virtualplanetarylaboratory.github.io/vplanet/examples/IceBelts.html).
The annual sunlight contrast reverses while the equator still loses its
snow at sea level. Keep forcing, local cover and long-term storage separate.
[VPLanet's abiotic oxygen example](https://virtualplanetarylaboratory.github.io/vplanet/examples/AbioticO2.html)
suggests another control for the Life provider. Oxygen alone cannot
establish that the planet supports vegetation. Neither comparison
requires VPLanet at runtime.

### Two coastal catchments

![The two catchments at the same scale. Each black route ends at a white point just below sea level.](figures/coastal-catchments.png)

Build [with Life](../../programs/README.md#discover-and-pin-a-generated-coast)
and `wind_fetch`. Run `python3 tests/catchments.py` from the application
checkout. Add `--output PATH` to keep the charts, samples and `profiles.csv`
in a new folder. This uses isolated terminal sessions at 36,000 seconds.
The [test](../../tests/catchments.py) follows the longest path in the
largest coastal catchment at least two cells inside each chart. It checks
the same terrain with Life off and resamples each stop within 8 m.

| Observation | 5158/p3 | 17305/p2 |
| --- | ---: | ---: |
| Path length | 693 m | 810 m |
| Contributing land area | 176,128 m² | 163,840 m² |
| Modelled soil moisture along dry path | 86–93% | 12–83% |
| Projected canopy fraction | 31–78% | 8–51% |
| Depth at first submerged sample | 0.822 m | 0.628 m |

Both charts and all 23 site records matched on a fresh build. The
second route has a wider moisture range while every dry stop on both
routes still has full rooting support under the assumed soil column.
These are potential drainage paths. Actual runoff, local sediment and
established plants need separate evidence. The coasts differ in location
and sea level, so this comparison cannot isolate the effect of seed alone.

### What might move downhill?

![Two matched dry pairs and two submerged controls. The 17305 crest loses about ten times as much material as the 5158 crest.](figures/loose-layer.png)

The four dry sites all have 100% rooting support in the current soil
model. Within each pair the heights differ by less than 0.3 m and the
grades by less than 0.00005. At a radius of 32 m, each crest stands
above all four cardinal neighbours and each hollow lies below all four.
Neither hollow shows a closed depression at its centre.

[Run the experiment](../../programs/README.md#compare-a-crest-with-a-hollow).
The [provider](https://github.com/splativerse/bodies/tree/main/modules/regolith)
starts with 500 mm of loose material on land. It moves some downslope
once. Water can receive material. The 5158 and 17305 crests now have
potential rooting support of 99.23% and 92.20%. Additional depth
leaves the hollows at the 100% ceiling. Each site is a separate survey.

The [launcher check](../../tests/regolith.py) reverses the order with
Life removed. All four fields agree. An additional 8 m survey at
5158/p3 (2.156873156033°, −135.000287987272°) reached the 125 mm limit
on every edge. It gained and lost 250 mm in the same step. Net change
alone would have hidden that.

A second test on a sharper peak at 5158/p3 (2.151630100181°,
−134.994618263594°) held the filter at 2 m. At radii of 8, 16, 32, 64
and 128 m, potential rooting changed from 31.01% through 64.70%, 90.20%
and 94.80% to 95.47%. On the nearby slope the sign of the exchange
reversed between 32 and 64 m. A future placement model must set the
transport distance in physical units independently of camera detail,
tile spacing and inspection radius.

#### How much does mobility matter?

The [two surveys](../../programs/README.md#compare-a-crest-with-a-hollow)
on that peak give 155 mm and 451 mm of loose material at the nominal
mobility of 8 m². For each survey, Bodies holds its five heights and
starting stock fixed, then asks how far depth can depart from that
estimate if mobility drops anywhere down to zero.

![On the peak the 8 m survey is more sensitive to mobility than the 32 m survey. On the slope, depth peaks at 510.8 mm and returns to 500 mm.](figures/loose-depth.png)

On the steep slope above, both endpoints give 500 mm. At 1.668 m²
one edge hits its transfer limit and depth reaches 510.825 mm.
Revision 2 of `bodies.regolith-depth` checks every such limit as
well as the endpoints. Its absolute uncertainty covers this one
assumption. Terrain error, actual sediment supply, age and the
validity of this transport law remain open questions.

The [integration test](../../tests/uncertainty.py) compares the
sampler, Navigator and saved report at 36,000 s. Open water shows
zero change with rooting inapplicable. A replacement sampler with
the same depth and no bound shows unknown uncertainty.

This measures sensitivity to shape under an assumed starting layer and
mobility. Actual deposits, elapsed time and species establishment remain
unknown. Live placement still uses the original soil model.

### How much can the slope supply?

The [inventory experiment](../../programs/README.md#supply-a-loose-material-inventory)
holds the measured grade fixed. On the mineral coast, a stated
300 kg/m² with 12 Pa of basal cohesion gives 0.04 m/s² of extra
resistance. Raising bulk density from 1,200 to 1,500 kg/m³ reduces
depth from 25 to 20 cm. Both scenarios give 0.2736 m/s² of excess
acceleration. Zero stock leaves no material to move.

On 1/p5.m1, try a hypothetical 120 kg/m² of loose ice at 600 kg/m³
with zero friction. One pascal of cohesion holds the layer. Removing
cohesion leaves 0.000796 m/s² of excess acceleration. These are static
thresholds for stated inputs. Generated material inventories and
transport rates remain unknown.

### Regional Terrain Diffusion

The [experiment](https://github.com/splativerse/bodies/issues/11) asks
whether a seeded regional guide improves relief while preserving drainage,
shorelines and contact. [Terrain Diffusion](https://github.com/xandergos/terrain-diffusion)
is a research reference. The application has no inference dependency.

```text
Bodies geology, sea level and protected anchors
                 ↓
      Versioned regional guide
                 ↓
      Deterministic subdivision
                 ↓
   Survey · placement · contact · Ray
```

Compare the same basin crossing two cube faces with and without the
guide. Hold the broad geology fixed. Request overlapping regions in both
orders and repeat after eviction and restart. Compare reconstructed parent
heights, seam slopes, outlets, coast connectivity and root contact. Keep
an airless or icy control to check for terrestrial assumptions. Measure
cold time, storage, warm retrieval and rendering cost. Review matched
ground and orbital views. A late result must never move a saved observer.
If the guide cannot reproduce stable heights across backends, evaluate
persisting it as an authored resource or defer it. Preserve existing saves.

### Can the guide keep a basin?

**Defer live use.** [Replay on two GPUs](../../tests/terrain_guide/README.md#replay-across-two-cube-faces).
The first example follows a 980 m drainage path across 135° W. The
other coast has a different sea datum. Eight draws per origin use the
same 128 m parents as interpolation, with water, one inland ring and
route anchors held fixed. These are samples of generated terrain.

![From the same starting point the learned route reaches different water cells on both coasts. Restricting offsets preserves both outlets in the first draw.](figures/guide-outlets.png)

| Result across eight draws | 5158/p3 | 17305/p2 |
| --- | ---: | ---: |
| Replacement preserved outlet | 4 | 4 |
| Replacement preserved full path | 0 | 0 |
| ±25 cm offsets preserved outlet | 8 | 8 |
| Offsets preserved full path | 8 | 7 |
| Offsets preserved all contributing cells | 8 | 2 |

Bilinear interpolation alone changed both outlets. Clipping the model
residual to 25 cm still changes four links across eight draws at the
second site. Its dry 95th percentile grade rises from 0.1651 to 0.1672.
The added variation gives little reason to risk changing the basin.
A height guide would also need agreement at every root and observer.

The two independently sampled charts on either side of the face
boundary have slightly different coordinates. Across the 22 dry
members, maximum discrepancy was 0.057 mm on the original terrain,
6.81 mm after replacement and 1.02 mm with limited offsets. The
largest change between chart-local normals was respectively 0.00004°,
0.00422° and 0.00052°. These are overlapping great-circle surveys.
Each chart uses local east and north. The test does not stitch two
independently oriented render meshes.

Reversing batch order in a fresh process reproduced every sample
on each device. Between the RX 7900 XTX and RTX 4060 Ti, the largest
replacement difference was 0.0094 mm. Three values rounded to
different integer millimetres. All bounded offsets agreed. Neither
the ice moon 1/p5.m1 nor the airless mineral world 10/p9 supplied
a 64 m field. Their respective map pitches were about 1.77 km and
51.86 km. No model ran on those controls.

| Vulkan wall time | First setup | Repeat setup | First 24-chart batch | Repeat batch |
| --- | ---: | ---: | ---: | ---: |
| RX 7900 XTX | 47.4 ms | 10.2 ms | 2.15 ms | 2.17 ms |
| RTX 4060 Ti | 404.5 ms | 102.9 ms | 2.80 ms | 2.80 ms |

Each setup includes device and pipeline creation. The batches cover
submission through completion of the reverse steps. Timings exclude
terrain queries, CPU feature generation, readback to disk and rendering.
A resident 31 × 31 offset tile needs 1,922 bytes. Adding one to the
resident native field took about 1.7–2.4 µs on the test CPU. The
[recorded walk](#can-a-crossing-keep-both-pages) uses the original
terrain. The offline candidate failed drainage before any live trial,
so there is no candidate frame cost or live placement result.

### Can the guide keep the same boulders?

At the crossing, all eight limited draws kept the outlet, the drainage
path and all contributing cells. Yet 11 of 160 comparisons switched
between an empty patch and one with blocks. On the second coast, nine
of 304 switched. Both GPU outputs gave identical placement decisions.
The two overlapping charts at the crossing agreed at every matched probe.

| Site and guide | Comparisons | Uphill directions changed | Hollow status changed | Different block IDs | Empty status changed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5158/p3 replacement | 160 | 2 | 53 | 91 | 57 |
| 5158/p3 ±25 cm | 160 | 0 | 4 | 30 | 11 |
| 17305/p2 replacement | 304 | 113 | 117 | 212 | 86 |
| 17305/p2 ±25 cm | 304 | 27 | 20 | 64 | 9 |

The [offline comparison](../../tests/terrain_guide/README.md#check-banks-and-blocks)
passed saved heights to Bodies with identical mineral stock and proposals.
It used 20 and 38 dry locations respectively, each sampled eight times.
The overlapping 128 m patches isolate sensitivity to relief. Live placement
uses much smaller cells. No observer, root or boulder moved in Ray.
Keep the original heights for contact and placement.

### What the first guide preserved

**Keep deterministic terrain in charge of heights and contact.** A
small denoiser trained on generated terrain reproduced some local slope
variation. It often moved the outlet of a drainage path even with the
shoreline locked. The [offline pilot](../../tests/terrain_guide/README.md)
uses its own model. The published Terrain Diffusion checkpoints remain
untested.

![The reference path reaches water. The learned variant exits the chart on land. Rechecking the original drainage links brings the path back.](figures/guide-drainage.png)

Choose one starting cell per catchment. Reuse the same 32 random seeds
across the two coasts and a third route crossing 135° W. The table counts
where each path ends. The final column counts exact matches along the way.

| Candidate | Original water cell | Other water cell | Left the chart on land | Exact path |
| --- | ---: | ---: | ---: | ---: |
| Random detail matched in amplitude before shoreline limits | 50 | 21 | 25 | 0 |
| Learned detail | 48 | 20 | 28 | 3 |
| Learned detail checked against every original drainage link | 96 | 0 | 0 | 96 |

Linear interpolation alone changed all three paths. On the 980 m seam
route, moving the survey centre one cell east and south preserved all
22 original drainage links. Height differences at those sites peaked at
0.057 mm. Rebuilding the learned guide relative to each new centre
produced a median maximum difference of 16.1 m across 32 draws.

In a separate test, two overlapping requests used a fixed tangent grid,
shared normalization and spatially indexed noise. The worst height
difference across eight draws fell from 6.67 m with no margin to
1.71 μm with six extra samples on each side. With a 20-sample margin
it was zero on this CPU. Median evaluation time rose from 2.6 to
4.5 to 10.8 ms per window. These timings exclude terrain queries,
noise generation, drainage checks and drawing.

The drainage check used the entire fine reference surface and took about
7 ms more per chart including data transfer to the CPU solver. It cannot
replace the cost of computing that surface. Test a fixed regional frame
with independent face projections before relying on overlapping requests.
Check feature placement, anchors and dry or icy worlds independently.

An independent scale check moved nine chart centres 64 m east. Reusing
the same neighbours 32 m from the original site reproduced the direct
net transfer within 0.00078 mm. Using the current grid step as the
exchange distance instead changed the estimate by as much as 127.46 mm.
At one steep site the original estimate was a 3.77 mm loss. Interpolating
from a 128 m chart predicted a 4.78 mm gain. Keep physical sampling
distance independent of display detail. The 32 m distance was an
experimental control and still needs calibration.

### Learning from loose material

**Keep the physical calculation as the baseline.** A network trained on
Splativerse relief recovered broad patterns of movement. It smoothed the
local deposits that could matter to a rock or plant. The strongest
deposition on the example chart fell from 14.4 m to 6.1 m. Cubic
interpolation followed by the same physical calculation gave 12.9 m.

![Net erosion and accumulation in the most active held-out region under identical material assumptions.](figures/transport.png)

The [reproducible CPU study](../../tests/terrain_guide/README.md#train-a-model-against-a-physical-process)
trained 3,458 parameters on 64 sites and tested 16 others. Every chart
spanned 1.92 km on the same generated terrain. The held-out scenario
used 2 m of loose material with a slip threshold of 0.22, a slip
coefficient of 0.04 and creep of 0.012. The target was 12 bounded
redistribution steps on the full grid. Each method received every second
sample in each direction. Errors are root mean square over all grid cells.

| Method | Initial height | Net transfer | Final height | Median CPU per chart |
| --- | ---: | ---: | ---: | ---: |
| Bilinear and physical calculation | 3.10 m | 0.91 m | 2.63 m | 0.42 ms |
| Cubic and physical calculation | 2.84 m | 0.87 m | 2.37 m | 0.48 ms |
| Learned height and physical calculation | 2.90 m | 0.87 m | 2.44 m | 1.42 ms |
| Learned height and transfer | 2.90 m | 0.91 m | 2.49 m | 2.02 ms |

A zero transfer estimate missed by 1.16 m. Timings use 17 warm calls on
one CPU installation and exclude surveys and training. This is a test of
a closed, synthetic layer. It cannot predict geological age, identify a
material from elevation or validate a history of erosion.

#### Does turning the map change the ground?

[Reindex the same 16 charts](../../tests/terrain_guide/README.md#turn-the-chart-and-repeat-the-transfer)
through all eight square symmetries. Undo each transform before comparing
cells. Count a reversal only when the same cell both loses and gains
more than 10 cm under different orientations. The joint model reversed
968 of 15,376 cells. Running the physical solver on learned heights
reduced this to 199. Cubic interpolation followed by the solver had zero.
Averaging eight predictions improved joint transfer error from 0.905 to
0.902 m. Cubic plus physics achieved 0.870 m.

![On one held-out hillside, white marks cells where turning the map reverses the direction of material transfer.](figures/orientation.png)

A [five-weight fit](../../tests/terrain_guide/README.md#learn-a-symmetric-height-stencil)
shares weights across equivalent directions, preserves slopes on planes
and hands heights to the physical solver. Maximum transfer change under
reorientation was below 0.000000001 m. Transfer error improved to 0.848 m.
Final height error was effectively tied at 2.370 m versus 2.369 m for
cubic. The frozen fit improved interpolation on six of ten coarser
charts, including both icy moon locations, and lost on the other four.
These charts test height only. Keep the fit offline. An independent
chart projection and material observations are still needed.

At the equator, two longitudes per body yielded ten additional charts.
The smallest supported spacing was 1.77 km for the icy moon 1/p5.m1,
51.86 km for the airless mineral world 10/p9 and 55.29 km on 55/p2.
High internal heating on 55/p2 does not establish volcanic landforms.
6/p4 and 5158/p6 retained unknown material. Cubic interpolation improved
on bilinear on all ten grids. None supported a 64 m model comparison.

#### Does learning help on a new world?

[Withhold both maps of each world](../../tests/terrain_guide/README.md#withhold-a-world)
and train on the other four worlds. Thirteen fitted coefficients reduced
error against the original cubic interpolation on nine maps. Against a
natural cubic spline they won on four and averaged 0.22% higher error.
Excluding the outer four rows and columns erased the mean improvement
over the original method. The treatment of borders mattered more here
than the extra coefficients.

![Ten broad relief maps and three local material trials compare a fitted estimator and a natural cubic spline. Both lose on the first 6/p4 chart.](figures/terrain-holdout.png)

We then split each map in two. The fitted estimator preserved every
known height but disagreed with itself by up to 39.45 m between
samples on the shared edge. Sharing one extra parent column on either
side left the maximum disagreement unchanged. Sharing two made both
predictions match the unsplit chart. This tests one chart orientation
and projection. A cube-face boundary still needs its own check.

Separately, on 15 dry sites at 64 m spacing, final height error after
12 steps of physical transport stayed within 0.32% of the natural
spline for all three hypothetical material settings. Keep physical
transport and leave the fitted model offline. The broad maps cannot
establish which materials move on another world.

#### Do neighbours predict the same slope?

We sampled the same edge on [three independent charts](../../tests/terrain_guide/edges.py).
Two charts estimate the terrain from either side. A third provides
reference heights and slopes along their common meridian. Across five
withheld worlds at 45° E, moving both chart centres half a grid step
farther from the meridian raised the median RMS gap between the fitted
heights from 0.71 to 14.71 m. Each side had three extra parent columns.

![On 10/p9 the estimates diverge by 110.47 m. Both predict a descent to the east where the reference rises.](figures/terrain-edge.png)

At the highlighted sample, interpolation using both full grids reduced
the gap to 0.11 m. Each estimate still missed the reference by over
20 m. A shared edge can look seamless while sending runoff in the
wrong direction. These are independent projections of broad dry relief.
The test does not measure cracks in Ray's live terrain.

#### Can a preserved height still lose material?

On nine coastal charts, we kept the same 1,764 interior heights and
reconstructed their neighbours at 16 m spacing. We applied one
[hypothetical exchange](../../tests/terrain_guide/exchange.py) to
the full and reconstructed grids. Of 1,309 places with at least 1 mm
of net change in the full survey, the spline reversed the sign by at
least 1 mm at 186 places. The fitted estimate reversed it at 195.
Each closed chart conserved mass under the assumed uniform density.

![A hollow on 17305/p2. Rings mark gains that became losses or losses that became gains when only neighbouring heights changed.](figures/material-exchange.png)

Keep physical slope probes independent of display resolution. A future
learned guide must preserve the direction of transfer as well as height
and total mass. These trials establish neither sediment supply nor
erosion rates on the surveyed worlds.

#### Does training on material movement help?

We [trained the same 13 coefficients](../../tests/terrain_guide/README.md#train-on-the-effects-of-relief)
on 64 charts at 16 m spacing. This time the loss included the amount
and sign of material exchanged between neighbours. Every model still
kept the measured elevations. We scored the actual exchange rule at
those fixed points, with the same wet mask rule and limited supply.

![On withheld charts, training directly on exchange predicts 2,230 directions correctly versus 2,234 with height alone. On the coasts the respective counts are 1,013 and 1,012.](figures/terrain-training.png)

The direct fit cut coastal reversals from 199 to 191. The number of
estimates below 1 mm rose from 98 to 105. Among
2,758 active points on the 16 withheld charts it got four fewer
directions right than height alone. The lower RMS error on both sets
does not justify changing placement. These trials share a plate
terrain and a hypothetical material budget. They provide no evidence
for learned erosion on a different planet.

#### Where should we measure next?

We trained a second, much smaller model on 12,544 decisions from the
same 64 training charts. It estimates where the height fit will miss
an active change or get its direction wrong. Each method can measure
64 more heights after seeing the same 256. The image shows the first
withheld chart. The complete terrain appears only as a backdrop for
review after selection.

![On a 480 m chart the even grid gets 163 directions right, opposing flows 167 and the trained model 166. The two adaptive plans pick many of the same locations.](figures/terrain-probes.png)

| Measurement plan | Correct of 2,758 withheld | Reversed | Missed | False flows | RMS error in mm | Correct of 1,309 coastal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original 256 | 2,234 | 284 | 240 | 174 | 25.04 | 1,012 |
| Even spacing | 2,303 | 246 | 209 | 155 | 23.23 | 1,045 |
| Most movement | 2,309 | 248 | 201 | 160 | 23.56 | 1,059 |
| Opposing flows | 2,387 | 230 | 141 | 160 | 23.92 | 1,084 |
| Trained model | 2,395 | 243 | 120 | 162 | 23.91 | 1,082 |

The trained model found more active changes. Sampling where flows
nearly cancel gave fewer reversals on both sets. Even spacing gave
the smallest errors in amount and the fewest false flows on both.

We [replayed the plans](../../tests/terrain_guide/README.md#choose-the-next-64-heights)
with Ray's terrain probe. One chart took a median 619 ms at even spacing,
966 ms with the model's two requests and 1,291 ms for all 961 heights.
Grouping the 16 charts let both selective plans fit in five requests
each. The group took 6.34 s at even spacing, 6.46 s for opposing flows,
6.42 s with the model and 19.73 s for a full survey. These are local
CPU tool timings from one run. The first replay overlapped a flight.

Keep the selector offline. It can prioritize investigation, but the
remaining reversals would still change where material accumulates.
Both sets use the same terrain family. Actual transport on different
materials needs independent evidence.

#### Which parts transfer to another world?

We can compare the direction and steepness of terrain wherever we
have heights. The [next experiment](../../tests/terrain_guide/README.md#transfer-a-sampling-rule-to-other-worlds)
picked 64 additional measurements using a five-weight predictor of
height error. We tested 80 new charts across five worlds. The sample
spacing varied from 1.77 to 62.21 km, following each map's support.

![Slope error fell by 8–9% for the icy moon and as much as 42% on 5158/p6. Simple roughness and both fitted methods had similar results across most worlds.](figures/terrain-grades.png)

The selector trained on local 16 m relief beat even spacing on 61 of
80 charts, including only seven of 16 on the icy moon. Training on the
other four worlds gave similar results. A simple roughness rule left
239 of 15,680 gradient estimates pointing more than 90° from the
reference, compared with 246 and 252 for the two trained rules.

These are geometric results. Two worlds lack a supported material
classification. The experiment assigns neither a sediment budget nor
a strength to any of these surfaces. Keep direct measurements for
placement and contact.

#### Can a sparse survey prove the way out?

On the icy moon 222/p3.m4, both estimates showed a route to the edge
without climbing above the starting elevation. They missed a rim.
Measuring 24 more heights along the trained route and around the hollow
established a rise of 108.04 m. The [ordinary survey](../../programs/README.md#check-a-hollow-on-an-icy-moon)
gets the same answer using all 961 heights.

![The estimated path crosses a low point. A measured barrier around the centre raises the required elevation by 108 m.](figures/terrain-spill.png)

We [fit 13 interpolation weights](../../tests/terrain_guide/README.md#check-an-exit-and-its-rim)
on 48 charts from three worlds. At 112 sites on seven other worlds
we supplied 256 regularly spaced heights plus the centre. The table
compares mean absolute error in the estimated rise **before** any extra
probes. The two right columns count exact results **after** up to 64
additional probes with the trained guide.

| Survey set | Cubic | Trained | Check routes | Check routes and rims |
| --- | ---: | ---: | ---: | ---: |
| Two previously studied worlds | 2.82 m | 3.16 m | 22/32 | 27/32 |
| Three new worlds | 6.44 m | 5.11 m | 40/48 | 47/48 |
| Two more worlds reserved for the rim check | 3.66 m | 2.84 m | 27/32 | 30/32 |
| All sites | 4.61 m | 3.91 m | 89/112 | 104/112 |

One measured path puts an upper bound on the rise. A surrounding barrier
puts a lower bound on it. An exact answer requires the bounds to agree
even if every unmeasured height changes. Route checks alone proved
zero of the 22 positive rises. Checking the rim proved 15. Both methods
left seven positive cases and one level exit unresolved at the budget.
The cubic guide reached the same counts using 2,249 extra measurements
in total, compared with 2,268 for the learned guide.

Keep training offline. A lower average error has yet to save probes
over cubic interpolation with the same checks. This experiment counts
height queries by replaying complete maps. It measures neither runtime
savings nor actual fluid flow. All worlds use the same dry terrain
generator, including two with unknown interface material. The geometry
can identify a hollow even where the graph cannot say what fills it.

### What changes with gravity?

Bodies now resolves gravity along and into a surveyed solid surface.
The [site report](../../programs/README.md#compare-a-crest-with-a-hollow)
uses the same measurement for exposed mineral and ice. Surface strength,
available material and age remain independent questions.

We held the same 2,940 slopes fixed and substituted the reference
gravity of 5158/p3 (12.2659 m/s²) or 1/p5.m1 (0.134319 m/s²).
With a friction coefficient of 0.12, 763 positions exceeded the
resisting force in both cases. Both components scale together in this
[simple friction model](https://openstax.org/books/physics/pages/5-section-summary).
Adding an illustrative constant resistance of 0.02 N per kilogram changed
the counts to **754 and 366**. Only the gravity came from the two bodies.
These are hypothetical thresholds on the same dry relief.

The [held-out comparison](../../tests/terrain_guide/README.md#hold-the-slope-fixed-and-vary-gravity)
counts answers that changed when we estimated the slopes. The two
numbers in each cell give errors before and after measuring the 24 most
marginal predictions on each chart.

| Resistance | Bilinear | Cubic | Learned height |
| --- | ---: | ---: | ---: |
| Friction only, either gravity | 136 → 69 | 122 → 65 | 124 → 70 |
| Added resistance, planet gravity | 133 → 68 | 118 → 64 | 122 → 67 |
| Added resistance, moon gravity | 85 → 51 | 72 → 42 | 84 → 41 |

Even with extra measurements the best case still disagreed at 41 points.
Keep direct terrain samples for decisions about individual contacts.
A future model needs examples where the actual material response is
known independently of the relief.

### How far does a survey boundary matter?

![The 64 m survey on the left includes the terrain, drain and signed trial mass. The larger coastal grid at right excludes the sea.](figures/loose-trial.jpg)

[Inspect the same layer](../../programs/README.md#supply-a-loose-material-inventory)
at 5158/p3. A single fractional pass moved 6,029 kg across shared
edges in 657 squares. The centre gained 5.13 kg. This is a stated
scenario with no physical duration. Moving material does not change
the rendered land, stored positions or vegetation.

Each square owns its east and north transfers. Reading two rows of
neighbours beyond each partition kept every transfer identical for
partitions 1, 7 and 16 cells wide in either order. The first row
supplies the other side of the edge. The second supplies gradients
and the true slope area used for its stock. An independent array
calculation agreed with every net change to within 3 × 10⁻¹¹ kg across
the local disk and two larger coastal surveys.

At 135° W the two survey origins differ by one 64 m interval east
and one south. Both windows cross the cube edge. Each closes its
own boundary. The comparison pairs matching indices, with slight
differences in actual positions on the curved surface.

| Complete neighbouring rings on both charts | Shared dry squares | Largest difference in net change |
| ---: | ---: | ---: |
| 0 required | 330 | 130,200 kg |
| 1 required | 265 | 15,600 kg |
| 2 required | 206 | 1.86 kg |

Only the last comparison excludes every stencil that touches a
closed edge. The measured maximum net magnitude among those squares
on the west chart was 210,017 kg. The small residual between charts
still matters for exact replay. A two-cell margin is sufficient for
partitioning **one pass on the same samples**. Multiple passes require
fresh boundary data at every step. Keep the walls visible in the
analysis and avoid using the results for training or live placement.

#### How does a fixed deposit cross a survey boundary?

A [finite deposit](../../programs/README.md#follow-a-finite-deposit)
gives each donor its own mass. The survey can move while the source
stays fixed on the reference sphere. An empty square can receive
material even though nothing there can start sliding.

![A deposit cut by the shore leaves a partial disk of available material.](figures/finite-deposit.png)

On 1/p5.m1 we declared a billion kg within 12 km of the equator at
longitude zero. Moving the 26,582 m survey changed the centre loading
and eventually clipped the deposit. The remainder stayed outside the
calculation. On 5158/p3, the shoreline cut through the deposit even
with the entire cap inside the survey.

| Site | Captured mass fraction | Centre kg per m² of slope |
| --- | ---: | ---: |
| 1/p5.m1 at the deposit centre | 100% | 13.026 |
| Same deposit, survey at 1.5° N | 100% | 4.445 |
| Same deposit, survey at 6° N | 90.65% | 0 |
| 217/p2 on mineral ground | 100% | 71.969 |
| 5158/p3 inland, 32 m survey | 100% | 286.349 |
| 5158/p3 shoreline, 960 m survey | 59.20% | 137.770 |

The [launcher comparison](../../tests/deposit.py) integrates the
[declared distribution](https://github.com/splativerse/bodies/blob/464535f/modules/regolith/README.md#measure-a-finite-deposit)
with a separate 32-point rule in each axis. Across 3,572 participating
squares the largest discrepancy in starting mass was less than
2 × 10⁻¹¹ of the corresponding deposit. An independent calculation of
signed transfers agreed within 0.000001 kg at each square.

The source, bulk density and strength are stated. These examples give
no estimate of how much loose material formed on a generated world.
There is no clock, erosion history, settlement or effect on placement.
Use independent observations of supply and strength before fitting a
timed transport model.

#### Can tiles advance independently?

![The eastern survey has artificial ridges along closed tile edges. Reading neighbours only once reduces the worst error from 94.8 to 10.1 cm. Refreshing them every pass removes the difference.](figures/terrain-partition.png)

We [repeated the transfer offline](../../tests/terrain_guide/README.md#repeat-a-survey-in-tiles)
16 times on each of the three surveys. Closing each tile separately
preserved total mass and built artificial ridges. Reading two extra
rows only at the start lost 2.04% of the eastern survey's mass when
we discarded each tile's private margins.

Refreshing two rows before each pass matched the undivided grid at
every square for tiles seven and sixteen squares wide in either order.
Reading four rows every two passes or eight every four also worked
for seven-square tiles. This gives a choice between extra computation
and more frequent communication on a common grid.

Step size still matters with perfect boundaries. Against 1,024 smaller
steps at the same total numerical budget, the largest coastal height
difference fell from 7.51 mm at 16 steps to 0.83 mm at 128. These are
differences between calculations on hypothetical stock. Physical time,
actual deposits and exchange between independently sampled charts
remain open. Keep these trials separate from training and placement.

### Does turning a slope change when material starts to slide?

![On a 6.56% slope the old calculation stalls around diagonal bearings. The revised one follows the graph at all 360 bearings.](figures/slope-bearing.png)

A quarter turn hid an error in the earlier dry solver. It applied the
friction threshold to each component of a slope separately. The
[rotation check](../../tests/terrain_guide/README.md#turn-the-slope-before-fitting-a-solver)
uses a tangent plane with the grade and reference gravity observed at
5158/p3. Raising the declared friction coefficient from 0.04 to 0.05
left 0.1512 m/s² of excess acceleration. The old rule predicted no
motion at 76 of 360 bearings. Both revised rules matched graph onset
in all 1,800 rotations across five supported scenarios on the coast and
ice moon. These are controlled tests of a shared equation. Real stock,
strength and transport rates still need independent evidence.

A second bias appeared when the donor ran out. Splitting the available
mass between two perpendicular faces reduced the diagonal vector to
71% of its axial magnitude. Allowing each face to request a fraction
of current mass removed this bias in the thin, uniform plane test.

| Numerical rule | Largest change on shifting the chart | Same footprint | Largest change from 192 to 384 passes |
| --- | ---: | ---: | ---: |
| Fixed volume, original budget | 243.85 mm | 1.511 mm | 104.71 mm |
| Fixed volume, adjusted budget | 6.96 mm | 0.571 mm | 30.84 mm |
| Fraction of current mass | 1.35 mm | 0.006 mm | 5.22 mm |

The first two columns compare the same 22 basin cells after 384 passes
on two charts across 135° W. Cropping both to their shared footprint
aligns the closed boundaries. The last column includes all cells and
the second coast. The adjusted budget matches the fractional rule's
initial mass scale for a level column. No duration or equivalent
amount of transport has been established. Despite conserving mass to
within 6 × 10⁻¹⁶ relative error at 384 passes, the rules disagree on
where material settles. **Defer training** until neighbouring regions
share boundary fluxes and the result is stable as steps shrink.

### Can we learn a shorter solver?

![The same 1.92 km hillside loses material in different places at two gravities. The fitted solver misses some deposits along the lower edge.](figures/terrain-relax.png)

We supplied all the terrain heights and trained just the timing and
stock limits of a [dry material calculation](../../tests/terrain_guide/README.md#learn-when-to-move-material).
Gravity comes from two surveyed bodies. Both experiments use the same
15 dry charts and three hypothetical materials. The figure shows the
chart with the largest average absolute transfer in the 2 m layer at
the stronger gravity. The lower gravity lets a fixed additional
resistance hold more material in place.

Each cell below gives RMS thickness error relative to 96 passes, pooled
over all three scenarios. The 192-pass row checks sensitivity to the
choice of reference.

| Passes | 12.2659 m/s² | 0.134319 m/s² |
| --- | ---: | ---: |
| 192 equal | 10.4 mm | 1.9 mm |
| 8 equal | 237.1 mm | 50.9 mm |
| 8 fitted | 213.8 mm | 48.4 mm |

The fit spent more of its budget early. Both donor limits reached
100%. Across 90 chart and scenario pairs, training helped 25, tied
45 and hurt 20. The largest individual error reached 4.88 m.
Both eight-pass methods took about 0.285 ms per chart against 3.41 ms
for 96 passes on one CPU. Reducing the number of passes accounts for
the speedup. Keep the fit offline. Even the reference needs evidence
for the material response and the real duration of the process.

### Does a slope-specific rate help?

![A hillside with 21 circled sites where the eight-pass model predicts movement in the wrong direction.](figures/terrain-budget.png)

[Repeat the comparison](../../tests/terrain_guide/README.md#choose-a-rate-from-the-initial-slope).
On each chart the rule measures how much material the steepest parts
would initially shed relative to their supply. It learned a first
rate of 0.16 up to a ratio of 1.071 and 0.14 above it. A single
rate of 0.14 learned on the same grid was nearly as accurate.

| Method | RMS at 12.27 m/s² | RMS at 0.134 m/s² | Reversals | CPU per chart |
| --- | ---: | ---: | ---: | ---: |
| Eight equal steps | 237.1 mm | 50.9 mm | 286 | 0.285 ms |
| Previous three-parameter fit | 213.8 mm | 48.4 mm | 270 | 0.286 ms |
| Single rate from grid | 210.5 mm | 48.2 mm | 275 | 0.284 ms |
| Rate per chart | 210.4 mm | 47.3 mm | 277 | 0.325 ms |
| Four Heun steps | 558.4 mm | 139.7 mm | 752 | 0.288 ms |
| 192 equal steps | 10.4 mm | 1.9 mm | 7 | 6.737 ms |

Errors use 96 passes as the reference (3.373 ms). Reversals count
sample locations where one calculation deposits material and the
other removes it, both by at least 1 mm. The figure shows chart 72,
the most active chart for the 2 m layer under stronger gravity.
The trial applies two measured gravities to the same relief. All
heights come from one terrain, with 63 training and 15 withheld
dry charts. The three test materials are hypothetical.

Of the 90 combinations, 45 had no initial transfer. On the active
half, choosing a rate per chart improved nine, tied 18 and worsened
18 compared with the single grid rate. Both missed the reference by
as much as 4.71 m. Keep the rule offline. The added calculation buys
little accuracy and can reverse a deposit. Even the two longer runs
disagree at seven sites. These comparisons measure solver agreement,
and lack independent evidence of real deposit depths.

### Which inputs does a slope model need?

![Hiding loose layer depth raises RMS thickness error to 858 mm. Hiding friction misclassifies 14.14% of sites.](figures/terrain-inputs.png)

We asked what the graph has to supply before training can help.
[Repeat the experiment](../../tests/terrain_guide/README.md#check-which-inputs-the-model-needs)
on 15 dry charts. Each of the 16 combinations of gravity, initial
loose layer depth, friction and extra resistance starts with exactly
the same surface on a given chart. We hide an input from the predictor
and give it the best possible answer averaged over the remaining
possibilities. This measures ambiguity even with perfect terrain data.

Hiding friction causes the most errors in deciding where net change
reaches 1 mm. Hiding the amount of loose material changes few of those
decisions but leaves the largest uncertainty in thickness. Given only
height and gravity, the minimum RMS thickness error reaches 1.016 m
and the minimum classification error reaches 16.90%. We cannot add
the individual errors because processes interact. With no extra
resistance, gravity cancels in this calculation.

The two gravities come from provider samples. The material values and
their frequencies are experimental choices. These percentages describe
the trial alone. Keep the terrain geometry reusable and ask material
providers for available depth and resistance separately. Where those
inputs are unknown, retain the alternatives. A height-only fit could
put a deposit at a site where the underlying calculation is unresolved.

### How much ground could fragments cover?

![Estimated shares of a disk assigned to three fragment sizes at two longitudes on three bodies and six coastal sites.](figures/fragment-areas.png)

[Inspect a site](../../programs/README.md#measure-exposed-fragments)
or [repeat the survey](../../tests/fragment_area.py). Each bar is
a share of the disk projected onto its tangent plane. The left panel
samples the equator at two longitudes. On dry relief the underlying grade
spans half a degree, much wider than the 8 m survey radius. The frozen
sea uses a level reference. The right panel uses a local grade across
64 m and the same mineral exposure rule used for coastal placement,
before occupation by soil and organic material. Its scale is different.

On 5158/p3 the hollow and crest offered 41.37 and 54.26 m² respectively.
On 17305/p2 they offered 76.14 and 71.65 m². The ordering reverses.
These fields include procedural patch variation and depend on grade.
They cannot independently validate downhill transport. The two sites
beside 135° W sample different locations on a connected route. They
do not measure seam error at a shared point.

The 24 queries matched in reverse order without Life. Twelve returned
areas, five exceeded the supported radius, four remained unknown and
three lay underwater. The deep atmosphere separately declined ground
inspection in both configurations. Neither the soil scenario nor the
number of rendered fragments fills missing material observations.

### Where can loose material start to move?

![Coastal survey with six sites exceeding resistance, four held, one underwater and two without sufficient survey coverage.](figures/loose-survey.png)

[Try a stated layer in the terminal](../../programs/README.md#survey-a-loose-layer).
We held the material fixed across a coast on 5158/p3. The plot follows
a meridian. Each bar measures gravity **down the local slope**, which
can point away from that line. The white mark gives friction times
the normal component of gravity plus a fixed resisting acceleration.

Six of ten supported sites exceeded that threshold. One more site lay
underwater. The last two lacked coverage. At +667 m the query centre
was still inside the 680 m disk, but the 32 m radius carried part of the
query beyond the declared region.

At the centre, increasing loose depth from 0.25 m to 4 m left the
excess acceleration at 0.2736 m/s². Raising friction from 0.04 to 0.18
stopped onset. With the original friction and zero depth, the excess
remained positive but there was nothing to move. Omission of Life
left the original observations unchanged.

On the exposed ice of 1/p5.m1, a 53,164 m footprint with zero friction
gave 0.000796 m/s² downhill. Adding 0.04 m/s² of resistance was enough
to hold the same layer. The footprint sizes differ, so this comparison
cannot isolate the effect of gravity.

Both experiments use **declared** material properties. Generated terrain
supplies the slope. The [static test](https://github.com/splativerse/bodies/blob/main/modules/regolith/README.md#survey-a-loose-layer)
estimates possible onset only. We still need independent evidence for
local strength and available material before predicting transport,
training a placement model or changing what Ray draws.

### Which hills hide a low light?

![Curvature eliminates 1,559 false obstructions. At equal cost a fitted selector and sampling near the light threshold both give 59 errors.](figures/terrain-skyline.png)

A [directional sweep](../../tests/terrain_guide/README.md#predict-obstruction-by-terrain)
on five worlds found 766 blocked directions out of 5,760. Treating each
full terrain grid as flat in space added **1,559 false blocks**. The
source here is a controlled point 0.1° above horizontal. At the sampled
clock time the generated primary had no terrain blocks on these charts.

With sparse measurements, spending the next 16 heights per world
near the visibility threshold gave 31 false blocks and 28 false clear
directions. Training on the other four worlds gave 33 and 26. Measuring
four neighbours on every chart left 30 errors, all on the icy moon.
Keep spherical geometry and use the full local horizon for authoritative
visibility. The fitted ranking offered no overall advantage here.

### How much of a basin must we measure?

![A certified downhill route across a cube boundary and a wrong outlet after 95 extra measurements.](figures/routes.png)

Starting from 256 coarse samples without a shoreline mask, measure up
to 96 more heights beside a proposed route. The diffusion guide went
from 2 to 95 exact paths in 96 draws across the three selected coasts.
That counts repeated draws from just three starting points.

Four fixed starts on each of 16 held-out charts exposed harder cases.
All 64 starts were on dry land. The network produced more correct paths
after resampling than either alternative here, at a higher median sample
count than cubic interpolation.

| Proposal | Exact at first | Exact after sampling | Wrong despite complete corridor | Median extra reads |
| --- | ---: | ---: | ---: | ---: |
| Cubic | 9 | 54 | 5 | 56 |
| Learned height | 9 | 59 | 1 | 65 |
| Diffusion | 5 | 55 | 0 | 64 |

A separate [downhill check in Bodies](https://github.com/splativerse/bodies/blob/main/modules/drainage/descent.h)
uses only measured neighbours. If every step descends strictly to sea
or to a dry boundary with no lower neighbour, flooding cannot raise any
point on the route. Other neighbours can only rise. The same slope
comparison and tie order therefore give the full survey's path.
A local minimum, unresolved flat or exhausted budget returns no path.

With 96 total reads and no coarse grid, this check certified 19 of the
64 routes, all correct. It declined 45. It also certified the selected
5158 coast, 17305 coast and seam paths with 38, 47 and 58 reads.
Replaying the requested centres against Ray reproduced each path. Keep
full surveys for basins and contributing area. None of the experimental
models changes terrain, observer contact or placement.

### Returning to a forest on foot

![Top row, coastal start, woods after two region crossings and open water. Bottom row, the bare restart before the fix, the restored forest and the settled light.](figures/region-return.jpg)

The bottom row shows why a matching save alone was insufficient. On
5158/p3 the provider had accepted 1,653 entities while the renderer
was still drawing bare ground. Ray now keeps the loading notice visible
while preparing the local draw list for a saved walk. The first sample
after restart (frame 22 in this run) showed trees and grass. The right
panel shows the darker shade three seconds later. A 1.5 second fallback
allows the walk to start even if detail fails to arrive.

Run the [region journey](../../programs/README.md) with a private profile.

```sh
./splat journey regions --seed 5158 --walk-regions --landing 22.692889051517 -151.416038245810
```

The route checked the westward bearing before walking. The landing
4.5 km west returned zero placements. The additional landing showed
water over a region containing 4,343 placements on nearby land. A
regional count alone cannot establish what belongs underfoot.
After 112 renderer retirements, the original digest and nearest tuft
`growth-1-15550216665474767034` matched on arrival and again on restart.
The saved camera settled down 1.1 cm.

Of 1,489 samples in the 800 × 600 inland recording, 1,379 matched
renderer timings. Median GPU time was 7.26 ms and the 95th percentile
was 9.78 ms on a Radeon RX 7900 XTX. The longest matched frame interval
was 17.59 ms during the walk and 123.79 ms during travel and landings.
These intervals measure renderer cadence. Display presentation and the
cause of the travel hitch remain open. Total card use sampled at 5 Hz
went from 3.49 GiB to a peak of 8.43 GiB and back to 3.49 GiB.
This run establishes a baseline with the existing population.

### Which plant is closest?

![Ray at walking height. A mineral block sits in the foreground, with a small red flower above and to its right.](figures/nearby-stand.jpg)

The [boundary walk](../../programs/README.md#inspect-neighbours-across-a-boundary)
starts about half a metre east of the edge on 5158/p3. Ray accepted
1,653 placements in the camera region. Its closest local record was
`growth-1-14148966519796444024`. Looking across the edge revealed a
closer shoot, `shoot-1-5907928727870296440`, in the western region.
Walking into that region kept the same shoot closest. The starting
distance was 1.20 nominal chart metres. A separate surface calculation
put the two positions 1.32 m apart on the reference sphere.

| Provider record in the eastern region | ID | Height |
| --- | --- | ---: |
| Flowering herb | `growth-1-13071745897830938005` | 0.189 m |
| Mineral block | `fragment-1-10964332194343829586` | 0.194 m |

Both records appeared in the two surveys. Their placement centres are
about 1.86 m apart on the sphere. The first survey returned 15 groups.
The group representatives retained their IDs, owning regions and facts
after leaving for orbit, landing elsewhere, returning and restarting.
The camera shows a block and a small bloom in the corresponding
directions. The search measures accepted centres. It cannot identify
an individual pixel or quantify loose mineral stock.

### Can a crossing keep both pages?

![A walk over the face edge, orbit, first return, settled return and restart on 5158/p3.](figures/rotated-walk.jpg)

[Repeat the two walks](../../programs/README.md#inspect-neighbours-across-a-boundary).
At 39.4213827° S, 124.7110233° W the observer crossed from face 1
to face 3. The axes turn by 90°. The old cache protected only neighbours
on the current face. After a late prefetch, the nearest ID was still
correct while only one of two required regions remained searchable.

Using the lattice owner transform kept both pages. A separate search
over 13,888 accepted centres matched all ten group representatives.
The closest shoot moved from 1.68 to 0.70 nominal chart metres away.
Both the shoreline and rotated walks passed 36 checks apiece. Across
the two recordings all 2,187 distinct camera frames matched timing
events. Each film repeated one frame. On the rotated walk p95 frame
interval was 17.21 ms and p95 GPU time was 7.58 ms.

The first return frame is brighter than the settled image. Lighting
during refinement remains open. A separate twilight crossing found the
correct shoot but failed the image brightness check.

### Walking past a cube corner

![Chart positions at first contact and distances before and after a step across the seam.](figures/vertex-walk.png)

On 17305/p2 a westward step takes the camera from face 0 onto face 4.
The nearest shoot belongs to face 4 even before the step. A block on
face 0 and a tuft on face 2 remain in both reports. All three regions
are needed to answer the question. The camera can reach a centre by
crossing one edge or by going around the corner through the third face.
In a controlled case the direct path measured 19 nominal metres and
the shorter path measured 15. Only the latter fits the 16 m search.

The [recorded walk](../../programs/README.md#inspect-neighbours-across-a-boundary)
passed 36 checks including eviction, orbital return and restart.
Independent ranking around the 270° unfolded corner agreed on all
eight group representatives at each of four observations across 20,828
accepted centres. Identity in a report does not establish visibility in
the image. The first image after restart was still brighter than the
settled view.

A separate provider test surrounded the three corner regions with wet
ground. At all eight corners on each of two worlds, every shoot citing
a root on another face had a matching parent. Before the correction,
three references had no matching root. This covers eligibility of
borrowed roots. The next check asks whether two independently
established roots share the same space.

### Stem spacing across page edges

Two stems on opposite sides of a rotated edge were just 1.73 cm
apart. Each planting cell enforced 10 cm internally. Neither cell
examined the other one's roots. [Life](https://github.com/splativerse/life/blob/a40866a/README.md)
now decides which stems survive in the neighboring cells that
[Bodies](https://github.com/splativerse/bodies/blob/1f63780/sample/README.md#resolve-a-region-of-established-plants)
supplies. [Ray](https://github.com/splativerse/ray/commit/5dde801a)
supplies the same border when only the canopy is needed.

In a controlled survey on 17305/p2, 256 same-face pairs and 256
rotated pairs went from nine primary contacts below 10 cm to zero.
Each pair had dry ground at 5 m, grade 0.1 and a wet border. Across
ten pages studied in detail, eight primary roots were removed, five
at internal cell edges and three at page edges. There were 22 fewer
original shoots and four new shoots. All 148,799 surviving records
retained their IDs, parents, positions, sizes and turns. The legacy
setting reproduced the earlier records byte for byte.

A separate spatial index measured the delivered primary centres on
nine generated pages at each living site. On 5158/p3 the closest of
47,745 stems were 10.008 cm apart. On 17305/p2 the closest of 61,047
were 10.035 cm apart. We counted 16 and 24 pairs respectively within
half a metre across page edges. Sterile 9354/p6 supplied no living
population.

![Four recorded views on 5158/p3. A pink flower appears between two stands, fills the view on approach and is absent at a nearby bare spot.](figures/root-contact.jpg)

From left to right, Ray drew the tracked flower as splats at 20 m,
a mesh at 6 m and a mesh at walking height. The fourth view shows
the nearby 2.5 m gap. The [independent census and flight](../../programs/README.md#check-a-flower-and-a-nearby-gap)
agreed on the flower's ID and the empty disk after returning from orbit.

| Recorded journey | Checks passed | Camera samples paired with renderer frames |
| --- | ---: | ---: |
| 8946/p3 approach, orbit and restart | 30 | 1,008 of 1,008 |
| 5158/p3 flower and gap | 35 | 1,181 of 1,181 |
| 17305/p2 westward walk, flight and restart | 37 | 1,423 of 1,423 |

Detail was resident 80 ms before arrival on 8946/p3, matching the
earlier recording. The westward walk crossed two region boundaries on
foot. The films check delivery and continuity. The [provider tests](../../programs/README.md#check-stem-spacing-across-a-boundary)
measure spacing directly.

The rule covers stem centres. Competition for water, soil and light
remains open. On a small body, influence can extend beyond the single
ring of sampled neighbors.

### Restoring a walk under a cloud

The camera and sun agreed after restart, yet the ground on 17305/p2
briefly looked sunlit. With the lens held at fixed exposure, the middle
half of the first capture averaged 193.9 on an 8-bit luma scale. About
4.7 seconds later it averaged 144.3. Holding the first cloud shadow map
kept the ground bright. Holding the hill, canopy or vegetation shadow
map separately still produced the drop.

![Fixed exposure at the cube corner before and after the weather correction.](figures/walk-light.jpg)

A snap moved the ground origin while weather selection still used the
departure frame. Ray now moves the sky to the destination at the
current wind time. During a saved walk it also prioritizes cloud tiles
along the light path and checks that their shadow map has reached the
draw commands. Either change alone left a large brightness jump in the
fixed control. Together they brought the readings to 145.1 and 144.5.
The existing 1.5 second loading limit still applies.

The same observer with automatic exposure measured 145.3 and 144.3.
On 5158/p3, a separate five-sample replay still darkened gradually from
121.9 to 103.0 as wind time advanced and ground detail filled in.

![Wind held and moving at fixed exposure on the same patch of grass](figures/wind-clock.jpg)

At the same 5158/p3 landing, fixed exposure and seven samples over
about seven seconds showed a 27.3-level fall. An isolated build that
held just the wind clock at zero still refined the terrain and shadow
maps. That run fell 4.1 levels. Starting ten seconds into the wind
produced a darker first view in both cases. The comparison isolates a
large wind-dependent change at this site. Several effects use the wind
clock, so the comparison cannot assign every level to cloud shadows.
These measurements describe framebuffer captures.

Ray now carries elapsed wind time in the saved camera for windy worlds
with movable terrain. It applies that phase before rebuilding the sky at
the destination. This preserves phase through a saved walk and a reload
using the same observer. An explicit trip that opens a new scene without
a saved view starts its own wind. Older saves leave the scene wind alone.
The [return check](../../programs/README.md#inspect-neighbours-across-a-boundary)
compares the first visible submission with the checkpoint, independently
of the time taken by the first camera query.

### Native plants at close range

![Native full meshes above the four original plant studies. Each column uses matching views and illumination.](figures/plantae-native.png)

The [Life compiler](https://github.com/splativerse/life/tree/main/plantae#compile-close-geometry)
builds a mesh in local metres from an existing growth snapshot. Each
organ keeps its attachment and range of triangles. A leaf that drops in
winter keeps an empty range. These identities let a later distance model
group whole shoots without rediscovering their structure from triangles.

The reference check matched triangle counts by group for 87 specimens.
We compared three views per plant at seed 1729 using the same CPU
rasterizer, camera, two-sided surfaces and lighting for each pair.
For each view we divided the shared silhouette area by the area covered
by either mesh at 1,152 × 1,152. The four three-view means range from
99.93% to 100%. Colour differs more. Mean absolute sRGB channel error
over shared pixels ranges from 0.024 to 0.037 on a zero-to-one scale.
The native palette groups tints by tissue and brightness. The study
also shades individual vertices.

The comparison caught green cactus spines. The illustration shows the
corrected ochre tint. Meadow blooms uses 9,931 triangles for a plant
46 cm tall. The first live form below uses a simpler architecture.

### Flowering ground plants

![Three generated roots on 5158/p3 above three candidate sites on 17305/p2. The first site below contains ground fragments.](figures/flowering-sites.jpg)

The CPU survey proposed six sites from terrain samples and generated
roots. We flew to each one, looked down through a 44 mm lens, read
`survey` and stepped back. The images are camera captures. Five live
IDs matched the predicted flowers. At lower left the nearest accepted
entity was a mineral fragment. That region accepted 6,944 of 18,539
supplied entities. The discrepancy arose before the renderer applied
its budget. Changing one cell's estimated grade from 0.05686 to
0.06795 removed the candidate. Restoring the earlier grade brought it
back. Using normals from the terrain grid in place of the 8 m cardinal
probe estimates reproduced the live digest, all supplied records by
count, the accepted group counts and the nearest mineral. Use the
actual placement footprint to identify individuals. A broader survey
can help find likely habitat.

[Life](https://github.com/splativerse/life#streamed-vegetation)
selects the shape after establishment. A new model key shares the
original lineage, height and placement. Secondary shoots keep the
ordinary tuft shape. Six flexible models bring the mixed library to
60 of 64 slots. Replaying the previous palette preserves physical
records and soil cover. The model selection changes the render digest.
The flowering share and height window are illustrative. Seasonal bloom,
full physiological inputs and organ-based distance reduction remain open.

![At the same root a blade pierced the flower, then cleared it after the stem correction. The third view steps back.](figures/flower-clearance.jpg)

The first render exposed a blade through the pollen. Reserving the
last four stem sections and limiting blade reach cleared the flower
without changing triangle count. Across 256 lineage keys at an 80 cm
reference height the gap measured 7.7–12.8 cm. The largest mesh had
1,211 triangles. The full study compiler retains its original geometry.

The initial flowering palette and prior palette passed the same 36
region journey checks. Median GPU time was 7.15 versus 7.26 ms and
the 95th percentile was 9.81 versus 9.78 ms. One run per version
cannot establish a speed difference. A 98 ms interval occurred while
the observer was still before takeoff. The flower pictures above use
the subsequent stem correction.

### One root through orbit and restart

![Clockwise from upper left, first contact, orbit, first restored view and return to the flower before quitting.](figures/flower-orbit.jpg)

The [revisit journey](../../programs/README.md#revisit-a-surface-entity-through-orbit)
starts at the generated coast. On 5158/p3 it found a 0.721 m herb at
22.7011208°, −151.4149915°. Flying to 350 km and back retired Ray's
draw data while the provider kept generation 251 cached. That first
experiment proved only the renderer had rebuilt its copy.

The revised journey lands elsewhere before returning. The provider
generation changed from 252 to 940, the renderer generation from 8,090
to 18,078. The region digest, all 6,944 accepted placements by count
and the nearest root record matched on return and after restart. All
28 checks passed. The camera settled within 2 cm across the three views.
The 802 recorded frames had 802 telemetry rows. Of 721 distinct surface
samples, 718 matched frame timings. Median GPU time was 4.79 ms, p95
8.02 ms, and the longest renderer interval was 143 ms.

The independent `./splat journey sterile` control on 9354/p6 reported
255 accepted placements on the coast. The nearest was a 12 cm mineral
chip. The region contained no trees.

#### What can the renderer forget?

Full living pages now expose a scoped `life.population` before delivery.
The worker can omit a shoot from a crowded page without changing the
population used for ground contact or the exclusion of stones. A shoot
across a page boundary names its parent and the owning region.

| Terrain on 5158/p3 | Local roots and shoots in 25 pages | External parent references |
| --- | ---: | ---: |
| Inland | 394,867 | 904 |
| Hillside | 421,151 | 1,033 |
| Coast | 156,565 | 450 |

The final column sums distinct remote parents per receiving page.
Across these 75 pages and 25 sterile controls, the worker replies
matched the earlier build after excluding the added census summary.
None of these windows exceeded the delivery limit. The separate
delivery test exercises that case. The sterile control had no census.
An established world with a fully flooded page reported zero instead.

On the flowering herb route, the worker released the original page and
Ray retired the draw data. The plant ID `growth-1-3516140522879324627`,
its traits, region digest and accepted count of 6,944 matched the
earlier build on landing, return and restart. After consolidating the
regional observations into one registry, we also crossed a rotated
edge at −39.4213827°, −124.7110233°. A plant and a fragment could each
be inspected from both sides. The original group returned after orbit
and restart. All 36 checks passed and all 1,105 distinct frames matched
timing data. These journeys check unchanged populations.
[Intentional changes](../architecture/world/ADR-108-resolve-surface-populations-before-choosing-render-detail.md#leave-room-for-intentional-placements)
remain a future application of the identity contract.

#### Optical groups across a restart

Life can partition a bent leaf or petal into up to three coherent
pieces. Bodies emits optional ranges in the existing mesh when Ray
advertises [support for these groups](https://github.com/splativerse/ray/blob/main/docs/scene-format.md).
Ray computes their area, position, spread and facing from the deformed
triangles for both visible levels and shadows. The full triangles
remain available up close. Old renderers still get ordinary meshes.

Across six herb meshes on 17305/p2, 300 groups covered 2,164 of 6,214
faces. The finest optical level fell from 3,128 to 2,346 splats. The
relative area difference stayed below one part per million per mesh.
That measures representation size. It cannot establish a speedup.

On a clean build the 5158/p3 flight passed 30 checks. All 792 recorded
frames had matching camera rows. The 788 paired timing samples gave a
median GPU time of 4.72 ms and a 95th percentile of 8.22 ms. Ray reported
348 prepared groups covering 2,500 triangles at both landings, on the
first rendered restart and after settling. The same flower returned in
the recording. These counts describe mesh preparation. Measuring the
transition of a single plant and its moving shadow remains open.

### Catching a late arrival on the display

![Two display samples a quarter second apart, before the fix above and after it below. The upper left view lacks both the flower and grass.](figures/flower-reveal.jpg)

A clean Release build showed bare terrain on restart. The first saved
PNG already showed the flower. The desktop recording caught the gap.
Counting from the first loading frame, the view opened at 1,531 ms
and the first small meshes appeared at 1,729 ms. The 1.5 second
fallback had expired. Ray needs all requested siblings before a terrain
or scatter tile can split. Workers now prioritize those siblings along
the branch under the walker until they are ready. The fallback remains
unchanged. On the repeated flight the first visible frame had four
small meshes at 505 ms. These intervals exclude application startup.

The clean run on [Ray cf53f9c](https://github.com/splativerse/ray/commit/cf53f9cc29b2e0361c83855e479554a8adc693cd)
passed 28 checks. All 792 video frames matched camera rows and GPU
timings. Median GPU time was 4.78 ms and p95 was 8.12 ms. The longest
interval in the matched sample was 32.9 ms. The captured region kept
the same digest after both the provider and renderer rebuilt it.

The earlier stalls coincided with saving three stills. Encoding two
unchanged images with Qt's default PNG settings took 115 and 129 ms.
Fast lossless compression took about 18 ms each, at the cost of
15–18% larger files. Decoded pixels and frame numbers matched.
Ray uses this setting for interactive PNG captures. Frame intervals
immediately after the three captures fell from 129–143 ms in the
earlier build to 33–34 ms in Release. The builds also differ in
optimization, so use the encoder comparison to isolate compression cost.

### Native rock and ice shapes

Both frames look at the same 179 blocks and 1,152 chips on 190/p5.
Compare the upper right block and the chips casting long shadows.

| Earlier hulls | Lithos fresh fractures |
| --- | --- |
| ![Earlier blocks with straight rims](figures/fragments-hulls.png) | ![Jointed blocks with irregular facets](figures/fragments-lithos.png) |

The [fragment journey](../../programs/README.md#compare-mineral-ground-and-frozen-water)
also placed 384 blocks and 1,152 chips on 10/p13. Both visits changed
the mesh resource ID and preserved the starting address, placement digest,
first ID, nearest fragment and fine cover. Six camera recordings covered
a lamp, a turn, a close inspection and ascent. Of 608 distinct recorded
frames with surface data in the new run, 606 matched renderer timings.
The 95th percentile GPU time ranged from 2.13 to 5.08 ms across those
clips. These are single-run observations at 800 × 600.

Both versions lost shadow detail abruptly on ascent. Ray then retained
the primary fragments in its first coarse pages and refreshed the shadow
map when the initial empty footprint filled in. The map now treats
horizontal coverage and distance to the eye separately.

![Mineral ground with faint marks at left and directional shadows at right](figures/fragments-shadow-handoff.png)

Both crops show 190/p5 at about 327 m above the initial camera, with
Bodies `99d6f70`. Left is Ray `4b6a8f38`, right is `453f351`. At
400 m, a direct arrival from orbit and a return from below differed by
0.56 mean absolute gray levels out of 255 in the central crop. Landing
after a 1.09 km crossing recovered the original placement. During the
crossing the camera pitched from −89° to −24° and some oblique views
still lost detail. Ice shadows also softened earlier in the revised film.
See [Ray #132](https://github.com/splativerse/ray/issues/132).

Bodies `9e3efa0` then used the measured local grade for new dry mineral
and ice resources. On that same p5 patch the count changed from 179 to
176 blocks and the fine share from 21.2% to 20.0%. The frozen sea kept
its resource and placement digest. It still uses a substitute display
radius. The combined fragment journey passed ten checks. Of 627 distinct
recorded frames, 625 matched renderer timings. Neither this grade estimate
nor the images establish where loose material travelled.

### What fits below a bank?

On 190/p12, follow a line uphill from the centre of a terrain cell.
A dip cuts off the ridge behind it. Bodies uses the tallest connected
rise on four such lines to limit the thickness of a local fragment.
Thin slabs still fit. Ray already sampled these heights and passes
them on both detailed and coarse deliveries of level zero pages.

![Below 0.4 m of rise, the 95th percentile plan diameter falls from 1.42 m to 0.88 m. Above 1.2 m the two distributions nearly coincide.](figures/bank-size.png)

The [100-page comparison](../../tests/block_field/README.md) used identical
proposals in all three modes. Within the 640 m sterile window the
profile retained 1,247 block IDs from edge placement. Of these, 354
became smaller and none grew. Reduced footprints let other proposals
fit, bringing the total from 1,287 to 1,429. Of the dry cells, 42%
contained no blocks. The three planted windows retained their
plant counts. All 1,001 mixed or wet cells excluded mineral fragments.

In the [recorded walk](../../programs/README.md#compare-mineral-ground-and-frozen-water)
Ray's nearest block was 4.38 nominal metres from the first stop.
At the second stop a complete 16 m search found chips only. The wider
survey put the nearest proposed block at 17.82 m. The central counts
agreed at all three checked pages. Both journeys passed 24 checks.
All 2,022 distinct recorded frames across eleven clips matched timings.

Use `survey` to check for `sizeModel` set to `bank-1` on mineral blocks.
This assumes local detachment at the scale of the sampled cell. It
does not explain isolated glacial deposits, long talus runs or parent
rock. The fitted display mesh can differ from the sampled axes.
Ice retained its previous placement. A [later ascent](#how-long-do-the-ice-shadows-last)
tested the early loss of contrast separately.

The [landscape report](../../programs/README.md#trace-a-potential-drainage-route)
and the [placement worker](https://github.com/splativerse/bodies/blob/main/modules/substrate/README.md#query-the-bank-and-the-proposed-fragments)
now query the same registered rise rule with their respective terrain
profiles. Only the worker binds the cell needed for fragment proposals.
Switching the worker to graph queries preserved all five survey tables
byte for byte across 100 pages (6,400 cells), including candidate IDs
and empty cells. The landscape test checks clock reversal and verifies
that the submerged shelf has no exposed bank measurement.

### Where do boulders collect?

This earlier edge-only comparison predates the profile. Each row
shows one walking position on 190/p12. The left view uses
the previous placement. The right uses local relief. In the lower row
the two nearest boulders disappear while the more distant block and
its long shadow remain.

![Walking across dry slopes before and after local placement. The right hand views have open foregrounds and blocks along the opposite slope.](figures/block-walk.jpg)

Ray passes four elevations it already reads around each cell.
[Bodies](https://github.com/splativerse/bodies/blob/main/modules/substrate/README.md#where-mineral-blocks-collect)
uses uphill relief to estimate a source and local curvature to estimate
retention. The ordinary cover and collision limits still apply. On the
same page, the first complete 16 m search found a block at 8.12 nominal
metres. The second found only chips. The [larger survey](../../tests/block_field/README.md)
put the nearest block there at 17.82 nominal metres.

![Block locations on the same 640 metre chart. Random thinning leaves more blocks on crests than the relief rule.](figures/block-field.png)

In this 1,600-cell window, 47.19% of cells had no blocks, up from
4.19%. The new placement had 359 pairs within eight nominal metres.
Selecting 1,287 of the original 2,583 blocks at random gave an average
of 261 such pairs over 1,000 trials. This supports local clustering.
At the next scale, 872 adjacent occupied cell pairs fell inside the
shuffled range of 840–898. There is no evidence here for longer belts.

The inland, hillside and coast windows on 5158/p3 were too sparse to
establish the same clustering. None of the 1,001 partly or fully wet
cells emitted mineral blocks or chips. Ice kept its previous placement.
The [two journeys](../../programs/README.md#compare-mineral-ground-and-frozen-water)
passed 24 checks. Eleven clips contained 2,003 camera samples and
1,996 distinct frames with matched timings.

The rule models local exposure. It cannot distinguish the foot of a
fault scarp from a similar impact rim. A future [regional guide](#regional-terrain-diffusion)
should preserve which slopes feed the same hollow, as well as basin
outlets. Compare the location and extent of these patches across chart
boundaries before accepting a guide. No learned terrain runs at launch.

### How big can a fragment be?

In a [controlled source study](https://github.com/splativerse/bodies/blob/main/modules/substrate/README.md#how-large-a-block-can-a-source-supply),
a 9 m feature could release at most 0.9 m in one piece. On a 20 m
feature the assumed fracture network limited pieces to 1.6 m.
Growing the source to 200 m then changed no block. The same test
checked that small debris still appears when no block fits. The
ordinary live path has no source span or fracture measurements yet.

### What rounded the rock?

The [native Lithos comparison](https://github.com/splativerse/bodies/blob/main/modules/lithos/README.md#fresh-fracture-and-mechanical-abrasion)
varies one transport setting on each jointed basalt shape. Each row
shows the same seed at the same 1.4 m span. These are projections of
detail level 4 meshes with uniform lighting. Ray still uses fresh
fractures when the local wear history is missing.

![Three seeds with sharp corners on the left, softened edges in the middle and rounded shapes on the right.](figures/block-abrasion.png)

Across 16 seeds the average 95th percentile turn between adjacent face
normals fell from 21.26° to 13.29° to 5.56° at this detail. With zero
liquid, exposure or transport the control retained every fresh vertex.
The highest setting also makes these examples look more alike.

For future placement, keep the source, carrier and abrasion separate.

* A plausible [talus source](https://irma.nps.gov/DataStore/FileSource/Get/1038936?filename=dino_geology.pdf#page=23)
  needs an exposed bank and a connected downhill route. Carry the
  parent material and fracture pattern into a group of angular blocks.
* A mobile abrasive load can [round edges before the long axis shrinks](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0088657).
  A wet cell or the age of the planet alone cannot supply this history.
* A [glacial erratic](https://www.nps.gov/places/acadia-earthcache-stop-two.htm)
  can carry a different material onto an open slope. Require evidence
  of past ice transport and release. A frozen sea or atmospheric ice
  does not supply it.

These are proposed conditions. No current observation reconstructs
cliff retreat, cumulative abrasion or glacial transport.

### When a height field fills a shelter

![Ray under identical light. A filled height envelope, an undercut and a resistant pedestal.](figures/formations.jpg)

The same cap and light give three different results. At the left,
one height per point fills the entire volume below the cap. In the
middle, more wear in the lower beds leaves space to walk underneath.
The resistant control on the right blocks the route again. The
[formation study](../../tests/formation/README.md) checks all 6,336
faces of each outcrop and every grounded fragment against the floor.

![Five frames from the Ray track showing approach, shelter and return.](figures/shelter.jpg)

The sand floor, rock underside at 3.226 m and roof at 4.384 m share
one horizontal location. The cap blocks direct sunlight at the sheltered
point. All 322 frames matched camera records. The camera crossed the
reference boundary between frames 58–59 and 261–262, reaching 3 cm
from the local Z origin during the pause.

**Keep a closed solid for the undercut.** This was a standalone Ray
scene with a scripted camera and no collision response. The reference
line did not trigger tile eviction. Defer generated placement until
a walking observer and shadow queries agree through streaming.

## Operator review

- [x] [Suppress legacy litter on explicitly bare ground](https://github.com/splativerse/ray/issues/131) at 190/p12 while retaining planted cover.
- [x] [Show rocks and stones on ordinary suitable dry land](https://github.com/splativerse/splativerse/issues/45), including mixed coasts and planted terrain. Retain dry and frozen controls.
- [x] [Keep connected signposts and a bottom body strip in Spatial](https://github.com/splativerse/navigator/issues/11). Select, double-click to frame, then return independently of Ray.

For the bare-soil control, use the preserved 190/p12 scene at
`1-plates-sea0.11@26.3638710,-47.3892361,135.39,90.46,-14.29`.
The scene declares bare ground. A brown albedo alone cannot establish
canopy cover. Compare a path through planted 5158/p3, an exposed slope,
a shore and a sterile site. Inspect the accepted fragment type and scale
and verify that stones catch light at walking height. Repeat the
[existing dry and frozen controls](../../programs/README.md#compare-mineral-ground-and-frozen-water)
before drawing conclusions from the mixed cases.

### A frozen sea at its own radius

On 10/p13 the graph gives a radius of 2,949,804.855 m. Ray now uses
2,949,805 m for the ice, the gas above it and the observer. The
[fragment journey](../../programs/README.md#compare-mineral-ground-and-frozen-water)
checks the camera distance independently at walking height, 800 m
higher and 5,899,610 m above the ice.

![Ice blocks at walking height, the same blocks lit by a lamp, the whole disc from orbit and the original view on return.](figures/ice-return.jpg)

The flight returned within 0.03 mm of the starting position. All 1,532
accepted records had the same digest and the first fragment kept its ID.
Ray retired 16 pages during the trip. The provider released none, so
we checked regeneration separately by restarting the application.
The orbit movie matched all 641 frames to camera and GPU samples.

| Visit to 10/p13 at 0°, 0° | Radius in metres | Placement digest prefix |
| --- | ---: | --- |
| Previous build and its restored save | 6,371,000 | `99561c3d` |
| New visit, return from orbit and restart | 2,949,805 | `b11fe216` |

Bodies `b54e6c6` registers the projection when Ray `c284afc8` offers
`radius-sea-ice`. Each angular page now covers a smaller area in metres.
Navigator `56e6b7b` can reconstruct the previous projection for a saved
system. The scene revision and camera still have to match. Moving the
scene directory changes the include paths and can invalidate that check.

This world still has a level ice surface. The spot on the disc is a
reflection. The gas column is present and cloud cover is unknown, so
the scene uses a clear preview. Partial seas, including the living
coasts, retain their calibrated surface radius.

### How long do the ice shadows last?

The upper row shows 10/p13 on Ray `e608f3d9`. The lower row repeats the
same views on `88ba46e4`. Read left to right at 180, 240, 400 and 525 m
above the walking camera. All eight crops use a 30 mm lens and fixed
exposure. The camera looks one degree off vertical.

![The first pair matches closely. The new shadows soften earlier in the second pair and remain visible in the two rightmost frames where the old view flattens.](figures/ice-shadows.png)

Two things changed. Ray blends sampled sunlight into the local shadow
map over the last 60 m before the 250 m ray limit for low cover. In the
second pair, the difference in mean gray between pixels at 247–249 m
and 251–253 m from the camera fell from 2.72 to 0.60 on a 0–255 scale.
The near side lost some contrast. Scenes with authored shadow casters
keep their existing ray calculation.

Compact pages now stay available through 900 m of page distance in the
same horizontal footprint. Shadows fade with slant range from 450 to
900 m and can also fade near the map edge. On the 30 mm ascent we
projected the original +100 m patch onto each later image using the local
plane, sampling 16 points per pixel. The share of the original contrast
at +400 m rose from 26% to 39%, and at +600 m from 3% to 27%. This
measures the combined appearance of the blocks and their shadows.

The [short lens check](../../programs/README.md#compare-mineral-ground-and-frozen-water)
holds the ground scale nearly constant. It uses heights above the ice
datum, aligns the crops at nadir and measures the slope of the distant
gray values against the close ones. The preserved `671121f4` build scored
0.306 and the new renderer scored 0.459. The 0.35 threshold is specific
to this view. The result can vary with the shadow map already in memory.

At 800 × 600, GPU time at the 95th percentile rose from 3.32 to 3.72 ms
on the frozen ascent. At about +700 m Ray still drew 192,214 field
splats where the previous view drew none. The dry ascent measured 5.64
and 4.85 ms respectively. These are single flights. The steady standalone
Cornell scene measured a median 3.24 ms on both the preserved release
and the new build. Oblique crossings, the last page boundary and
separate measurements of the shadows remain open in
[Ray #132](https://github.com/splativerse/ray/issues/132).

### Recorded review on 28 December

Use the [woodland journey and manual addresses](../../programs/README.md#find-forest-and-stones-on-the-same-planet).
The review used Bodies `223e849`, Life `2dd8745`, Ray `0c872c0`,
Navigator `1a257f5` and the application route `b88c34f`.
The opening and saved observers are unchanged. The biological profile
matters when comparing the preserved 190 system with other launches.

| Observation | Result |
| --- | --- |
| 5158/p3 at 10°, −152° | Forest reached the visible horizon on first descent from 1,100 to 250 m and on return. The return reported 345 released pages, 2,569 completed canopy surveys and zero survey or page failures. |
| Sparse hillside and grove | Gaps remained visible. The dense sample supplied 193 compact crowns among 384 woody placements, up from 105. The sparse sample still supplied 368 narrow poles. Local limits continue to constrain height. |
| Planted ground | The page near 22.699178°, −151.9990597° accepted 15 mineral blocks and 439 chips alongside living forms. A stone was visible between tufts. |
| Sterile 190/p12 | At the reported pose the page held 105 blocks and 504 chips. No trees or golden litter appeared. Both walking pages regenerated identical placement digests on a second launch. |
| 5158/p3 island, overhead and dusk | Joining fine terrain edges removed the observed cuts. Fading soil detail locally removed the repeating page borders. Subdividing long low-sun intervals suppressed the alternating twilight bands in the preserved scene. |
| Spatial | Single click selected a body. Double-click framed it. Back restored the prior scope. The moon check ran with Follow off and on. Six star labels fit across 8.845 light years and two fit at 163.5. |

These are accepted counts for whole regions. Occlusion, distance and
projection determine how many objects can be seen. The dry 190/p5,
frozen 10/p13 and sterile 9354/p6 controls also passed.

At 800 × 600 the woodland recording paired camera samples with renderer
timings by scene and frame. Values give median and p95 in milliseconds.

| Clip | Paired / sampled | GPU | Renderer interval |
| --- | ---: | ---: | ---: |
| Forest approach | 293 / 475 | 4.54 / 6.04 | 16.65 / 16.82 |
| Shore and sparse hillside | 151 / 454 | 4.78 / 7.76 | 16.48 / 16.82 |
| Mixed ground | 101 / 101 | 7.35 / 9.02 | 10.10 / 16.72 |
| Forest return | 132 / 208 | 4.12 / 7.67 | 16.61 / 16.84 |

For a visual and cost reference, launch `./splat 190 --no-session` with
the legacy cover, then enter `go p12 orbit` and
`ray goto 1-plates-sea0.11@26.3638710,-47.3892361,550,90.46,-9`.
The same coordinates with the biological profile resolve to sterile
ground. At 550 m above datum, 30 mm and 800 × 600, the legacy stand
measured 5.84 / 11.76 ms GPU on 68 paired frames. Generated 5158/p3
at 10°, −152° measured 4.42 / 4.60 ms on 32 paired frames in the
550 m hold. These are different populations and sight lines.

The [previous inland route](milestone-5.md#acceptance-results--28-december-2026)
included walking and different views. These timings describe the clips
above. Unpaired frames and physical display latency remain unmeasured.

Far cover estimates sample 64 plots per tile. Exact stems and gaps
resolve nearby. Check silhouette changes and shadow handoff on other
approaches under [#40](https://github.com/splativerse/splativerse/issues/40).
Fragments use a bounded palette of faceted shapes. Cross-region competition
and broader geological variety remain open. The [terrain join](https://github.com/splativerse/ray/blob/main/docs/terrain-seams.md)
changes displayed rims only. A separate dark patch on the right shore
still warrants a shadow check. The [twilight comparison](https://github.com/splativerse/ray/blob/main/docs/atmosphere.md)
uses the saved illumination and an estimated screenshot pitch.

A separate 1,430 × 740 recording crossed 15 km and reversed the clock.
All 680 movie slots matched their sidecar. The paused address and epoch
matched the last of 25 applied updates. The middle of the paused image
failed the brightness check. The horizon was visible but faint, with
no alternating bands. Track that [exposure change](https://github.com/splativerse/splativerse/issues/34)
separately from the depth sampling correction.

## Forest regression · Keep the far hillside populated

In the hillside review, a sparse stand ends along a sharp line. Whole
tiles of trees appear on approach. Closer in, individual crowns also
turn blurry while their silhouettes are still easy to distinguish.
Measure these two transitions separately.

The [earlier dense forest](https://github.com/splativerse/ray/blob/081cce491a08114ec5bac1d26d299fc214f49a97/src/apps/ray/live_land.cpp#L434-L489)
used stand Gaussians through level 9. The [previous streamed path](https://github.com/splativerse/ray/blob/3e58854d20a565321364923eade39d9788513fe5/src/apps/ray/live_land.cpp#L544-L548)
stopped at level 2. At that level [uncached cells are skipped](https://github.com/splativerse/ray/blob/3e58854d20a565321364923eade39d9788513fe5/src/parametric/land/planet.cpp#L1781-L1797).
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

### Why the hillside looks like posts

At 17305/p2 the dark marks had two causes. In the distance Ray assigned
the largest material to the entire tree. Wood took 54–65% of the mesh
area on twelve narrow prototypes. Three foliage materials shared the
rest. This made the whole tree take the colour of the trunk.

![The centre of the far stand changes from a dark brown strip at left to green crowns at right. Both crops use the same camera and fourfold pixel enlargement.](figures/canopy-bands.png)

[Ray e75f0806](https://github.com/splativerse/ray/blob/e75f0806/docs/how-land-grows.md#surveying-an-unvisited-hillside)
now separates the upper and lower materials when their shapes warrant
it. Across both worlds all 12 narrow prototypes split. All 24 compact
and branching prototypes kept their previous representation. Coarser
stands keep one splat per occupied footprint. Mesh area measures the
input to this approximation. Visible coverage also depends on overlap,
projection and lighting.

![A view from about 15 metres away on 17305/p2. The narrow trees have bare stems with small crowns. Broader trees and low plants grow alongside them.](figures/pole-stand.jpg)

Closer inspection reveals the second cause. The generated trees really
are slender. The pole at centre is about 5.1 m tall. Its lineage gives
it a crown diameter of 11% of its height. The density and proportions
of these forms remain a question for the growth and placement providers.

#### Approach and return measurements

Follow the [camera route](../../programs/README.md#inspect-a-narrow-crown)
with Life enabled. Each pair used the same four poses with fixed exposure,
30 mm lens, 800 × 600 output and 25 Hz recording. At every hold the
camera address, forward vector and tree counts agreed. The four resident
placement digests matched. The distant holds had no detailed page digest.

| World and Ray revision | Matched timings / recorded frames | GPU median / p95 (ms) | Peak tile memory (GB) |
| --- | ---: | ---: | ---: |
| 17305/p2 · 504950cf | 652 / 652 | 3.71 / 5.97 | 1.07 |
| 17305/p2 · e75f0806 | 647 / 648 | 3.99 / 5.85 | 1.20 |
| 5158/p3 · 504950cf | 647 / 647 | 3.51 / 5.83 | 0.78 |
| 5158/p3 · e75f0806 | 649 / 649 | 3.52 / 5.98 | 0.80 |

One recorded frame repeated a renderer ID. No tiles were refused.
These are individual flights on one machine. The 5158 route looks
out across water and showed little visible change. The results leave
open shadow continuity and changes in individual locations as surveyed
cover gives way to exact placements.

### Distant shadows

![Local and extended shadows on the same routes. The upper row shows the baseline. Below, the forest casts beyond the bend and the terrain shades more of the distant valley floors.](figures/shadow-pair.jpg)

[Repeat the comparison](../../programs/README.md#measure-distant-shadows).
On the left, watch the shore and the small stand in front of the forest.
On the right, look at the gullies above the central summit. The upper
and lower holds use the same address and exposure. Clouds can drift
between runs.

**Scatter.** Ray projects the same resident aggregates into a second
light map. It blends the two estimates of direct transmission, counting
each shadow once. The 4,096² near grid keeps its resolution. The outer
2,048² grid has 32 m cells and leaves a margin for filtering. It reached
32.26 km on the p12 climb, with a fade over the last 6%. The horizon
can lie farther away. Nothing requests missing pages to fill the grid.
Low cover without distant aggregates retains its shorter shadow range.

On one Radeon RX 7900 XTX the local-only flight had 727 distinct
recorded frames and the extended flight had 703. Frame interval p95
went from 17.06 to 17.29 ms. GPU p95 was 9.69 and 9.60 ms respectively.
The extra map took 67–75 ms of background work on three populated
updates. Allocating it costs 32 MiB each for staging and display plus
temporary worker storage. These runs cannot establish a GPU speedup.
Page arrivals and a moving sun can still outrun the map.

**Terrain.** The right pair uses a 112 mm lens aimed at the basin
from 150 km along the surface. The outermost height grid fades near
its edge. Its clamped height could still prevent a shadow ray. Ray now
consults the terrain ray cache where that estimate fades or the height
is missing. This lets a ridge cast onto another slope as long as both
remain in the resident mesh. The atmospheric approximation still fades.
In the 60, 100 and 150 km comparison, frame interval p95 was 17.35 ms
before and 17.31 ms after. Farther terrain remains approximate. Local
solid geometry keeps its own shadow rays.

### Shadows from placed objects

A mesh and an analytic box stand on the same airless plain. Red light
comes from the left, blue from the right. Where a box blocks the red
sun, the ground shows blue. Each camera is 2.4 km from its target.
The upper row of objects uses a mesh. The lower row uses a solid.

| Sun | Before | With [Ray ffe98f5a](https://github.com/splativerse/ray/commit/ffe98f5a) |
| --- | --- | --- |
| 31° | ![Missing blue strip behind the upper mesh](figures/cast-far-before.png) | ![Both blue strips visible](figures/cast-far.png) |
| 79° | ![Both blue strips absent](figures/cast-high-before.png) | ![Short blue shadows touching both objects](figures/cast-high.png) |

At low sun the distant ray skipped the mesh. At high sun the hill map
reported clear terrain and both tests stopped early. Ray now checks
scene geometry separately from the scatter already represented by the
light map. In the low view, the median red channel behind the mesh fell
from 116 to 2 on an 8-bit scale. Blue stayed at 133. In a fourth view,
a lower roof received that mesh shadow across part of its top. Red was
1 in shade and 130 on the exposed end. [Run the checks](../../programs/README.md#measure-distant-shadows).

The forest and ridge flights matched 1,281 distinct camera frames to
GPU timings. The basin returned within 0.02 luminance levels of the
first hold. The two clocks and generated elevations are unchanged.
A separate run capped Ray's estimate at 1,024 MiB. It retained a
5,900 m local grid with 214 contributing pages at maximum range and
skipped both outer buffers. All 626 distinct frames in that run matched
GPU timings. Earlier, one run ended one GPU result short. The recording
helper now allows up to two seconds for the last measurement before
leaving the scene. Missing results still fail the comparison.

These are controlled checks on a Radeon RX 7900 XTX. The cap exercises
the allocation decision. The following check exercises the failure path
after admission.
A central ray approximates scene shadows on distant splats and during
the transition between the near shadow rays and the light map.

### Did the same trees cast the returning shadow?

A flight over 5158/p3 exposed an intermittent mismatch. The original
6,944 accepted placements and their digest came back after eviction.
Ray drew individual trees but its last installed map still used their
level-one parent. The mismatch persisted for the final 150 sampled
frames. The map covered the same distance, so coverage alone missed it.

Ray now remembers when the map centre used a coarse page. Once the
same page resolves under the observer and pending work settles, Ray
can refresh that map once. It keeps the previous lighting while the
new map builds. Changes to distant neighbors alone do not trigger
this refresh.

![Woodland, western shore, altitude and return, with both shadow maps above and only the local map below](figures/forest-return.jpg)

[Repeat the flight](../../programs/README.md#follow-a-casting-page-after-eviction)
with fixed exposure. Read the two rows from left to right. Each cell
shows a frame from the end of a hold. The trace follows the original
terrain tile through every stop.

| View | Selected level | With both maps | Local map only |
| --- | ---: | --- | --- |
| 250 m above datum | 0 | Both | Local |
| 7.7 km west, 450 m above datum | 3 | Wide | Neither |
| 44 km above datum | 6 | Neither | Neither |
| Return to 250 m | 0 | Both | Local |

Each map entry records inclusion of this page in the caster inputs.
A particular shadow can still be hidden by terrain or other objects.
At the western stop the visual difference is subtle. On the last
approach with only the local grid, the new rule requested a map at
frame 2,774 and the copy occurred at frame 2,792. Every stop had
150 consecutive frames with stable page and inclusion readings.

| Run at 800 × 600 | Distinct frames with GPU timings | p95 frame interval | p95 GPU |
| --- | ---: | ---: | ---: |
| Both grids | 1,025 | 17.16 ms | 9.15 ms |
| Local only | 1,005 | 16.98 ms | 9.15 ms |

One frame repeated in the local recording. At the final stationary
hold the largest mean absolute change between adjacent movie frames
was 0.63 levels out of 255 in both runs, using the central 560 × 400
crop reduced to 140 × 100 grayscale. This test covers one occupied
page. Empty neighbors, self-shadowing within a crown and long
oblique views still need separate checks.

### Moving shadows on distant crowns

![A moving box casts across the centre of a grouped stand, then moves back. The lower right stand stays lit.](figures/stand-shadow.jpg)

At 8,025 m altitude the view resolves stands of trees. A dark patch
could be a clearing in shadow. To isolate crowns, a second pass marks
each level of detail. The test keeps pixels whose entire 3 by 3
neighbourhood belongs to the same grouped level. It samples the same
two circles in the three ordinary frames at fixed exposure.

| Receiver | Interior pixels | Before | Shadow across centre | Return |
| --- | ---: | ---: | ---: | ---: |
| Centre stand | 476 | 73.32 | 13.00 | 73.52 |
| Control stand | 202 | 78.01 | 78.27 | 78.20 |

The values are displayed luma on a scale of 0 to 255. The large
analytic box isolates the response to an external shadow. This check
cannot establish internal leaf shading or coverage past the last page.

At 2.4 km the ground kept part of the previous shadow when a solid
moved. Ray now changes the lookup key for stored visibility when a
tracked solid changes shape or position. The primary red channel on
the first patch measured 4, 116 and 3 as the shadow moved away and
returned. The other patch measured 99, 2 and 99. A blue light on the
opposite side checked the direction independently. Moving mesh tracks
on landscape scenes remain unsupported.

Dropped physics objects now affect the final estimate on distant splats
as well as close ones. Their shadow tests still require resident geometry.
The local box shadow returned after a 60 km round trip and disappeared
on removal. In a [separate physics test](https://github.com/splativerse/ray/blob/5dd4283e/docs/physics.md#how-far-does-a-falling-box-cast-a-shadow)
the crown darkened by 41.0–42.6 luma levels at four distances from
245 to 300 m. It recovered to within two levels before the box was
removed. The test keeps the projected size fixed. It also exposed a
weak-gravity sleep error. Ray 5dd4283e keeps the unsupported box
falling until it reaches the ground. Generated stand self-shadowing
and eviction of the last casting page remain open.

For generated stands the light grids use the leaf area supplied by
the survey before the display opacity fit. A four-plot sample keeps
72 m² at the grouped level. Previously it contributed 33.84 m².
Legacy 190/p12 uses a different calibration and stays unchanged.
A matched ascent on 17305/p2 showed only a small change and clouds
obscured the highest view. Visible changes between distance levels
remain under investigation.

With [Ray b064aa25](https://github.com/splativerse/ray/commit/b064aa25)
the forest and two unscaled ridge flights passed 23 checks. All 2,010
distinct recorded frames had camera and GPU timing records. The valley
flight now films both the descent and the return under the higher sun.
Only cloud coverage was overridden to see the ridge.

A controlled staging map refusal left 1,700 m of local support through
a resize and a switch from forest to ridge. Loading the forest again
on the same device restored 32,256 m of outer support across 494 pages.
The test leaves the driver's memory available. Exhaustion on a low-memory
device and shadows from objects after eviction remain open.

[Reproduce the checks](../../programs/README.md#measure-distant-shadows).

### When crowns merge into stands

The [fixed-angle climb and return](../../programs/README.md#follow-a-stand-as-individual-crowns-merge)
over 190/p12 isolates a visible change from individual crowns to
groups of trees. Ray transfers projected area between already resident
pages before computing opacity. It retains one set of casters. A fine
page without a small-instance slot also stops contributing those
instances to newly built shadow maps.

![Peak patch brightness changes fall from 12.45 to 6.04 on ascent and from 22.10 to 7.66 on descent.](figures/stand-continuity.png)

The comparison uses the same 800 × 600 framing and fixed exposure.
An independent detail recording identifies forest interiors.
Camera telemetry projects the samples onto a spherical shell 150 m
above the reference radius and back into adjacent frames. For every
pair we measure the largest absolute change in **mean** luma across
24 × 24 pixel windows with at least 200 valid samples. This catches a
whole patch changing together. Values are in display levels out of 255.

| Measurement | Previous Ray b064aa25 | Area blend |
| --- | ---: | ---: |
| Largest patch change on ascent | 12.45 | 6.04 |
| Largest patch change on descent | 22.10 | 7.66 |
| Median per-pixel change on ascent | 2.77 | 2.97 |
| Median per-pixel change on descent | 2.81 | 3.00 |
| Distinct frames with GPU timing | 322 | 320 |
| GPU time, 95th percentile | 6.12 ms | 5.90 ms |

The pixel rows give the median across pairs of the mean absolute
difference within the sampled forest. Fine detail fluctuated a little
more. The small timing difference on a shared desktop does not establish
a speedup. Neither recording replaced its shadow map during motion.

A separate experiment refreshed the map whenever the set of active
pages settled. The worst descent change reached 62.88 levels during
a map update. We left that trigger out. Fixed-radius page replacement,
camera turns, other detail boundaries and late arrivals still need
independent checks. See [Ray #93](https://github.com/splativerse/ray/issues/93)
and [Ray #133](https://github.com/splativerse/ray/issues/133).

### A ridge above the snow basin

![The same ridge on 5158/p3. At left the low sun lights the crest and leaves the snow basin blue. At right a higher sun reaches the basin.](figures/ridge-pair.jpg)

[Fly the route](../../programs/README.md#watch-a-ridge-shade-the-valley)
at the generated scale. The crest reaches 4,335 m above the terrain
reference sphere. The basin sits at 2,848 m. The 1,487 m difference
is independent of the sea datum. At 78,000 s the sun is 18.52° up
from the basin and the survey reports a 23.95° horizon in that
direction. A separate transect sampled every 4 m finds a shoulder
1,412 m away at 24.30°. At 64,000 s the sun clears the ridge.

At fixed exposure the 9 × 9 patch around the projected basin at
(535, 508) averaged RGB (127, 141, 152) at 78,000 s and (248, 243, 233)
at 64,000 s. The low-sun result repeated to the same rounded values
after a climb to 8,500 m and return. All 534 movie frames matched
GPU timing. Frame interval p95 was 17.11 ms and GPU p95 was 5.94 ms
on the Radeon. The terrain probe establishes occlusion. Pixel values
also depend on clouds, surface angle and atmospheric scattering.
This route tests local relief. It leaves horizon coverage open.

### A ridge beyond the local survey

![The valley from above and 43 metres above the snow. The left column shows the low sun behind the ridge. The right column shows sunlight crossing the slope.](figures/valley-sun.jpg)

[Replay the flight](../../programs/README.md#watch-the-sun-clear-a-ridge-19-km-away)
on 5158/p3. Along the first bearing, the valley drops to 2,290 m
and the ridge rises to 4,770 m. The difference of 2,480 m comes from
the generated terrain. The original 43% cloud cover hid the ridgeline
from above. This comparison sets cloud cover to zero in an isolated
session and holds the lens and exposure fixed.

The observation point sits at 2,838 m. The 2,880 m site survey reports
direct light at both times. The first obstruction is well outside that
search radius. We sampled two 40 km profiles along the primary's bearing
with Ray's terrain probe, every 2 m near the observer and every 10 m
beyond 256 m. The profiles include curvature and use the same scale
on both axes. The figure shows the first 26 km.

![A 1.70 degree centre ray meets terrain at 13.47 km. A 9.22 degree ray clears the ridge.](figures/valley-profile.png)

At 20,000 s the primary stands 1.70° above horizontal. Its centre ray
first meets ground at 13,466 m. The ridge reaches 5.82° at 18,666 m.
At 24,000 s the bearing has shifted by 0.91°. The primary at 9.22°
clears the 5.71° skyline. The disc appears above the ridge in the low
camera. From above, the 9 × 9 patch around the projected observer at
(172, 337) brightened from 85 to 197 on a 0–255 scale. The flight
paired 392 frames with GPU timings. Both low views stayed in flight, above
Ray’s 30 m threshold for starting on foot. The profile tests geometric
visibility independently of brightness, which also depends on the air
and incidence angle. This comparison does not establish shadow range
for objects absent from memory.

#### When does light reach the snow?

![Four progressively later views of the same valley above four crops of the receiving slope. Sunlight reaches the centre between columns two and three.](figures/ridge-clock.jpg)

At the same oblique camera, exposure and native terrain heights, the
centre of the star clears the skyline between the middle two frames.
The upper row shows the whole valley. Each lower crop starts at
(30, 270) in an 800 × 600 image. Compare the slope at (172, 337)
with a spur at (129, 449) that was already lit. Each reading is a
9 × 9 mean on a 0–255 scale.

| Clock (s) | Star elevation | Skyline | Range to crest | Slope | Exposed spur |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 21,500 | 4.53° | 5.83° | 18.556 km | 105.21 | 195.70 |
| 22,000 | 5.47° | 5.83° | 18.536 km | 115.96 | 204.43 |
| 22,250 | 5.94° | 5.82° | 18.506 km | 161.41 | 207.36 |
| 22,500 | 6.41° | 5.82° | 18.496 km | 178.48 | 209.84 |

The slope brightened by 45.45 levels as the spur changed by 2.93.
The short survey reported light at all four times. Each longer profile
used the actual bearing at that time. The four recorded holds paired
577 frames with GPU timings. These separate holds bracket the crossing.
They cannot establish how smooth the transition looks at a fast clock.

### Following a shadow around a bend

![Three views of the same forest. On the left shadows stop near the observer. On the right shadows follow the outside of the bend.](figures/forest-shade.jpg)

The [flight](../../programs/README.md#follow-a-forest-shadow-from-above)
uses the historical 190/p12 preview. The old light map stopped at the
first level of sketched trees. [Ray 0b346dff](https://github.com/splativerse/ray/commit/0b346dff)
also projects the visible Gaussian crowns and groups of trees through
page level four. Each splat can contribute to both a picture and a
light map. This adds no second set of visible instances. Nearby rays,
the local canopy grid and the low cover range retain their own roles.

The map widens with clearance. The supported radius reached 5.9 km
and the last shadows faded by about 5 km. At the first 800 × 600 hold,
18.40% of the pixels in a rectangle around the bend fell below 56/255
in greyscale, compared with zero before. On return the result was
18.38%. The rectangle spans x 400–519 and y 150–209 in the uncropped
frame. It includes the canopy. A nearby clearing stayed within 0.06
grey levels of the control at the first hold.

All 633 distinct frames in the new recording had timing pairs.
The p95 interval was 17.03 ms. Median shadow rebuild time on background
threads went from 158 ms to 282 ms in the first attempt, then 197.5 ms
with parallel packing and reuse of coarser splats. GPU p95 was 6.34 ms
before and 10.76 ms after. Desktop load changed during the comparison.
Repeat under matched load before drawing conclusions about GPU cost.

The generated 17305/p2 route passed all four holds. It retained 12,218
standing trees at the middle hold and 10,702 nearby, with no refused
pages. Of 617 distinct frames, 616 had paired timings. Distant groups
can still change shape and tint at a page transition. Track that
separately in [Ray #93](https://github.com/splativerse/ray/issues/93).

#### What could a smaller shadow representation preserve?

![One green crown and its shadow merge as the distance between their centres drops below a pixel. At two pixels, a single footprint fills the gap.](figures/shadow-gradient.png)

Two offline experiments explored further reductions. In the first, a
single Gaussian matches the area, centre and covariance of a synthetic
plant and shadow. A colour gradient along the projected light matches
the first moment of the foliage. Two 0.55 pixel standard deviations
and a half-pixel separation gave relative RGB error of 7.04% with a
gradient and 8.68% with uniform colour. Error is measured against the
change from clear ground in linear RGB. At two pixels both errors
approached 45%. A bright gap needs separate footprints. Test projected
overlap and depth continuity before combining the two on real slopes.

![Direct and trained leaf shadows at two sun angles. Residuals remain on folded edges.](figures/blade-shadows.png)

The second experiment adjusted a 2,339 parameter ellipse fit on
12,231 leaf outlines. The training objective rewarded coverage inside
the blade at fixed area. A held-out Meadow blooms specimen supplied
151 folded blades and 3,020 triangles. Across six parallel light
directions at 2048², mean soft intersection over union rose from
74.35% to 75.43%. A simple geometric fit reached 75.08% and did
slightly better at all three low angles. Its total blocked area was
97.81% of the reference, against 97.72% for the adjusted fit. Keep
geometry as the baseline. A future comparison needs multiple crowns,
changing light, transmission and overlapping leaves at each reduction.
Neither experiment runs in the live renderer.

### Two stands with 384 trees each

![On 5158/p3 the inland view at left shows forest to the horizon. The hillside at right has large openings between crowns.](figures/canopy-mixtures.jpg)

The [woodland journey](../../programs/README.md#find-forest-and-stones-on-the-same-planet)
checks the mixture of accepted roots in the observer's home region.
These views cover different areas and use different angles. Each count
below describes just one 128 m region beneath the camera.

| 5158/p3 | Pole | Compact | Branching | Estimated area of crowns |
| --- | ---: | ---: | ---: | ---: |
| Inland at 10°, −152° | 75 | 304 | 5 | 69.23% |
| Hillside at 22.6988859°, −151.9988498° | 358 | 2 | 24 | 3.07% |

The area estimate is a separate CPU calculation. For each placed root,
scale its mature crown radius by its actual height divided by its mature
height. Add the resulting circle areas and divide by the nominal region
area. This ignores overlap, gaps in foliage, slope and chart distortion.
Both sites fill the six available canopy slots in every 16 m plot.
Raising the acceptance limit offline to 256 roots per plot
increased the estimates to 70.44% and 7.14%. Most additional stems on
the hillside were narrow poles. Increasing the budget alone would
still leave an open hillside.

In five other regions, including three near the cube corner on 17305/p2,
the same calculation counted placement before checking the exact ground
height at each root. One compact tree in the 5158/p3 waterfront region
landed 12.4 cm below sea level. Excluding it brought the form counts
into agreement with Ray in all seven regions. The journey checks that
the two stands remain mixed and have different dominant forms. The area
estimates are measurements for these revisions only.

The initial 29 December replay passed 14 checks across five clips. Of 1,386
video frames, two repeated a renderer ID and the other 1,384 matched
frame timings. The shore clip revealed a flash on the sudden jump
from twilight to the overhead hillside.

### Daylight after an instant jump

![Central crops at arrival, one second and 2.6 seconds. The earlier flight washes out the first two views. The new flight shows dark ground while detail refines.](figures/daylight-cut.jpg)

An identical sequence of four geographic jumps with fixed exposure
kept the ground visible. The automatic meter had carried night gain
to the new location. On this path the primary moved from about 12°
below the local horizontal plane to 10° above it.
[Ray afc043c](https://github.com/splativerse/ray/blob/afc043c/docs/spatial-controls.md#instant-travel-into-daylight)
now starts that first daylight frame at the requested compensation.
The same meter continues to operate during flight.

| Matched jumps at zero stops | First daylight frame | Peak over first 1.5 s | Median from 2 to 3 s |
| --- | ---: | ---: | ---: |
| Eye before | 225.9 | 229.4 | 83.3 |
| Fixed control | 65.4 | 93.9 | 78.0 |
| Eye after | 66.4 | 94.1 | 80.9 |

Values are mean central luma on an 8-bit scale. The first two columns
of images still show progressive terrain detail. The check covers
the exposure transient on a geographic cut. High orbit, occluded
lights and continuous approaches need separate observations.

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
rendered silhouettes separately. For an aerial comparison, enter
`go p3 orbit` first, then use these commands at clock zero.

```text
ray goto 1-plates-sea0.5@10,-152,550,225,-9
ray goto 1-plates-sea0.5@22.6957669,-151.4166621,600,209,-12
ray goto 1-plates-sea0.5@22.6988859,-151.9988498,416.05,147.30,-38
```

In the 128 m tiles under those cameras, Life placement revision 3 gave
69%, 66% and 3% summed crown footprint. These estimates use each root's
height and nominal plan area before crown overlap or gaps in foliage.
The six-root budget per 16 m plot can still underfill narrow crowns.
Ray keeps the sampled crowns separate at middle distance. Between measured
plots their positions are estimates. Refinement can still move groups of
trees together when the actual roots arrive.

To compare species pools, launch each seed with `--with biosphere
--no-session`, set `clock set 0` and enter the orbit command before
the camera address. Both sites are sunlit at this epoch.

| Seed | Body | Aerial camera |
| --- | --- | --- |
| 17305 | `go p2 orbit` | `ray goto 1-plates-sea0.34@37.3737611,-45.7093648,259.45,180,-14` |
| 8946 | `go p3 orbit` | `ray goto 1-plates-sea0.61@-31.4701680,71.4608504,735.04,180,-14` |

## Parallel atmospheric proof · One cloud form on two worlds

Extend [the existing cloud types](https://github.com/splativerse/bodies/issues/9).
Use **Atmos**, an independent splat prototype in development, as a
reference for the optical comparison. Record its actual
controls, coordinate and time conventions, light response and limits.
Compare extinction along a fixed path and the response to an embedded
light across levels of detail. Keep the physical column in the weather
provider and the lighting calculation in Ray. Evaluate learned compression
separately against the direct representation.

The first Atmos v1 Cloud onset export contains a 96³ extinction grid
and 1,911 Gaussians. A direct check over three sets of 9,216 parallel
rays compared piecewise constant voxels with continuous Gaussian line
integrals. Mean transmission error ranged from 1.95 to 2.54 percentage
points among rays losing over 1% of light in either model. The worst
ray differed by 62.43 points despite close agreement in total extinction.
Include local errors when reviewing shadows and gaps. These are static
field measurements. Ray performance and motion remain untested.

### Should cloud splats follow voxel blocks?

**Try overlapping, freely placed centres first at a fixed budget.**
In the Atmos preview of forced lift at 35% relative humidity, moving
608 centres off the block partition largely removed the horizontal
stripes. The fitted silhouette still lost fine wisps. This is a
candidate for a Ray comparison. The lab preview uses its own lighting
on a reconstructed grid.

![Mean direct transmission error for three cloud fields, three fits and three lighting paths](figures/atmos-fit.png)

Compare the same 96³ extinction field three ways. Keep the adaptive
block fit, fit free centres at the same count, then allow the lab's
default count. Across nine cloudy fields, the first two fits each
used 7,026 kernels and the last used 32,470. The three dry controls
returned zero kernels and full transmission. No timings in Ray follow
from this count.

| Mean absolute error in percentage points | Blocks | Equal count | Default count |
| --- | ---: | ---: | ---: |
| Front silhouette | 2.24 | 2.05 | 1.70 |
| Toward the sun | 1.36 | 1.24 | 0.99 |
| Lights inside the field | 7.10 | 4.77 | 3.49 |

**Where the mean misleads.** At equal count the distributed lamp
test improved in all nine cloudy fields. Sunward transmission improved
in only three, all marine layers. The worst front ray differed by
99.8 percentage points. Test moving gaps, shadow edges and an embedded
light before adopting this representation. A single light near the
centre can be surrounded by nearly opaque material in every direction.

#### Repeat the comparison

Use Atmos v1 recipes `lift-35`, `cloud-onset`, `marine-layer` and
`dry-boundary` with seeds 1729, 101 and 509. Export adaptive blocks,
free centres at matched count and free centres at default count for
each field. Pass each group to [the chord test](../../tests/atmos_chords.py)
with NumPy and SciPy. A single ZIP also works. The default `lift-35`
example for seed 1729 used 2,755 kernels and gave **5.31 points** of
distributed lamp error.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/atmos_chords.py "$ATMOS_ROOT/examples/lift-35.zip"
```

The reference integrates every voxel crossed by each segment. The
comparison integrates the continuous full covariance mixture with no
tail cutoff. Both use metres and retain the source voxel. Compare the
fraction of direct light reaching the endpoint, before scattering.
The test checks segment reversal, splitting and numerical integration.
The front and solar screens each use 48 × 48 samples across the projected
box. For interior light, select 48 evenly spaced entries from the list
of occupied voxels in XYZ order. Trace 48 directions from each centre
over the shortest voxel edge length. Two extra probes start near the
middle and travel one or eight such lengths. All outputs are fractions.
These static water cloud tests leave transport, spectral scattering
and deep atmosphere behavior open.

### How far should a cloud splat reach?

The Atmos systems v1 convective complex supplies 10,830 Gaussians at
570 sites. For this packet the full mixture itself serves as the reference.
At minute 30 of seed 1729, trace 64 × 64 rays from the flat datum in
each of three directions. Keep the density inside each ellipsoid fixed
while dropping its tails. Measure the change in **transmitted light**.

| Cutoff | Paths changing by more than one percentage point out of 12,288 | Largest change |
| --- | ---: | ---: |
| 3σ | 1,046 | 61.44 percentage points |
| 4σ | 32 | 2.16 percentage points |
| 5σ | 0 | 0.038 percentage points |

The worst ray pointed east at 42°. Transmission rose from 33.96% to
95.40% at 3σ. Test 5σ as a comparison when tuning culling. A 9.375 km
sample spacing can miss narrower gaps. For lights inside the layer, stop
at the emitter. Vertical rays to a plane 6 km above the datum transmitted
89.54% on average, versus 79.29% for rays continuing to infinity.
These measurements exclude scattering and cover a single static snapshot.

Reproduce with [the optional optical test](../../tests/atmos_transmission.py),
NumPy, SciPy and the independent Atmos export. The measured archive has
SHA-256 `0839b0fef4effe0923db8290cf8a0a9576a4c072fc8ca43fd1a2ee87e4990158`.
The script checks nine finite segments against numerical integration.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/atmos_transmission.py "$ATMOS_ROOT/examples/convective-complex.zip"
```

### Can a learned update replace four cloud fitting passes?

![Direct transmission through the same Atmos field with the largest learned error circled.](figures/cloud-fit.png)

The highlighted path transmits 93% of incident light through the voxel
field. The learned fit transmits 44%. This is its largest error on this
view of seed 509. The view alone makes that miss easy to overlook.

The [offline comparison](../../tests/volume_study/README.md) held out
a marine layer at two seeds and a dry control. It measured 21,312 cloudy
and 6,480 clear paths per method. Errors below are mean absolute
differences in transmitted light, in percentage points.

| Probe | Two passes | Two plus prediction | Six passes |
| --- | ---: | ---: | ---: |
| Front view | 1.895 | 1.909 | 1.769 |
| Toward the sun | 1.340 | 1.297 | 1.192 |
| 48 distributed lamps | 0.476 | 0.427 | 0.360 |
| Moving sun | 1.345 | 1.359 | 1.252 |
| Moving embedded lamp | 4.662 | 3.751 | 3.073 |

**Defer the learned update.** The 280 fitted coefficients helped the
moving lamp relative to stopping early. Six direct passes still led
on every probe group. The shorter fits both took about 35–41 ms
on one CPU thread, versus 97–111 ms for six passes in the repeated
test. All stored the same 995 or 1,075 kernels per cloudy field.
These measurements cover direct attenuation in a static field.
Scattered radiance, evolving weather and Ray frame time remain open.

### Compare a terrestrial layer with a deep envelope

Start with a sheet or plume that Ray already draws. Use it for a
water-bearing atmosphere above land and for a layer in a deep envelope.
Change the material, altitude, optical depth and motion through data.
Use an envelope observation to decide whether a new shape is needed.

![334/p3 at zero and 87,879.176 seconds. The visible bands are faint at both times.](figures/gas-orbit.jpg)

The [orbit check](../../programs/README.md#inspect-a-gas-envelope)
passed all 18 checks at 334/p3, including a comparison of the live
`site p3 column` reply and the independent provider sample at both epochs.
Navigator retained seven global envelope observations separately from
the pressure column. The bulk radius was 58,070,900 m. The provider
drew an RMS eddy speed of 93.2287 m/s and estimated a jet spacing of
65,019,600 m. These estimates cannot supply local weather.

Both orbit recordings matched 43 distinct frames each to GPU timings.
The faint bands changed orientation. Ray received the same decoded
map at both times. Both samples report unknown
column pressure, radius, gravity and mass. The visible radius in this
image is a proxy. There is no measurement of the height of a cloud deck.

#### Exposure between the two orbit recordings

![Held frame, first changed sample, four samples later and the final hold. The upper row flashes at replacement. The lower row retains the metered exposure.](figures/orbit-exposure.jpg)

The two settled clips missed a flash during the direct change from zero
to 87,879.176 s. In the [full display recording](../../programs/README.md#inspect-a-gas-envelope),
a 60 × 60 patch on the lit side peaked at 236.54 before settling near
139.21. With Navigator a779766 and Ray 6b044017 the same patch peaked
at 141.21 and settled near 141.02. These are 8-bit measurements at
six samples per second. Shorter transients may go unseen.

Navigator sends the sampled pose and lens with the new orbital scene.
Ray can reuse the previous metered gain once, on the first frame,
when the same decoded map turns under matching lighting and camera
settings. Normal adaptation resumes on the next frame. Fixed exposure,
changed targets, changed rings, relief, moving layers and fresh devices bypass
this direct handoff. Cold startup still has no exposure history.

#### Pressure and radius

The [pressure reference](https://github.com/splativerse/bodies/blob/main/sample/README.md#atmospheric-pressure-reference)
allows a stated pressure and radius together. A scenario on 278/p7
with 100,000 Pa at 64,000 km from the centre yields 284.73 m/s²
and 351.21 kg/m² above that level. Halving the pressure halves
the column mass. The estimate assumes a thin hydrostatic layer
at constant gravity. A [bounded scenario](../../programs/README.md#inspect-a-gas-envelope)
also supplied 240 to 250 K and a water vapour mole fraction between
0 and 0.002. The graph returned 0 to 200 Pa partial pressure at that
level, then 0 to 100 Pa with half the reference pressure. The original
intervals survived a saved catalogue replay. The [ice equilibrium check](https://github.com/splativerse/bodies/blob/main/sample/README.md#ice-saturation-at-one-reference-level)
compares the independent bounds with the pure ice Ih sublimation
pressure. At 100,000 Pa the inferred ratio spans 0 to 7.33. A lower mole
fraction of 0.001 instead of zero raises the lower ratio to 1.32.
This single level cannot establish particle phase, opacity or wind.

#### How far would a parcel have to rise?

[Two controlled ascents](../../tests/ice_lift.py) use the same
[weather calculation](https://github.com/splativerse/bodies/blob/main/sample/README.md#dry-ascent).
Both start at 240–250 K with a dry exponent of 0.28. The first uses
a stated pressure on a giant. The second uses the initial ground
pressure on a body with seas. Gas properties and water bounds are
scenario inputs in both. The vertical axis shows the midpoint of each
height interval. At each pressure the coloured segment spans the
permitted saturation ratios.

![Pressure halves over nine samples. The first interval entirely above ice saturation occurs near 2.1 km on the giant and 4.2 km on the surface world.](figures/ice-lift.png)

On 5775/p5 the first sampled interval wholly above equilibrium spans
2,037–2,122 m of rise. On 276/p1 it spans 4,152–4,325 m. These heights
describe sampled pressure levels, not measured cloud bases. The parcel
retains all its vapour, so values beyond saturation show how far that
assumption can take the estimate.

#### Where does the dry gas mass come from?

At 36,000 s the initial ground mixture on 276/p1 gives 28.0164 g/mol.
[Inspecting the same pressure reference](../../programs/README.md#inspect-a-generated-dry-mixture)
shows the source and validity in Navigator and the terminal. Both
ascent and retained ice read one observation. The comparison used
240–250 K, a water mole fraction of 0.001–0.002 and dry exponent 0.28.

| Input | Rise at half pressure | Two retained ice estimates |
| --- | --- | --- |
| Derived 28.0164 g/mol | 4,149.25–4,322.13 m | 0.73318 and 18.00689 g/m² |
| Stated 28.0164 g/mol | 4,149.25–4,322.13 m | 0.73318 and 18.00689 g/m² |
| Stated 28 g/mol | 4,151.68–4,324.66 m | 0.73361 and 18.01743 g/m² |

All nine levels and both ice histories matched exactly at equal mass.
At 28 g/mol each nonzero rise and both inventories changed. Saturation
at fixed pressure was unchanged. A hydrogen label on 5775/p5 leaves
the mass unknown even with pressure and radius supplied. Supplying
2.3 g/mol restored ascent. A vacuum makes the observation inapplicable.

![Ocean descent with the generated dry carrier, from orbit through the cloud and below it](figures/parcel-derived.jpg)
![Same five times after setting the dry gas molar mass explicitly](figures/parcel-equal.jpg)

The top row uses the generated mass. The bottom row repeats the flight
with an equal explicit input. The oblique streaks remain visible in both.

Two recorded ocean descents at epoch zero used the wetter deck
scenario (0.003–0.006 water mole fraction) and the two equal masses.
Ray received identical optical inputs. Both measured 15.92% centre
transmission against a 16.47% prediction. Inspection preserved the
scene, camera and clock. All 1,001 distinct recorded frames matched
GPU timings. The water bounds, temperatures, exponent, extinction and
wind remain explicit in this comparison.

#### How fast does the whole layer drift?

Use `./splat journey deck --wind-source ascent` for a pair of descents
with wind estimated from the host's rotation and the height of the ice.
In this model a parcel starts at rest relative to the pressure reference
and rises without external torque at fixed latitude. It falls behind the
rotating body. The speed quoted here is the equatorial equivalent.

![Ringed giant and ocean world from orbit, under the deck, looking down in shadow and with the extra layer removed](figures/ascent-wind.jpg)

The top row shows 5775/p5 and the bottom row 276/p1. From left to right
the views show the orbital approach, the horizon under the cloud and two
views looking straight down from below it. Compare the last two columns
at fixed exposure. The last column removes only the added ice. The giant
has no solid surface.

| World | Rise to ice centroid | Westward speed | Predicted transmission | Measured |
|---|---:|---:|---:|---:|
| 5775/p5 | 3,238 m | 0.496 m/s | 7.00% | 7.05% |
| 276/p1 | 3,860 m | 0.852 m/s | 70.62% | 72.54% |

The descents hold the clock at zero to isolate the optical effect.
For [a seasonal replay](../../programs/README.md#estimate-wind-from-ascent),
704/p2 supplied 24 steps with ice. Weighting by mass over the supported
area gave a mean rise of 5,183 m and a westward speed of 0.973 m/s.
Changing the clock from 36,000 to 12,957,624 s changed the map while
keeping the angular rate fixed. Rewinding restored the map digest,
phase and depth at 80°N, 0°. The equator still reported unsupported
supply. Below the northern deck the measured transmission was 60.43%
against 60.21% predicted.

These checks establish agreement between the graph and the renderer.
The optional estimate omits horizontal circulation and drag. It cannot
predict prevailing winds or supply missing ice or extinction.

#### How does the gas change ascent?

At half the starting pressure, a parcel on the carbon-dioxide-rich
231/p2 stays about 6 K warmer than the same starting parcel on
nitrogen-rich 276/p1. Bodies uses the initial dry mixture to estimate
the exponent *k* in the dry temperature ratio *(p/p₀)ᵏ*. The model
uses fixed heat capacities near 250 K. It excludes seasonal changes
to the gas mixture. The [four comparisons](../../tests/ice_lift.py)
hold the initial temperature at 240–250 K and the water mole fraction
at 0.001–0.002.

| World | Dry exponent | Temperature at half pressure |
| --- | ---: | ---: |
| 276/p1 | 0.285397 | 196.92–205.13 K |
| 231/p2 | 0.239544 | 203.28–211.75 K |
| 47/p7 | 0.280528 | 197.59–205.82 K |
| 65/p8.m7 | 0.284442 | 197.05–205.26 K |

On every world, supplying the mass alone left the exponent unknown.
Restating both readings at full precision reproduced the nine levels
and both retained ice estimates. Changing only the exponent to 0.28
changed the result. Airless ground has no applicable dry ascent.

![Paired oblique, inside, horizon and underside views from the two ocean descents](figures/parcel-carrier.jpg)

The [carrier journey](../../programs/README.md#inspect-a-generated-dry-mixture)
uses the wetter 276/p1 crossing above. The upper row derives both
gas readings. The lower row supplies them explicitly. Water, initial
temperature, extinction and wind are still controlled. The views
share the same ice histories, optical maps and local depth.
Transmission at the centre was 93.15% on both passes against 95.64%
predicted. Compare only within each pair. The earlier 0.28 control
gave 15.92% transmission. The fine texture has the same pixels but
its period scales with slab width. It now repeats 1,400 times around
the equator instead of 1,440. This shifts the gaps along the light
path, so the difference cannot isolate the effect of ice mass.
The supplied parcel stays fixed during each flight. Varying the
parcel continuously would require a stable spatial reference.

All 996 distinct frames matched their GPU timings. At seven matched
camera holds the largest mean absolute channel difference was 0.065
of 255 in the captures and 0.72 in the decoded movies. Streaks
remain visible under the cloud in both runs.

#### Can generated climate supply the parcel?

On some rotating worlds, yes. We queried 19 latitude bands on four
unmodified worlds with [the same terminal commands](../../programs/README.md#inspect-a-gas-envelope).
Each cell below represents one of 24 steps in a model year beginning
at northern spring. Colour measures retained ice on a logarithmic
scale. Grey marks cases outside the model's range.

![Seasonal ice on four worlds. The estimate is supported near the poles on 704/p2, in narrow seasonal bands on 276/p1 and across the equator on 663/p9 and 528/p15.](figures/seasonal-ice.png)

Of 1,824 cases, 734 supported the calculation. At 70° north on 276/p1,
the largest supported trial retained 68 g/m² out of 106 g/m² of
available water. Nine steps exceeded the dilute vapour limit and nine
encountered carbon dioxide frost. Treating the gaps as dry would give
a misleading picture of which latitudes and seasons support clouds.

The [seasonal solver](https://github.com/splativerse/bodies/blob/main/climate/README.md#seasonal-supply-for-an-ice-parcel)
pairs temperature with vapour pressure before monthly averaging. It
assumes 80% humidity over hypothetical sea-level land. The parcel
rises to half pressure and retains all ice. The available water bounds
the supply under those assumptions. Particle formation, rainout and
optical depth remain unresolved. These trials never activate a
visible layer.

On 276/p1 the climate pressure is 1,448.76 Pa. The initial reference
is 1,407.19 Pa. Mixing the two would change the vapour fraction.
The [survey](../../tests/seasonal_ice.py) checks that changing longitude
and session time preserves the climate trial. A groundless giant and
an airless world have no applicable land parcel. The uncertain methane
case stays unknown.

#### When does the model predict the most ice?

![Clock-aligned and original ice estimates on two worlds. On 276/p1 the highest supported estimate shifts from step 2 to 13. Orange crosses mark unsupported steps.](figures/epoch-ice.png)

The [orbital replay](https://github.com/splativerse/bodies/blob/main/climate/README.md#ice-at-a-simulation-time)
aligns northern spring with the sky and converts annual mean light to
irradiance at the semimajor axis before varying distance. We changed
both together. The original climate year remains available for comparison.

On **276/p1 at 70° north**, six of 24 steps support each calculation.
The window changes. Step 3 becomes available and step 12 drops out.
The highest supported ice estimate moves from step 2 at 68 g/m² to
step 13 at 201 g/m². At session time zero, step 6 exceeds the vapour
limit. A peak from another season would give an answer where we have none.

On **704/p2 at 80° north**, all 24 steps work. The peak moves from
348 g/m² at step 9 to 331 g/m² at step 10. Steps here start at 1.
The [replay test](../../tests/epoch_ice.py) checks the seasonal phase
against exported orbital vectors, solar declination against the sampled
star direction and recovery after rewind. These are coarse sea-level
ascent trials. The visual cloud layers still require supplied optical data.

#### Which latitudes can supply ice now?

At 36,000 seconds, the [seasonal survey](../../tests/seasonal_ice.py)
sampled 19 latitudes per world, from −90° to +90° in 10° steps.
The table uses the current `bodies.column-epoch-ice` observation at each
point. Annual peak ice would put clouds in the wrong season.

| World | Positive estimates | Supported latitudes | Above 1% water vapour | Carbon dioxide frost |
| --- | ---: | --- | ---: | ---: |
| 276/p1 | 4 | −60° to −30° | 12 | 3 |
| 528/p15 | 7 | 0° to 60° | 0 | 12 |
| 663/p9 | 6 | −90° to −80° and 60° to 90° | 13 | 0 |
| 704/p2 | 12 | −90° to −40° and 40° to 90° | 7 | 0 |

These 29 positive samples and 47 unsupported samples describe the
limits of the sea-level land model. The sample counts are unweighted.
They cannot estimate global cloud cover. None of these samples gave a
supported zero. The separate 70° probes gave an unknown result on
685713/p2 and an inapplicable result on 10/p9 and 5775/p5. Knowing an
initial dry mixture on 685713/p2 did not establish a seasonal water
source. No survey activated an optical layer.

#### Regional ice across a season

![The largest estimated mass on 704/p2 moves from 40° north to 40° south. The seven tropical samples are outside the dry lift model on both dates.](figures/regional-ice.svg)

Run `site p2 column zones` in system 704. This [regional query](https://github.com/splativerse/bodies/blob/51417e4/sample/README.md#all-climate-latitudes-at-one-time)
uses one climate solution for all 19 latitudes. The planet and simulation
clock determine the result. The observer can move without selecting a
new source. The zones command requests the field explicitly. A body that selects
regional ice also requests it when resolving the optical layer.

The same 12 latitudes support estimates at both times. The peak shifts
from 10.90 kg/m² at 40° N to 11.75 kg/m² at 40° S. Reading just the count
would miss that change. Rewinding restores the full first result.

[Compare the reports](../../tests/regional_ice.py) against individual
directions. The 76 rows above and the 19 rows at the later time matched
including every refusal. The test also starts a new process, checks
three absent fields and keeps a supplied dry parcel separate from the
regional estimate. The [provider test](https://github.com/splativerse/bodies/blob/51417e4/climate/parcel_test.cpp)
places a known zero beside a refused trial. A second test crosses both
poles. The same solver supplies both paths, so agreement tests the
wiring and seasonal alignment. The model still assumes low land and
80% relative humidity throughout.

| 704/p2 at 36,000 s | Median elapsed | Reply bytes |
| --- | ---: | ---: |
| Ordinary undirected reference | 4.34 ms | 16,672 |
| Regional query | 27.85 ms | 19,782 |
| Directed query at 70° N | 28.20 ms | 20,336 |
| 19 directed queries | 528.31 ms | 361,113 |

These are local medians of seven runs after warmup with a prepared
world. Each query starts a sampler process and serializes the full
reply. Use the field on demand. A renderer would need to reuse supply
within a climate step and update sky orientation separately.

#### Regional clouds in Ray

![Ray views over the pole and toward the light on 704/p2. The transparent control is at left, a narrow ring at 80° north in the middle, and the broader regional layer at right.](figures/regional-layer.jpg)

The [three flights](../../programs/README.md#render-regional-ice)
follow the same camera path on 704/p2 at 36,000 s. The first keeps
the ice but sets its extinction to zero. The middle takes one trial
at 80° N. The right uses all supported latitudes. Both visible layers
use 0.25 m²/kg and all three use a stated east wind of 25 m/s.
Across 69–72° N the narrow band changed the mean absolute channel value
by 0.003 out of 255 relative to the control. The regional layer changed
it by 55.52. The equator still reports why the source is unsupported.

Each trial represents the area to halfway between its neighbours,
clipped at each pole. The area depends on the difference of the sines
of the latitude limits. In this model, area measures where we can
estimate a supply. It says nothing about the fraction of sky obscured.

| World at 36,000 s | Supported trials out of 19 | Supported area | Mean ice on that area, kg/m² |
| --- | ---: | ---: | ---: |
| 276/p1 | 4 | 24.18% | 0.05646 |
| 528/p15 | 7 | 49.67% | 0.00400 |
| 663/p9 | 6 | 10.75% | 0.12514 |
| 704/p2 | 12 | 42.64% | 3.71282 |

[Bodies](https://github.com/splativerse/bodies/blob/958475f/modules/weather/regional.h)
distributes the budget over a continuous pattern. An unsupported or
dry neighbour receives no mass. Navigator [reports the local
status](https://github.com/splativerse/navigator/blob/7248ba7/line/README.md).
Ray receives one optical layer. Its height and thickness approximate
the distribution of ice across the supported area. Local variations
in height are lost. Filtering can soften an edge at a distance.

![The same sunward view at three encoding stages. Radial streaks at left, stepped boundaries in the middle and a smooth field at right.](figures/regional-precision.jpg)

The first 8-bit encoding carried rounding error across each row.
It produced spokes. Changing how we rounded the same field exposed
contours. Both passed the numerical flight checks. The third view uses
[16-bit scalar depth](https://github.com/splativerse/ray/blob/ce80cb0e/docs/scene-format.md)
through filtering. A 1024 × 512 map with mip levels occupies about
1.33 MiB at this precision, compared with 0.33 MiB in BC4. The other
layers retain their original encoding. A reader without the required
capability omits the new layer and reports the limitation.

The [flight check](../../tests/region_flight.py) compared the coarse
map against a graph probe at 80° N. Below the layer at 60° N,
measured light transmission was 54.94% against 55.84% predicted.
At 12,957,624 s mean ice rose to 3.97227 kg/m² and the centroid moved
from 5,178 m to 5,220 m. Rewind restored the map, phase and reading.
The held image differed by a mean absolute 0.031 per 8-bit channel.

| Flight at 800 × 600 | Paired frames | GPU median / p95, ms | Recorded interval p95 / max, ms |
| --- | ---: | ---: | ---: |
| Transparent | 179 | 0.286 / 0.295 | 16.80 / 17.06 |
| One band | 179 | 0.433 / 0.448 | 16.84 / 17.15 |
| Regional | 180 | 0.435 / 0.451 | 16.88 / 23.03 |

These are fixed-exposure recordings on one Radeon RX 7900 XTX.
The intervals exclude physical presentation. The 27 checks covered
the globe view. The model still assumes moist low land. It requires
explicit selection, wind and extinction. Updating the clock by command
rebuilds the field. [Live playback](#ice-during-live-playback) now
updates the focused layer at confirmed clock samples. Seven warm sampler
launches took a median 122.83 ms including serialization with a prepared
catalogue. Recomputing that work every frame would be too expensive.

#### Crossing a climate step

On 704/p2 the graph changed from step 9 to 10 (zero based) between
343,707 and 343,708 seconds. The [boundary replay](../../tests/season_step.py)
held the camera in space and the column at 80° N, 47.28° W on the
rotating body. Local ice fell from 0.33060 to 0.31476 kg/m². The coarse
mask changed while fine detail and the underlying globe stayed the same.
Wind advanced 0.000006406 radians in each forward second and reversed on
rewind. The equator remained unsupported.

| Comparison of 800 × 600 holds | Mean absolute RGB change on a 0–255 scale |
| --- | ---: |
| Previous second within the same step | 0.015 |
| Forward across the boundary | 0.945 |
| Backward across the boundary | 0.935 |
| Original against rewind at the same second | 0.010 |
| Change pressure to 0.45 bar | 23.009 |

The difference is subtle in the holds. Changing pressure also changes
the base picture, so that row cannot isolate ice. Undo restored the
original graph observations. All 15 checks passed. These are explicit
scene updates. They establish a baseline for testing continuity and
reuse during playback. The 122.83 ms launch cost above measures a
different operation from the full command and scene replacement.

#### Can one climate zone supply a visible layer?

![Three views over the pole of 704/p2. A smooth ring becomes a broken band with squared edges, then a softer arc with openings.](figures/zonal-ice.jpg)

These are three Ray renders of the same 80° north parcel at clock zero.
The first mask traced the limits of the latitude zone. In the middle,
a wandering ridge opened gaps but only 14 rows sampled the band. On
the right, about 57 rows span the same 10°. Some radial streaks and the
artificial latitude limits remain visible.

The planetary climate supplies retained mass, height and spread. Choose
the zone, wind and extinction explicitly. The graph keeps this source
fixed while the observer probes different locations. Ray consumes the
same optical layer as a supplied gas column. The coarse mask conserves
the requested mean depth after quantisation and filtering across all 19
[test zones](https://github.com/splativerse/bodies/blob/main/modules/weather/sheet_test.cpp).

| 704/p2 at 80° N | Retained kg/m² | Mean depth over the zone | Peak depth |
| --- | ---: | ---: | ---: |
| Step 10, clock zero | 0.33060 | 0.66119 | 7.236 |
| Step 22, 12,957,624 seconds | 0.07833 | 0.15665 | 1.714 |
| Return to step 10 | 0.33060 | 0.66119 | 7.236 |

[Replay the comparison](../../programs/README.md#render-a-seasonal-ice-band).
With extinction of 2 m²/kg and east wind of 25 m/s, [the flight](../../tests/zonal_flight.py)
compared the same globe, lighting and fixed camera exposure against zero
extinction. The mean absolute difference per channel on a 0–255 scale was
56.65 over 76–84° north and 0.015 over 69–72° on the lit half of the
polar image. Probes at 70° and 88° read zero. The [clock test](../../tests/zonal_ice.py)
keeps the unsupported 70° north step on 276/p1 unavailable.

This tests the path from a climate estimate to orbital optics. The
horizontal pattern is illustrative. We still need evidence for uplift,
particle size, coverage and loss. The source updates on paused resolution.
There is no continuous seasonal evolution or handoff to terrain clouds.

#### Does changing the season move the cloud pattern?

![One second across a seasonal step. The earlier calculation shifts the cloud texture and changes its repetition count. The revised maps retain the same features.](figures/seasonal-drift.png)

A layer can change altitude in one step. The original calculation used
its **current** radius to convert the wind into an angular rate over
**all elapsed time**. This accumulated an artificial longitude change
with the age of the simulation. Detail also jumped whenever the updated
thickness changed the number of times the texture repeated.

The seasonal model now measures wind at the bulk equator and sets
the detail period from the mean angular thickness of resolved slabs in
that orbital year. Actual layer height, thickness and opacity still
respond to the current step. Explicitly supplied parcels retain their
original radius convention.

The figure samples exported textures over 76–84° north, holding peak
depth out of the comparison. Between seconds 2,595,107,913 and
2,595,107,914, the old pattern shifted by 0.119 rad and changed from
126 to 128 repeats. The new pattern retains 128 repeats. The [provider
test](https://github.com/splativerse/bodies/blob/main/looks/sheet_test.py)
also runs this boundary 100 orbits before the origin and rewinds.

In a separate [Ray replay](../../tests/zonal_flight.py) we held the
camera fixed from second 2,591,868,507 to 2,591,868,508. The original
pattern shifted by 0.04135 rad. The corrected shift was 0.000006406 rad,
one second of wind. Mean absolute change per RGB channel fell from
7.86 to 0.25 on a 0–255 scale. The replay allows a mean below 2 and
fewer than 1% of pixels changing by more than 16 in any channel on this
view. The 24-step update of ice mass is still discrete.

#### What changes when ice stays in the column?

Run [the layers journey](../../programs/README.md#watch-a-suspended-ice-layer).
The left column shows the existing maps with zero added extinction.
The right column adds a separately illuminated ice layer at fixed
camera settings. The ringed giant is above the world with ground.

![Two paired globe renders. Drifting pale bands cross the giant and the ocean world retains visible gaps in the added ice.](figures/ice-layers.jpg)

| Host | Retained ice in two trials, kg/m² | Stated extinction, m²/kg | Peak vertical optical depth |
| --- | ---: | ---: | ---: |
| 5775/p5 | 0.07468, 0.36301 | 6 | 1.140 |
| 276/p1 | 0.000734, 0.01802 | 200 | 0.545 |

Bodies [estimates ice mass](https://github.com/splativerse/bodies/blob/main/sample/README.md#suspended-ice-and-optical-depth)
and distributes the lower estimate over a sphere. Ray reads a scalar
texture and applies drift, extinction and single scattering. At 800 × 600
the mean absolute channel change in the central 300 × 300 pixels was
53.88 and 63.40 on a 0–255 scale. After a day and rewind, differences
from the first layered views fell to 0.17 and 0.22. All 234 recorded
frames matched GPU timings on one AMD system.

Both cases use stated inputs including a 150 m/s equatorial flow.
The bright caps still obscure detail. The pattern rotates rigidly over
the existing maps. These trials do not establish natural cloud abundance.

#### Does particle size change the view?

[Run the particle journey](../../programs/README.md#compare-particle-sizes).
Each row starts with the existing picture and no extra suspended ice.
The next two images retain half the supplied ice and divide it among
one million and eight million particles per square metre respectively.

![Three views apiece of a ringed giant above and an ocean world below. A bright belt appears and thickens, covering more of the ocean in the last view.](figures/ice-particles.jpg)

| Host | Ice before loss, kg/m² | Radius, µm | Mean vertical optical depth | Mean channel change from subdivision |
| --- | ---: | ---: | ---: | ---: |
| 5775/p5 | 0.07468 | 213.4 → 106.7 | 0.286 → 0.572 | 8.25 |
| 276/p1 | 0.01313 | 119.6 → 59.8 | 0.090 → 0.180 | 18.13 |

Halving the radius doubled optical depth with the same map, lighting
and exposure. On the giant much of the bright cap already hid the
underlying surface detail. The ocean world showed the larger difference.
Its water fractions here were 0.003–0.006, higher than in the preceding
prescribed-extinction trial. Compare within each row.

We measured mean absolute channel changes on a 0–255 scale in the
central 300 × 300 pixels. After advancing one day and rewinding, the
differences from the matching smaller-particle images were 0.17 and
0.18. Both 25 fps clips matched 117 distinct Ray frames each. GPU time
at the 95th percentile was 0.64 and 0.61 ms on this AMD system at
800 × 600. These measurements cover the globe views only.

The [Bodies model](https://github.com/splativerse/bodies/blob/main/sample/README.md#suspended-ice-and-optical-depth)
assumes equal water ice spheres and geometric extinction. Retention and
particle counts are explicit experimental inputs. The test demonstrates
the optical response. Predicting those inputs and connecting this field
to the local terrain cloud path remain open.

#### Can the observer pass through the ice?

Run [the deck journey](../../programs/README.md#fly-through-a-cloud-deck).
The original flight used a uniform layer. This remains the fallback
for engines without radial profiles. When ice occupies several pressure
samples, Bodies estimates the fallback width from the variance in
height weighted by ice mass. It clips the
width to keep both edges within the ascent. With just one occupied
sample the spread is unresolved and the sheet stays thin. The second
flight increases the p1 water fractions to 0.003 and 0.006 and uses
20 m²/kg extinction to exercise a resolved layer there.

![Ray looking across the top, down from the middle and up from below. The giant is on top, the ocean world below.](figures/ice-deck.jpg)

| Host | Full width | Expected direct transmission | Measured in Ray |
| --- | ---: | ---: | ---: |
| 5775/p5 | 1,619 m | 57.6% | 57.7% |
| 276/p1 | 948 m | 14.4% | 14.1% |

For each shadow, eight directional queries sample the path from
the reference sphere to the light. The check compares their integrated
extinction with the central pixels in two fixed-exposure views. Each
comparison covers one illuminated direction. Both flights stay above
the reference sphere, including on the groundless host.

Ray clips each viewing ray to the layer and integrates extinction
and single scattering through the part in front of the eye. A second
repeating mask adds structure up close. Vertical streaks are still
visible near gaps. The horizontal pattern repeats at each height.
The control leaves a black sky in gaps. A [separate haze trial](#can-haze-exist-without-a-cloud) adds scattered light. Evolving
circulation, shared shadows with rings and a matching local terrain
volume remain open.

#### Does extra sampling remove the streaks?

Two experimental builds replayed the same poses, light and mask as the
deck journey. Each row below shows the ordinary renderer on the left,
denser integration in the middle and a different vertical distribution
on the right. The top row looks across 5775/p5. The bottom row looks up
through an opening on 276/p1.

![Streaks remain in the middle column. The right column breaks up their edges but introduces horizontal bands.](figures/ice-profile.jpg)

| Trial | View steps | Outward light steps per scattering sample | GPU p95 in ms, giant / ocean | Transmission, giant / ocean |
| --- | ---: | ---: | ---: | ---: |
| Main | 4 | 1 | 0.55 / 0.53 | 57.7% / 14.1% |
| Denser integration | 24 | 4 | 2.04 / 2.01 | 57.6% / 14.1% |
| Tapered profile | 8 | 2 | 0.99 / 0.99 | 63.2% / 14.4% |

Timings cover the whole frame on AMD at 800 × 600, one descent per
case. Each trial paired every recorded frame with telemetry. The three
pairs of movies contained 998, 996 and 996 frames respectively. Ground
shadows used eight light steps throughout. Across 12 fixed views the
first two builds differed by 1.95 RMS luma levels on a 0–255 display
scale. Denser integration left the main vertical streaks in place.

The third trial redistributed each resolved column's extinction inside
the layer. For detail value `d` and a second sample `q` shifted by
(0.37, 0.71) tile periods, set `s = 0.5 (1 − d)`. Measured from the top,
the interval begins at `0.04 + s q` and spans `0.92 − s` of the layer.
Within that interval the fraction of extinction above relative depth
`t` is `3t² − 2t³`. Each step takes the difference at the endpoints.
This illustrative shape conserves the vertical integral. It changes
the path through neighboring columns when the light comes in at an angle.

An independent integration using the original uncompressed tile and
eight provider directions predicted 64.0% transmission on the giant
and 14.6% on the ocean world for that shape. Increasing to 8,192 points,
with the slow field interpolated between the eight probes, gave 64.7%
and 14.5%. These are estimates for one bearing per world. Filtering,
compression and the finite camera patch can affect the comparison.

**Decision.** Keep both trials offline. The new shape introduces bands
and has no measured vertical source. A future provider should declare
the profile so an independent graph query can predict the same shadow.
Evaluate any learned representation against oblique light paths,
openings and moving views as well as total column depth.

#### What is inside the cloud deck?

![Ice mass fraction at nine pressure samples on each descent. Positive samples extend below the uniform fallback on both worlds.](figures/ice-profile.png)

The [two recorded descents](../../programs/README.md#fly-through-a-cloud-deck)
supply the same pressure profiles as before. Bodies now retains all
nine pressure samples after adjusting temperature and ice together.
For the parcel with less suspended ice, 5775/p5 has five positive
samples and 276/p1 has three. Their mass-weighted centres are
3,238.4 and 3,859.8 m above the respective pressure references.
The uniform slabs are 1,618.8 and 947.8 m thick after clipping to
keep them within the surveyed column. The samples give no evidence
of the extent above the last level.

Bodies now integrates the lower stock case over four equal height
intervals. The first interval starts at the last clear sample before
the first occupied level, or at the bottom for an icy start. The
last interval ends at the highest sample. Each carries a fraction
of the vertical optical depth, from the ice mass integrated against
pressure drop. The layer must clear the bulk sphere. Where a clear base
is followed immediately by ice, [solve for saturation inside the first
step](#how-fast-does-the-upper-layer-fall-behind).

Ray receives the interval and fractions through `sheet-profile`.
For each segment of a ray to the eye or light, it intersects the
internal spherical boundaries and weights the distance in each
quarter. A grazing ray can miss most of the ice. Horizontal maps,
tile spacing and wind phase stay fixed in the comparison.

![Mean transmission errors looking down from inside the layer. The largest improvement came within four degrees of horizontal.](figures/deck-transmission.png)

[The independent comparison](../../tests/deck_profile.py) uses linear
interpolation of pressure and ice mass fraction between samples.
It holds the horizontal depth at the observer's measured value.
Across 1,254 viewing samples per world, mean absolute direct transmission
error fell from 1.28 to 0.42 percentage points on 5775/p5 and from
1.61 to 0.36 on 276/p1. Errors rose by more than 0.01 percentage
points at 201 and 155 samples respectively. The two sweeps share
32 horizontal rays. Going from 128 to 512 subdivisions per pressure
interval changed the reference by at most 0.0031 percentage points
across both optical depth settings. This tests the approximation to
the sampled column. It cannot validate the atmospheric physics or
predict a shaded pixel in a moving field.

![Across the giant and under the ocean world's clouds. From left to right, uniform, profiled and profiled with denser sampling.](figures/deck-radial.jpg)

We held 14 camera poses fixed across three builds. The left column
uses the uniform fallback. The middle and right both integrate the
profile, with four and twelve view samples per half chord. All use
eight light samples for the surface shadow.

| Host | Profile width | Predicted shadow transmission | Measured | GPU p95 in ms, uniform / profile / denser |
| --- | ---: | ---: | ---: | ---: |
| 5775/p5 | 2,437 m | 55.9% | 55.1% | 0.55 / 0.57 / 0.81 |
| 276/p1 | 1,533 m | 16.5% | 15.9% | 0.54 / 0.55 / 0.81 |

**Decision.** Use the profile when supported and retain four view
samples. The two profiled builds gave the same measured shadows at
both probes. Extra samples left streaks visible on both worlds.
These timings cover whole frames during one descent per configuration
on a Radeon RX 7900 XTX at 800 × 600. The 999, 996 and 1,000 recorded
frames respectively all matched camera and GPU samples. The vertical
shares apply across the entire sheet. This comparison held the
wind fixed across all four heights.

#### What changes when the upper wind differs?

![From left to right, one wind and two winds. The top row shows the ringed giant. The lower row shows the ocean world. Openings shrink as the upper and lower clouds drift apart.](figures/deck-shear.jpg)

The [shear journey](../../programs/README.md#compare-winds-at-two-heights)
keeps the mask, detail, ice supply, optical fractions, camera and exposure
fixed within each pair. Both lower layers move east at 150 m/s. On the
left the upper half follows. On the right the giant's upper half stays
still in the body frame and the ocean world's moves west. Look for the
opening over the lower right of the ocean world. Cloud moves across it
at a different rate from the dark feature below.

| Host and epoch | Upper wind | Mean image change | After rewind | Predicted light through deck | Measured |
| --- | --- | ---: | ---: | ---: | ---: |
| 5775/p5 at 14,400 s | 0 m/s | 4.22 | 0.019 | 41.2% | 42.3% |
| 276/p1 at 1,800 s | 90 m/s west | 11.90 | 0.010 | 54.5% | 54.3% |

Image change is the mean absolute difference per channel on a 0–255
scale over the central 400 × 300 pixels. The first comparison changes
the upper wind. The second advances time and returns to the same epoch
with the upper wind still set. Both graph observations replayed exactly.
Each movie stayed in one scene. All 258 distinct frames matched timing
data. Whole-frame GPU p95 was 0.74 ms and 0.69 ms respectively on a
Radeon RX 7900 XTX at 800 × 600.

We checked the combined depth against two longitude samples of the
original moving mask, weighting each by its half of the profile.
For shadows we sampled eight points along the slanted light path and
integrated each quarter's contribution separately. The measured ratio
uses the same view below the deck with and without the additional ice.

These observations test a prescribed jump in speed at mid-height.
The halves still share their original pattern and each moves rigidly.
No mixing, wind prediction or storm development follows from this test.
The extra cloud is a layer above the underlying picture. Oblique views
still show vertical streaks.

#### How fast does the upper layer fall behind?

![Central crops from 5775/p5 above and 276/p1 below. The absolute difference maps highlight changes along the edges of openings.](figures/ice-slip.jpg)

In the [ascent journey](../../programs/README.md#let-a-parcel-rise),
keep the lower wind at 150 m/s east and let the parcel rise at fixed
latitude without external torque. Its distance to the spin axis
increases, so the top half lags behind. Both worlds reach about one
degree of separation, but the smaller world gets there ten times faster.
The difference maps show the central 400 × 300 pixels. Yellow marks a
mean absolute change of at least 24 levels per channel on a 0–255 scale.

| World | Elapsed time | Lag per day | Mean change | After rewind | Predicted transmission | Measured |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5775/p5 | 70 days | 0.0145° | 2.25 | 0.029 | 81.3% | 80.9% |
| 276/p1 | 7 days | 0.1443° | 5.59 | 0.081 | 91.5% | 90.7% |

The two movies matched 258 distinct frames to timing data. During
playback each world kept a single scene. The [comparison tool](../../tests/wind_comparison.py)
checks the images against the journey measurements. The [provider](https://github.com/splativerse/bodies/blob/main/sample/README.md#upper-drift-from-ascent)
estimates a limiting case. Both halves share a pattern and the assumed
wind persists for the entire interval. The model supplies neither a
storm lifetime nor an independent measurement of mixing.

On **704/p2 at 80° north**, the air starts clear and the first ice
sample is 988 m up. Starting its ramp at the ground had excluded
the profile. The dry ascent reaches saturation at 385 m at epoch
zero. Keeping the first interval's ice mass and moving the start
of the ramp to this crossing gives a profile in all 24 seasonal steps.
An already icy surface has no such bracket.

The [terminal replay](../../tests/ice_slip.py) averages the two
representative radii across those steps. With half slip the upper
phase advanced 0.000006320 rad in one second across a seasonal boundary
after 100 orbits. Rewind restored the entire field. The separate
[rigid control](../../tests/zonal_flight.py) matched 358 frames. No
pixel exceeded the 16-level change threshold at that boundary.

#### Can two winds move one cloud outline?

![Matched central crops on the giant and ocean world. In the middle column the dark openings are washed out. The right column restores their edges at the same exposure.](figures/deck-flow.jpg)

The lower row reproduces the ghosting in the westward 90 m/s example.
At 1,800 seconds the same shape appears at two longitudes 3.56° apart.
The lower half contributes 26.55% of the depth and the upper half
73.45%. A rewind reproduces the blur. It comes from combining displaced
copies within the same frame.

The [flow comparison](../../programs/README.md#bend-a-shared-cloud-outline)
keeps both winds, the original maps, optical inventory, camera and light.
Each latitude carries one outline at the mean wind with a bounded
east–west displacement. The displacement changes with the speed
difference. Translation around a closed latitude preserves its coarse
depth integral. Only the small wisps follow separate winds. The upper
half samples the same detail tile rotated 180°. All coefficients follow
directly from the epoch. Skipping or reversing time needs no simulation
history. Ray reads the coarse map once per horizontal sample and
skips unresolved detail.

| View | Mean horizontal RGB change, one wind / two copies / shared | GPU median and p95, two copies | GPU median and p95, shared |
| --- | --- | --- | --- |
| 5775/p5 at 14,400 s | 1.098 / 0.914 / 1.105 | 0.434 / 0.740 ms | 0.458 / 0.701 ms |
| 276/p1 at 1,800 s | 1.842 / 1.466 / 1.842 | 0.446 / 0.716 ms | 0.416 / 0.670 ms |

The [comparison script](../../tests/wind_comparison.py) measures the
absolute change between adjacent pixels in each channel, averaged
over the central 400 × 300 pixels on a 0–255 scale. It measures contrast.
Inspect the openings as well. The two-copy column fills some of them
with the displaced edge of the other copy.

One playback per case on a Radeon RX 7900 XTX at 800 × 600 paired
130 distinct frames per original clip and 129 per shared clip with
whole-frame GPU times. Median frame intervals were 16.66–16.68 ms.
The largest interval was 22.40 ms. These observations support a
comparable cost on these views. They cannot establish a speedup.
Rewinding the shared model changed the central images by 0.024 and
0.078 levels on average. Measured slanted transmission through the
moving deck was 0.380 and 0.908 against predictions of 0.373 and 0.915.

Keep the shared model opt-in. It bends in longitude only and repeats
over time. Rotating one detail tile still reuses its structures.
Close oblique views remain streaky. The next useful comparison is
a periodic horizontal flow field with bounded altitude and independently
generated fine detail. A stateful pressure solve would also need a
policy for skipped time, rewind and regenerated regions.

#### Can haze exist without a cloud?

![Giant above and ocean world below. An absorbing layer on the left, the same layer with scattering in the centre, and haze above the moving ice in orbit on the right.](figures/veil.jpg)

[Haze](../../programs/README.md#measure-aerosol-scattering) has its
own inventory. At 7 km above the pressure reference the observer looks
below an 8–20 km shell. The incoming beam crosses it before reaching
the surface. The measured transmission was 0.608 on the giant and
0.615 on the ocean world against expectations of 0.608 and 0.609.
Allowing scattering lit the sky at the same extinction without ice.
Both moving ice recordings retained the overlying haze and rewound
to their starting holds. Each matched 129 distinct frames to GPU times.

This is a stated, uniform mass fraction with grey extinction and
single scattering. The solid body can shadow the veil. Rings and ice
cannot shadow it yet. It requires a resolved sphere and no overlap
with the ice. Automatic aerosol sources, weather evolution and local
terrain integration remain open.

#### Does smoothing the detail tile help?

![Main on the left and filtered on the right, looking across 5775/p5 and up through 276/p1. The openings move and widen.](figures/deck-filter.jpg)

An offline provider trial smoothed the raw 512 × 512 wisp field with
three wrapped 9 × 9 box filters before assigning opacity by rank.
Every byte value retained its original frequency on each world.
The local arrangement changed. Across eight oblique views, vertical
contrast fell 57–66% while horizontal contrast rose 22–76%. Overhead
detail fell 59% on the giant and 75% on the ocean world. The giant's
measured transmission shifted from 57.66% to 54.92%.

All 997 distinct recorded samples matched GPU timings. Whole-frame
GPU p95 was 0.55 and 0.53 ms at 800 × 600 on the Radeon, close to the
original. Keep this filter offline. It removes useful detail and still
extends the same pattern vertically through the layer.

To compare two completed runs of `./splat journey deck`, run
`python3 tests/deck_contrast.py BASELINE CANDIDATE` with NumPy,
Pillow and SciPy. [The diagnostic](../../tests/deck_contrast.py)
checks the seven fixed camera holds on each world and reports changes
to the detail hash. The figures above use the RMS difference between
a 41-pixel vertical average and its neighbours 12 pixels either side.
Transpose the image to test horizontal bands. Detail is the RMS
difference between Gaussian smoothings at 1.5 and 6 pixels. Changes
in large edges also affect these scores. Inspect the openings and
motion in the films before drawing conclusions about quality.

#### Does redistributing cloud detail through depth help?

**Keep the existing cloud profile.** Neither trial reduced the visible
streaks under the deck. The finer pattern moved the shadow enough that
an observer inspecting the graph would get a different answer from Ray.

| Ocean world 276/p1, fixed exposure | 64 cells per tile edge | 8 cells per tile edge |
| --- | --- | --- |
| ![Reference shadow under the ice](figures/deck-shadow-main.png) | ![The finer redistribution brightens the centre](figures/deck-shadow-split.png) | ![The coarser trial resembles the reference](figures/deck-shadow-wide.png) |

We kept the [shared main builds](#shared-main-checkpoint), horizontal
maps, seven camera holds per world and clear controls fixed. Two isolated
shader trials split each pressure quarter in half. A separate periodic
field per quarter shifted extinction between its halves in the moving
cloud frame. Opposite changes conserve the radial total at each point.
The filter fades unresolved changes on long slanted paths. Across the
eight oblique views, the 41-pixel vertical stripe measure changed by
−0.05% to +0.67% for the fine pattern and −0.07% to +0.20% for the
coarse one. The streaks remain visible in both recordings.

| Run | Centre transmission | Overhead overlap | Shadow RMS change | GPU p95 in ms |
| --- | --- | --- | --- | --- |
| Fresh main | 55.15% / 15.89% | 100% / 100% | 0 / 0 | 0.876 / 0.878 |
| 64 cells | 61.08% / **25.56%** | 96.46% / 98.06% | 3.77 / 4.86 pp | 1.158 / 1.007 |
| 8 cells | 56.91% / 16.15% | 98.64% / 99.46% | 1.60 / 0.64 pp | 1.188 / 1.161 |
| Ordinary launcher replay | 55.15% / 15.90% | 99.85% / 99.91% | 0.09 / 0.11 pp | 0.894 / 0.876 |

Each pair gives 5775/p5 then 276/p1. GPU timing covers the whole frame
at 800 × 600 on the Radeon. The [opening comparison](../../tests/deck_openings.py)
measures the intersection over union of the darkest overhead regions
at a fixed threshold. Shadow change is in percentage points across the
interior image relative to fresh main.

The graph predicted 55.90% and 16.46% transmission. The fine ocean
trial failed the six percentage point tolerance. Its timing came from
matching the saved camera and GPU logs after the journey stopped.
An offline calculation applied the trial distribution to the eight
logged light samples and predicted 26.50% on the ocean world. A slanted
ray crosses different columns, so preserving a vertical integral alone
leaves room for a large difference. Future changes must expose the same
density distribution to inspection and rendering.

Both experimental wind replays passed. We then repeated
[the deck and flow journeys](../../programs/README.md#compare-cloud-openings-and-shadows)
through ordinary `./splat` with the original shaders. All 38 checks passed.
All 1,258 distinct recorded frames matched GPU timings. Both decks moved
and returned to their original wind phases. These two routes still use
explicit parcel inputs.

#### Do cloud columns line up with the local vertical?

![Two cropped underside views. Each row shows the original on the left and redistributed density on the right. Long dark bars persist near the bright opening in the bottom row.](figures/deck-columns.png)

The giant 5775/p5 is above and the ocean world 276/p1 is below.
The long dark bars above the opening fall outside the older underside
measurement. At these poses the apparent direction of a vertical
column also changes across the picture. The [camera comparison](../../tests/deck_columns.py)
follows the projected local vertical before comparing contrast
48 rows apart. It subtracts the average response 24 pixels to either
side. A large positive difference indicates persistent vertical
structure. Blur or a shift of the opening can lower it too.

**Keep the trial offline.** The benchmark uses the [same seven holds](../../programs/README.md#compare-cloud-openings-and-shadows),
source maps, clock and fixed exposure. The trial used the executable from [Ray 7c5e80ee](https://github.com/splativerse/ray/commit/7c5e80ee)
except for the separately compiled distant pass. The control captures
came from [the preceding clean replay](#independent-landing-and-orbit)
with the same distant pass source. The experiment varied the four
radial densities using shifted samples of the same moving tile.
From the bottom quarter upward the offsets in tile periods were
(¼, ½), (½, ¾), (¾, ¼) and (0, 0). For each sample `d` the weight
was `0.1 + d²`. Divide each weight by the mean weighted by the
supplied quarter fractions. Blend each resulting multiplier halfway
back towards one, fading to one where the detail tile disappears.
That keeps the total optical depth of each vertical column at a fixed
footprint. The local profile is hypothetical and absent from the provider.

| Measurement | Giant control → trial | Ocean control → trial |
| --- | ---: | ---: |
| Upper patch, projected contrast difference | 0.890 → 0.764 | 0.691 → 0.623 |
| Same patch from decoded video | 0.856 → 0.743 | 0.685 → 0.631 |
| Upper patch, column RMS in luma levels | 0.74 → 0.75 | 1.93 → 1.83 |
| Overhead opening overlap | 100% → 86.6% | 100% → 90.0% |
| Light reaching the centre of the shadow | 55.16% → 50.35% | 15.89% → 15.33% |
| Whole frame GPU p95 at 800 × 600, ms | 1.04 → 1.29 | 1.00 → 1.31 |

On the giant, the graph predicted 55.90%. Applying the trial profile
offline to the same eight light samples predicted 50.58%, close to
the rendered 50.35%. This explains why the shadow moved even though
the vertical totals stayed fixed. Across the shadow image the RMS
change was 2.89 and 3.38 percentage points respectively.

The trial passed 12 descent checks with 998 matched frames. The
separate motion and rewind control passed 26 checks with 262 frames.
Its coupled flow uses the existing two phases and bypasses the
experimental single-phase calculation. Those checks establish
compatibility only. The streaks persist, and the extra work changed
the openings. A future vertical field needs a shared provider query
for oblique light paths before it can replace the current model.

#### Can a bend hide a cloud column?

![Looking up through the same opening. Each row shows the original, a uniform bend and a bend with variable direction. The dark bars on the lower left tilt in the middle image.](figures/deck-bend.jpg)

**Keep both bends offline.** The upper row shows 5775/p5 and the lower
row 276/p1. On the ocean world the middle image looks less vertical,
but the same dark bars run diagonally through the opening.

We separated two uses of the fine map in Ray's distant pass. Removing
detail only from sunlight reaching the scattering points left 97% and
94% of the matching detail in the upper patch. Removing it only along
the camera path left less than 1% on both hosts and erased the overhead
openings. The surface shadow still used the full map in both controls.

The [source diagnostic](../../programs/README.md#compare-cloud-openings-and-shadows)
regenerated the exact uncompressed provider tiles. It integrated opacity
through each quarter of the supplied layer, holding the coarse envelope
at the overhead probe value. Correlation of the resulting stripe pattern
with the image was **0.901 / 0.684**. Putting the same tile on a thin
sphere at the mean altitude reduced this to **0.447 / 0.161**. Repeating
the same gaps throughout a thick layer explains much of the pattern
before lighting or compression. These are two poses at zero wind phase.

| Upper patch or full view | Original | Uniform bend | Variable bend |
| --- | ---: | ---: | ---: |
| Vertical excess, still | .889 / .691 | .543 / .404 | .375 / .617 |
| Vertical excess, film | .857 / .688 | .520 / .416 | .352 / .613 |
| Peak agreement across tilts, still | .835 / .451 | .738 / .401 | .646 / .451 |
| Best horizontal shift over 48 rows, pixels | +1 / +2 | −7 / −9 | −7 / +4 |
| Overhead opening overlap | 100% / 100% | 91% / 89% | 87% / 84% |
| Ground transmission RMS change, percentage points | 0 / 0 | .89 / .49 | .74 / .40 |
| Whole frame GPU p95 at 800 × 600, ms | .615 / .600 | .617 / .616 | .831 / 1.005 |

Each pair gives the giant first. The comparison used Ray `c284afc8`,
Bodies `b54e6c6` and application `44f0832` with only the distant shader
recompiled for each trial. The two controls and two bends passed 48
checks with 3,996 matched camera samples. A separate motion and rewind
run on the uniform variant passed 26 checks with 263 samples. Its coupled
flow bypasses the bend, so it only checks compatibility.

For fractional height `z`, the uniform trial offsets the horizontal tile
coordinate by `k × pitch × (4z(1−z) − mean)`. Here `k = 0.08`,
`pitch = repeats × thickness / (2π × layer radius)` and the mean is
the dot product of the four optical fractions with `[5,11,11,5]/12`.
The texture footprint includes the derivative along the ray. This
centres the displacement while allowing opacity to change. The eight
light probes predicted 57.38% / 16.40% transmission for this bend.
Ray measured 56.44% / 15.95%. The variable trial used `k = 0.12`
multiplied by twice the fine map value at an offset of (0.37, 0.71)
tile periods minus one. It added a lookup and left peak agreement
on the ocean world unchanged.

#### Where does a cloud start and end?

The same optical depth can occupy a deep column or a thin one.
Bodies now offers a local base and top for a supplied ice profile.
Use [the paired deck journeys](../../programs/README.md#compare-cloud-openings-and-shadows)
to see how much of the apparent streaking comes from that choice.

![Matched crops from left to right show full height, local height and a costlier sampling trial. Above, a slanted view across the giant. Below, vertical stripes persist under the ocean world's cloud until the sampling rate increases.](figures/deck-taper.jpg)

The left column uses the full pressure interval. In the middle, a taper
of 0.5 lets the thinnest parts occupy half that interval. The right
column keeps those bounds and raises the number of view samples per
half chord from four to twelve in an experimental shader. Each row
uses the same camera, exposure, coarse map and fine tile.

Bodies scales the contraction with the complement of the fine map
value and fades it near the poles. It moves the four pressure intervals
together around their optical centroid. Ray clips each view and light
segment to the new radial boundaries, increasing extinction in inverse
proportion to the remaining thickness. Vertical optical depth stays
fixed. An oblique ray can cross several different columns. A grazing
ray can miss the top entirely. Ray filters across a pixel's footprint,
so local variation fades at distance. Navigator reports point samples.

| Crossing with taper 0.5 | 5775/p5 giant | 276/p1 ocean |
| --- | ---: | ---: |
| Local thickness retained along the descent | 72.3% | 57.4% |
| Distinct recorded frames inside those bounds | 53 | 49 |
| Transmission predicted from eight light probes | 55.4% | 17.4% |
| Transmission measured against the clear hold | 53.4% | 16.7% |
| Overlap of dark openings with the full-height view | 96.3% | 85.3% |
| Peak alignment across the deck, full → local | .480 → .339 | .324 → .220 |
| Peak alignment under the deck, upper crop, full → local | .812 → .764 | .449 → .482 |

The last two rows use decoded video at the held poses. Smaller values
indicate weaker alignment. The ocean world's underside still has bars.
Twelve samples reduced that peak to .108 but increased it to .433 in
the view across the same deck. That trial also raised the 95th percentile
GPU time on the two 800 × 600 descents from 1.01 / 1.04 to 1.33 / 1.28 ms
on a Radeon RX 7900 XTX. The standard renderer keeps four samples.
Replaying the earlier build on the same desktop gave 1.01 / .95 ms
against .96 / .97 ms with taper omitted. The timing comparison covers
these descents only.

Taper remains opt-in. A single wind carries both boundaries. Independent
upper winds and deformation have their own motion tests. Combining them
would require a rule for how the two moving halves share local boundaries.
The two supplied columns demonstrate the effect of changing height.
A generated source of vertical variation and a solution for streaks at
all angles remain open.

#### What can a visitor inspect?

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

## Liquid reference · Hydros

Hydros `5bbec3d` is an independent prototype. Bodies now registers
`bodies.surface.liquid` for landscape surveys. It reads local contact and
the shared bed grid. Navigator displays depth and grade. The report
draws the eight measured paths. Ray retains its existing wave optics.
Effective fetch, sediment motion and thermal exchange remain open.

For transport, combine supported gravity, local depth, wind, pressure,
material state and a dated precipitation event. Record delivered
mass once. Keep impact power, thermal exposure and wave time distinct.
Retain unavailable observations when a boundary condition is missing.
The prototype uses an imposed gas column and a one-direction shelf.
It cannot stand in for a global ocean circulation model.

In the prototype's methane freezing study, varying trapped gas from 0 to
15% switches the solid from bed deposit to floating cover. This is a
sensitivity check under assumed densities. A recipe name alone cannot
tell a renderer where the solid belongs.

### A shoreline that remembers a wave

The separate Beach study at `8739b4b` gives us a useful test for Hydros
and [Sonus](../architecture/world/ADR-110-observe-local-sound.md).
Watch a bright reflection persist after a retreating wave. The incoming
edge, the remaining film, the foam and the sand have different lifetimes.
The study drives those layers from the same wave history. Sand relief
also participates in lighting. Small marks are stored near the observer
at several resolutions and placed in terrain coordinates.

```mermaid
flowchart LR
    Bed[Local bed and material] --> Arrival[Wave arrival and retreat]
    Phase[Resolved wave phase] --> Arrival
    Arrival --> Film[Surface film and foam age]
    Arrival --> Source[Breaking and draining sound]
    Film --> Surface[Local shading and reflection]
    Phase --> Depth[Signed depth at observer]
    Depth --> Listener[Receiver filtering]
    Depth --> Lens[Contact and drainage]
    Rain[Liquid in air] --> Lens
    Source --> Listener
```

This is a proposed division of work. Sample the bed and liquid through
registered providers. Use a bounded local wave calculation to align the
optical and acoustic responses. A submerged receiver needs the signed
distance to the moving interface. Rain on a dry camera must leave the
listener above water. Keep dry, frozen and unresolved cases distinct.

Two offline renders used the study's actual wave field. In a 24 s
shore run, one crest broke at 8.25 s and reached the waterline at
12.54 s. The uprush peaked about 1.6 s after arrival and the draining
sound about 5.6 s after arrival. By then another crest had already
broken offshore. The study sums power from coastal segments and moves
each sound toward the positions contributing most. It updates nearby
segments more often and smooths the transitions. The control update
median was 0.30 ms and p99 was 1.30 ms, with a 50.7 ms maximum.
These times exclude the cost of rendering the full mix.

In a separate 2 m dive the level above 1 kHz fell 40.6 dB underwater
and the 20–200 Hz level rose 4 dB. The measurement includes changing
surf and bubbles. Treat those values as examples of the audible
contrast in this study. Recalibrate for each supported medium.
Ray currently has local liquid contact and windscreen audio. Joined
surf events, sediment response and listener filtering remain proposed.

### Repeat the liquid comparison

The [offline study](../../tests/hydros_transfer.mjs) imports the source
of a trusted local Hydros checkout. Node and the prototype are optional
research tools. The launcher uses neither.

```sh
node tests/hydros_transfer.mjs "$HYDROS_ROOT"
node tests/hydros_transfer.mjs "$HYDROS_ROOT" --json
```

Compare a 160-cell source against a directly sampled 64-cell grid and
Gaussian tangent fits decoded onto the same 64-cell grid. Cell counts
refer to each edge. Use seeds 1729, 101 and 509. Take the shelf, wind,
packet, freezing lake and two methane cases at 1, 12, 18, 1, 1 and 1 s
respectively. Measure height and slope error 0.1 s later and the error
in height change over that interval. Also check rewind, wave and heat
balances and the supplied water and methane precipitation fixtures.

Direct sampling had lower RMS error in all 18 cases on each metric at
384, 1,024 and 2,304 kernels. On the shelf at seed 1729, height RMS
was 2.44 cm direct and 5.93 cm at 2,304 kernels. The two paths have
different storage and generation costs. This comparison measures neither
GPU cost nor Ray's reflection quality. The fit reconstructs a height
field before drawing a mesh. Keep Ray's current resolved waves and
unresolved slope variance as the optical control. Evaluate transport
against a measured shoreline before considering a new decoder.

## Parallel work after the contracts agree

| Branch | First deliverable | Acceptance |
| --- | --- | --- |
| [Distance](https://github.com/splativerse/splativerse/issues/40) and [arrival](https://github.com/splativerse/splativerse/issues/36) | Generate representative cover before a visit. Merge optically equivalent groups and retain a coherent view during terrain, globe and scene changes. | Approach an unseen coast from orbit, revisit from another direction and compare silhouettes, cloud shadows and light response. Reduce long intervals and distant groups without erasing visible features. |
| [Clock](https://github.com/splativerse/splativerse/issues/42) and [exposure](https://github.com/splativerse/splativerse/issues/34) | Apply motion consistently through pause and reversal. Adapt to night while respecting manual exposure. | Check the last accepted epoch, stars, cloud drift and foreground through dusk, sunrise and rewind. No stale forward step after confirmed reversal, foreground dropout or limb flashing. |
| [Living forms](https://github.com/splativerse/life/issues/3) | Check small worlds where a single neighboring ring cannot cover the physical reach of a shoot. Review the 52 m display ceiling against transport, anchorage and wind limits. Extend low growth and litter. | Compare mixed stands on two inhabited worlds, a small body and a sterile control. Preserve root IDs and parent links through eviction and reload. |
| [Geology](https://github.com/splativerse/bodies/issues/8) and [grain](https://github.com/splativerse/ray/issues/127) | Connect source material to blocks, chips, fines and veneers. Replace assumed flat ice and substitute radius where supported. | Reproduce 190/p5 and p4.m1 at walking height. Match the original lens and resolution, compare lamps and ascent, and repeat with Life absent. |
| [Inspection](https://github.com/splativerse/splativerse/issues/29) and [persistence](https://github.com/splativerse/splativerse/issues/13) | The [mixed boundary walk](#which-plant-is-closest) checks accepted records and their owners. Store explicit changes separately from regenerated data. Release unused scene files after the last reader exits. | Repeat on a cube face edge in flight. Verify one explicit change and one untouched control. Measure temporary disk use through repeated clock pauses. |

## Delivery and review

### Shared main checkpoint

[Integration issue #46](https://github.com/splativerse/splativerse/issues/46) · 29 December 2026

Alternate one change with a combined check. First save the compatible
revisions and a control. Change one capability in its owning module.
Compare the same sites, camera holds and timing on the affected paths.
If they disagree, isolate the first divergence, repair it and repeat
the affected route before widening the scope. Record the limitations
even if every automated check passes.

**Build.** Fresh sibling checkouts, Release configuration, with existing
Bullet and Jolt dependencies. The application and Ray advanced by
fast-forward to include the instruments before the serial graphics run.
The [launcher](../../README.md) resolved the local siblings without path
overrides. Structures and Events were present in the checkout set.
Their independent contributions remain open in [#33](https://github.com/splativerse/splativerse/issues/33).

[splativerse 34646d30](https://github.com/splativerse/splativerse/commit/34646d30df9006729ec0f2cb196052ed4aa52787) · [latentverse 25fa8365](https://github.com/splativerse/latentverse/commit/25fa8365decbf0cc4111c4e8611dca69bad9553e) · [life 37d5ef87](https://github.com/splativerse/life/commit/37d5ef8701a115fb86eaf629e51445b4fc2382c8) · [bodies 346ff9f3](https://github.com/splativerse/bodies/commit/346ff9f35ec6596e6b7e6ce9750c841fc7c1c5e7) · [navigator d3a6da81](https://github.com/splativerse/navigator/commit/d3a6da819c17ed557e66cd5015cfb7ccb3cc9435) · [ray a2a97024](https://github.com/splativerse/ray/commit/a2a970242313ee8cec4b6cef10d238a842f1ab6e) · [structures 74944eab](https://github.com/splativerse/structures/commit/74944eab2c03cde93da674c3fe984d34e2d92614) · [events af2bd72f](https://github.com/splativerse/events/commit/af2bd72f05ea57c7f91fb3ab99e46cc861d82395)

**Provider boundary.** The initial suite passed 61 CPU checks across
two configurations. Seven needed access to temporary local sockets.
From the sibling root with the Life-enabled build in `bodies/build`,
make a second build for the physical comparison.

```sh
cmake -S bodies -B bodies/bare -DCMAKE_BUILD_TYPE=Release -DLIFE=
cmake --build bodies/bare --target sample
cd splativerse
python3 tests/provider_survey.py ../bodies/bare ../bodies/build
python3 tests/provider_survey.py ../bodies/bare ../bodies/build --probe ../ray/build/wind_fetch
python3 tests/column_delivery.py
./splat journey reference
./splat journey deck
```

The regional ice test compares the south pole at 36,000 s with the
regional provider enabled and omitted. In each of three Life configurations,
the ten worlds returned the same point and field observations.
5158/p3 had a valid count of zero supported zones. The point estimate
was unsupported. The living coast on 17305/p2 and the sterile site on
9354/p6 had seven and eight supported zones respectively. The test keeps
unknown and inapplicable results distinct.

The [survey](../../tests/provider_survey.py) adds two living sites and
one sterile coast to the seven physical controls. At epoch zero it
compares the point and an 8 m footprint at the same body-fixed direction
with the terrain probe disabled. All 360 site, substrate and envelope
observations matched with Life omitted, available but unselected and
selected. That includes 33 available, 155 inapplicable, 94 unsupported,
57 unknown and 21 missing results. With the terrain probe enabled in a
separate test, the same two coastal drainage grids, horizons and outlets
survived switching Life on.

**Frame and epoch comparison.** The second survey requires Ray's
`wind_fetch` executable. It compares the origin of a scene anchored
at zero height with the same location in body coordinates. It obtains
each reference radius from the frame transform. On 5158/p3 the point
is the established landing at 22.7011208° N, 151.4149915° W. The other
hosts use their zero meridian at the equator. The test samples both
a point and an 8 m footprint at 0 and 36,000 seconds.

#### Replacing a shoreline survey

The extended survey compares 960 shared observations per terrain
backend in each Life configuration, including 720 site, substrate and
envelope readings. The rest cover inundation, rock exposure, refractive
index, pressure and ice optics. Complete records agreed between frames
at each epoch, including reasons for missing readings. With Life selected,
the test also compares 40 cover records between frames for each backend.

An [independent test probe](../../tests/survey_bank.py) replaces the
terrain executable through its advertised point and footprint interface.
It places the centre one metre below the water and the eastern sample
one metre above it. Four of five samples are wet. Only three hosts
delegate these measurements. On those disks the graph reported 2 m
of relief, an eastward grade of 0.125 and a downhill bearing of 270°.

| Host | Native survey | Substitute |
| --- | --- | --- |
| 5158/p3 | Exposed ground with living cover | Rock area and cover inapplicable |
| 9354/p6 | Exposed ground with measured zero cover | Rock area and cover inapplicable |
| 17305/p2 | All five samples wet | Eastern sample exposed, centre still submerged |

All seven other hosts retained their readings and refusal reasons.
Frozen water on 10/p13 retained its model index of 1.309. The methane
index stayed unknown on 685713/p2. Ground remained inapplicable on
278/p7. This checks replacement of one provider behind a stable
interface. The fixture never supplies terrain to the renderer.

The [terminal comparison](../../tests/column_delivery.py) checked
19 column and seven envelope records per host at both epochs through
`./splat`. All 520 matched direct sampling. For 278 it used the same
kept catalogue as the launcher. Setting a pressure level at 64,000 km
changed the catalogue revision while the global envelope retained its
63,951.5 km bulk radius. See the [orbit comparison](#compare-a-terrestrial-layer-with-a-deep-envelope).

**Rendered controls.** At 800 × 600 on the Radeon RX 7900 XTX,
standalone Cornell retained the red wall, reflected green wall, small
highlights and sphere shadows. The last 60 GPU samples gave 3.12 ms
median and 3.70 ms p95, close to the 3.64 ms reference. Total time to
this check was 18.21 s including startup and 100 frames. The same run
opened three saved orbits and the original coast.

Both [deck descents](#what-is-inside-the-cloud-deck) started without a
supplied column. At fixed exposure the measured transmission against
the clear control was 0.552 versus a prediction of 0.559 on 5775/p5 and
0.159 versus 0.165 on 276/p1. Each movie matched 500 camera frames to
GPU timings. Both retained streaks when viewed obliquely from below.
The layers still rely on explicit physical inputs.

**Paired returns.** Run the [two landings and sterile coast](../../programs/README.md#check-a-flower-and-a-nearby-gap).
The independent CPU census covers nine pages per site. Check it against
the recorded page digest before comparing the stages below.

| Host | Supplied at flower | Accepted | Closest supplied to gap | Closest accepted to gap |
| --- | ---: | ---: | ---: | ---: |
| 5158/p3 | 11,654 | 6,944 | 2.720 m | 2.883 m |
| 17305/p2 | 18,537 | 6,944 | 3.197 m | 3.238 m |

Each disk of radius 2.5 nominal metres had zero plant or mineral centres in the
worker census. Within 16 m the counts were 716 and 687 roots and shoots respectively.
Ray checks support and applies an instance budget. On 5158 the gap
fell on a different page with 14,492 supplied and 6,944 accepted.
The closest surviving ID can therefore differ from the supplied one.
On 9354/p6 all 231 placements were mineral. This was a measured sterile
coast with the biosphere profile enabled.

| Flower after returning to 5158/p3 | Nearby gap after returning |
| --- | --- |
| ![Pink flower surrounded by blades on 5158](figures/stand-return.png) | ![Ground without upright stems in the nearby gap](figures/gap-return.png) |

Both flowers kept their IDs as Ray switched from mesh at walking height
to splats 20 m higher and back to mesh 6 m above the walking pose. The return followed
provider eviction and renderer retirement. Restart restored the flower
and the saved wind phase on the first released frame within a microsecond.
The early and settled readbacks differed by 1.02 and 0.65
mean luma levels out of 255. These establish lighting continuity at
the sampled poses. A tracing entry cannot prove an individual shadow hit.
Use `python3 tests/return_light.py OUTPUT --require-wind` on each return.

**Serial measurements.** The five routes passed all 88 checks. The two deck and three surface
movies matched all 3,387 distinct camera frames to GPU timings.
The table shows the three surface runs in milliseconds and MiB.

| Route | Paired / sampled frames | Handoffs | Handoff p95 / max | GPU p95 | Peak RSS / VRAM | Output |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5158 | 1017/1017 | 3,983 | 18.08 / 46.17 | 6.05 | 4,088 / 4,985 | 66.4 |
| 17305 | 1302/1302 | 4,387 | 18.34 / 42.95 | 5.66 | 4,466 / 4,974 | 72.5 |
| sterile | 68/68 | 228 | 18.04 / 30.98 | 7.37 | 2,110 / 4,582 | 3.1 |

Handoffs include intervals between camera samples. They precede screen
presentation. Linux high-water RSS and per-client resident VRAM were
observed every 250 ms. Output measures the saved journey directory.
Temporary scene storage and short allocation spikes remain unbounded
by this measurement. The earlier inland interval used a different
route and sampling method, so these numbers establish a new baseline.

**Follow-up.** [Two depth trials and a combined replay](#does-redistributing-cloud-detail-through-depth-help)
kept the original renderer on main. The oblique streaks remain open.

**[Dry gas checkpoint #47](https://github.com/splativerse/splativerse/issues/47).**
[Bodies 49464c3](https://github.com/splativerse/bodies/commit/49464c3),
[Navigator 8b81e5f](https://github.com/splativerse/navigator/commit/8b81e5f) and
[application c9df02f](https://github.com/splativerse/splativerse/commit/c9df02f)
use the other revisions above. After the [equal mass comparison](#where-does-the-dry-gas-mass-come-from),
ordinary `./splat journey deck` and `./splat journey flow` passed all
38 checks. All 1,260 distinct recorded camera frames matched GPU timings.
The original stated controls retained 99.86% and 99.90% overhead overlap
with the previous replay. Measured centre transmission was 55.15% and
15.89%. Both worlds returned to their previous wind phases. The maximum
mean absolute rewind error stayed below 0.031 on an 8-bit channel scale.

**Regional integration.** [Bodies 51417e4](https://github.com/splativerse/bodies/commit/51417e4)
and [Navigator 74bbffe](https://github.com/splativerse/navigator/commit/74bbffe)
passed the [comparison](#regional-ice-across-a-season). We recorded
a quarter turn around 704/p2 and inspected the regional field from
both views. The field was identical. Position, orientation, lens and
scene serial held during each inspection. The existing deck and flow
journeys passed 38 checks with 1,258 distinct frames paired to GPU
timings. Oblique streaks remain on both descents.

**Regional optics.** The [opt-in comparison](#regional-clouds-in-ray)
passed 27 checks. The existing deck and flow routes passed 38 more
with 1,259 paired frames. Both older descents still show oblique
streaks. Those are separate from the rounding artifacts above.

### Weather and land on one build

[Checkpoint #48](https://github.com/splativerse/splativerse/issues/48)
used fresh local clones of the main revisions listed below, with the
same Bullet and Jolt dependencies as #46. The ordinary launcher found
the siblings without path overrides. Each run used isolated settings.
The existing opening and independent release routes remain untouched.

[latentverse 25fa8365](https://github.com/splativerse/latentverse/commit/25fa8365decbf0cc4111c4e8611dca69bad9553e) · [life 37d5ef87](https://github.com/splativerse/life/commit/37d5ef8701a115fb86eaf629e51445b4fc2382c8) · [structures 74944eab](https://github.com/splativerse/structures/commit/74944eab2c03cde93da674c3fe984d34e2d92614) · [events af2bd72f](https://github.com/splativerse/events/commit/af2bd72f05ea57c7f91fb3ab99e46cc861d82395) · [bodies 958475ff](https://github.com/splativerse/bodies/commit/958475ff8e9de08d9651d31e1a354f0823c71694) · [navigator 7248ba79](https://github.com/splativerse/navigator/commit/7248ba79de0546395b2b2a246b81b495443f9bd9) · [ray ce80cb0e](https://github.com/splativerse/ray/commit/ce80cb0ea976a6f20f4a14af75478fa975b0eacb) · [splativerse b3514f1b](https://github.com/splativerse/splativerse/commit/b3514f1ba319397cf8c00811663c77ba585b83d9)

Fourteen focused tests passed across Bodies, Navigator and Ray.
Selecting regional weather on one planet left its neighbour alone.
The seasonal survey reproduced the 29 positive and 47 unsupported
estimates, the opposite season and the separate absence controls.
An older renderer declaration reported the omitted optical layer.

The first living replay opened the orbit but could not resolve
seasonal cover. This build lacked Ray's terrain probe. Building
`wind_fetch` supplied the coastal wet fraction. The [replay
instructions](../../programs/README.md#check-a-flower-and-a-nearby-gap)
now include it. The climate estimate only needs the seasonal model.
Life at this site also needs a local terrain reading.

| Route | Checks | Recorded result |
| --- | ---: | --- |
| Standalone Cornell and saved systems | 5 | Both wall colours, reflections and highlights present. Three orbits and the coast opened. |
| 704/p2, three matched flights | 27 | 536 paired frames. Transmission 54.93% against 55.84% predicted. Rewind error 0.035 per channel. |
| Supplied cloud descents | 12 | 1,004 paired frames. GPU p95 of 0.876 and 0.894 ms. Both retained oblique streaks. |
| 5158/p3 flower and nearby gap | 35 | 1,062 paired frames. Same flowering root, submitted groups and nearby gap after independent eviction. Observer and placement restored on restart. |

![The original flower, orbital detour, empty patch after returning and restored landing on 5158/p3.](figures/checkpoint-return.jpg)

The worker supplied 11,654 placements at the flower and Ray accepted
6,944. The closest accepted centre remained 2.883 nominal metres from
the gap. The 20 m approach used splats and the 6 m approach used a mesh.
The landing used 4,012 MiB peak resident memory, 4,975 MiB peak resident
VRAM and 66.3 MiB of evidence. Across 3,969 renderer intervals, p95
rose from 18.08 to 20.39 ms and the maximum fell from 46.17 to
43.61 ms. GPU p95 went from 6.05 to 6.54 ms. The slowest interval
had 9.46 ms of GPU work. Keep handoff timing under review in [#40](https://github.com/splativerse/splativerse/issues/40).

Cornell GPU p95 was 5.87 ms on the first run against 3.70 ms in #46.
A second comparison alternated the two preserved binaries on one
display, old, new, new, old. Their p95 values were 4.98, 3.69, 5.26
and 5.38 ms. Median GPU times ranged from 3.00 to 3.19 ms. This
comparison found no consistent slowdown. Physical display latency
remains unmeasured.

**Decision.** Keep regional ice opt-in. The four clean runs passed 79
checks with 2,602 distinct frames paired to GPU timings. The separate
wind replay above covered reversal. The field is costly to rebuild and
the current wind moves a fixed supply pattern between explicit updates.

### Regional pattern reuse

Bodies now shares [verified optical pixels](https://github.com/splativerse/bodies/blob/fd1a6d5/modules/weather/README.md)
between the sampler and scene exporter. The provider computes the column,
phase, spacing and reason for an unavailable answer on every request.
Changing the pressure or season can replace the coarse pattern while
leaving the finer structure intact. The cache is bounded to 64 regional
and 16 detail entries. Unreadable or corrupt entries fall back to generation.

For 704/p2 at 80° N and 343,707 s, nine independent sampler processes
per case gave the following median wall times.

| Original | Cache disabled | Initial write | Reuse |
| ---: | ---: | ---: | ---: |
| 108.72 ms | 108.55 ms | 110.09 ms | 39.60 ms |

The six column readings matched the prior run across seek, reversal
and pressure undo. All 15 checks passed. Reuse saved about 64% on the
repeated sampler call. A complete scene update still took about 400 ms
including polling. The visible change across the step averaged 0.943
RGB levels against 0.945 previously.

The regional flight passed 27 checks and the supplied decks passed 12.
We now compare each frame with the intended eased path at its recorded
progress. Interpolating between sparse frames near a turn had reported
a spurious mismatch. The revised check also caught a deliberate 5 m
displacement.

| Replay | Distinct frames | GPU p95 (ms) | Frame interval p95 (ms) |
| --- | ---: | ---: | ---: |
| Clear, band, regional | 177, 171, 143 | 0.37, 0.53, 0.64 | 33.23, 33.42, 34.78 |
| Supplied decks p5, p1 | 503, 500 | 0.69, 0.64 | 20.07, 33.25 |

The regional shadow measured 0.5494 against 0.5493 in the earlier
comparison. The deck shadows measured 0.5516 and 0.1589. The recordings
retain the light and dark layers, with soft detail close to the deck.
Intervals on the shared desktop remained above the earlier 17 ms.
Two abandoned test renderers had raised the first replay to 51–58 ms.
These results do not isolate a change in presentation cost.

### Ice during live playback

[Run the flight](../../programs/README.md#render-regional-ice) or inspect
[its checks](../../tests/season_play.py). On 704/p2 the orbital phase
puts the transition at approximately 343707.000423 s. The first
integer in the next step is almost one second later.

[Bodies](https://github.com/splativerse/bodies/commit/8f37c86) samples
the requested focus and writes changed optical maps to the private
scene folder. [Navigator](https://github.com/splativerse/navigator/commit/78bf604)
pairs the optical update with the rotation and light.
[Ray](https://github.com/splativerse/ray/commit/d3ce24ec) checks the
pixels and commits the layer with the frame. A zero depth observation
clears it. Missing supply, a changed veil or an unmatched receipt
stops playback at the last confirmed time. Pause resolves the full
scene. Unchanged textures can stay resident.

All 17 checks passed. There were 26 confirmed updates, two crossings
and one scene serial throughout playback. The movie captured 25
updates plus the lead-in. All 185 frames matched GPU measurements.
Frame interval p95 was 16.85 ms and GPU p95 was 0.86 ms. The mean
absolute RGB difference from a matching seek was 0.13 levels in both
directions, compared with 0.66 and 0.91 against the wrong step.

The supply changes in discrete steps. The provider runs once per
requested sample. Uploading changed pixels waits on the graphics queue.
This trial covers one mapped globe. Local weather, neighbouring bodies,
generated optical inputs and continuous interpolation remain separate.

### From the grove to orbit and back

The [coast route](../../programs/README.md#walk-rewind-fly-and-return)
on 17305/p2 climbed from the grove to 5,000 km and returned to the
original shoreline within 2.3 cm. Restart restored the saved walking
pose. All 68 checks passed. This run paired application `68a593a` with
Bodies `383fae3`, Life `a40866a`, Ray `88ba46e4`, Navigator `3b6d574`,
Latentverse `25fa836`, Structures `74944ea` and Events `af2bd72`.

![Twelve frames from the grove through the canopy, cloud and atmosphere to orbit](figures/walk-departure-17305.jpg)

Follow the rows from left to right. The first four frames span 16 to
184 m above the datum. At 297 m the renderer still submitted individual
trees. At 467 m it used the distant representation. Frame 41 at 870 m
shows a veil over the view and records zero submitted vegetation.
Submissions resume on the next frame. The [later tile trace](#what-happened-to-the-grove-on-ascent)
confirmed a temporary loss of the visible canopy.

![Coast before departure and after landing above the first and settled restart views](figures/walk-return-17305.jpg)

The upper row shows the starting point and landing. The tree positions
agree but grass and lighting differ. Wind time advanced from 3.71 to
13.57 s. Three pages were pending at the first survey and none at
landing. Both reported 3,185 trees and 66,183 small placements. The
bottom row compares the first and settled restart views. The saved
region's digest, 300 optical groups and 2,164 triangles survived restart.

The four 800 × 600 clips matched their camera logs. The table gives
intervals between recorded timestamps in milliseconds. Repeated Ray
frame IDs carried the same position. These rows count towards the
video length and cannot establish the rate of distinct presentations.

| Clip | Frames | Repeated IDs | Median | p95 | Longest |
|---|---:|---:|---:|---:|---:|
| Shore walk | 1,497 | 0 | 39 | 52 | 57 |
| Grove lamp | 64 | 0 | 40 | 55 | 58 |
| Ascent | 321 | 57 | 47 | 70 | 79 |
| Descent | 357 | 5 | 40 | 56 | 69 |

The same builds passed the [two cloud descents](#how-fast-does-the-whole-layer-drift)
and matched 20 column and seven envelope readings on ten worlds at
two epochs. Run `python3 tests/column_delivery.py` to repeat those
540 comparisons and the wind controls.

### Independent landing and orbit

We replayed the same flight after rebuilding all eight main checkouts.
The observer recovered the same patch of vegetation after orbit and
restart. The recordings also exposed two problems that the settled
views missed. The first approach lost fine detail for about half a
second. Changing the clock in orbit flashed the whole planet. The
exposure fix below addresses the second problem.

![Recorded flight from the shoreline through an initially bare patch, settled vegetation, orbit and the return to the same patch.](figures/land-return.jpg)

#### What came back after orbit?

A census selected a previously unvisited point on 8946/p3 at
21.0566954°, −27.3623237°. On first arrival the generated page matched
the census digest `afda72d44f25…` and nearest shoot
`shoot-1-17394354392535272069`. Of 15,194 supplied placements, 6,944
were accepted. The same identifiers returned on the fresh build.

Read the film from left to right at 0, 10.72, 12.80, 22.48 and
40.08 seconds. At 10.72 s the placement digest had arrived, but the
ground was still blurred. The first camera sample with resident detail
was at 11.20 s. Pending work reached zero at 12.12 s. The observer
climbed to 350 km, visited another region and returned. Restart
restored wind time at 45.228009 s. Mean brightness of the first visible
frame differed from the settled view by 1.01 levels on a 0–255 scale.

#### The clock jump on a ringed planet

![Frames around the quarter turn on 1224/p5. The second image in the upper row flashes white. The lower row keeps the planet at nearly constant brightness.](figures/ring-exposure.jpg)

The search of 1224 and 10542 selected 1224/p5, an orbit-only body.
The globe uses a reference radius of 69,482,127 m. It supplies no
landing surface. The first run passed all 18 orbit checks despite a
flash between the two recordings. In the full display film, a 56 × 56
patch on the illuminated side rose 83.61 levels above the later Ray
reference during a 25,469.179 s clock change.

The upper row shows Ray 9c5b06d8 and the lower row shows
[Ray 6f4c1ab6](https://github.com/splativerse/ray/commit/6f4c1ab6).
Each row shows the last hold, first change, five samples later and
frame 58. The cold start has no saved gain. On replacement the new
build can reuse gain once with matching ring data, camera and light
strength, allowing up to about a milliradian of orbital drift in the
pole and light directions. Adaptive metering continues immediately.
Peak overshoot fell to 0.39 levels. The unringed 334/p3 control
measured 0.22. At six display samples per second, shorter flashes can
go unseen. No exposure fallback changes the physical illumination.

#### Reproduce the review

Use the [programming guide](../../programs/README.md#inspect-a-gas-envelope)
from the application checkout. Give each journey a new output directory.
The initial discovery used Ray 9c5b06d8 and application c24a247.
The clean replay used application 108274e, Ray 6f4c1ab6, Navigator
a779766, Bodies 8f37c86, Life 7ce673a, Latentverse 25fa836, Structures
74944ea and Events af2bd72. All runs used isolated settings.

```sh
./splat journey revisit --seed 8946 --landing 21.0566954 -27.3623237 --output output/landing
python3 tests/return_light.py output/landing --require-wind
python3 -m runtime.region_metrics output/landing/orbit.jsonl output/landing/revisit-*.jsonl
./splat journey envelope --seeds 1224 10542 --output output/ring
python3 tests/envelope_exposure.py output/ring
./splat journey deck --output output/deck
./splat journey reference --output output/reference
```

The provider survey ran with Life absent, available but unselected,
and selected, using both the native shoreline and a replacement.
Each configuration compared 960 common observations at 40 samples.
All 520 column and envelope records agreed with the terminal.
The two controlled descents each spent 60 recorded samples inside
the layer. The largest step was below 0.048 layer widths. Measured
transmission was 55.16% and 15.89%, against 55.90% and 16.46%
predicted. Both undersides still show vertical streaks. The supplied
columns test optical transport. A generated gas envelope alone
doesn't establish a physical cloud deck at a known pressure.

#### Timing the approach

Here are the 800 × 600 camera samples paired by scene and frame. The
three times in a column give median, p95 and worst in milliseconds.
Memory is peak Ray RSS and resident device memory in MiB. Disk is
allocated MiB for the journey before making review images. Renderer
intervals don't measure physical display presentation.

| Flight | Paired frames | Renderer interval | GPU | RSS / VRAM | Disk |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8946/p3 new landing | 1,006 | 14.96 / 17.55 / 44.48 | 4.49 / 8.59 / 14.82 | 4,504 / 5,038 | 52.0 |
| 5158/p3 flower and adjacent gap | 1,150 | 14.62 / 17.36 / 36.33 | 4.60 / 8.70 / 17.86 | 3,757 / 5,039 | 67.0 |
| 5158/p3 boundary walk | 893 | 14.75 / 17.24 / 30.27 | 4.89 / 8.49 / 13.66 | 3,823 / 5,039 | 52.9 |
| First deck | 502 | 16.66 / 17.10 / 21.45 | 0.59 / 1.04 / 1.20 | 253 / 526 combined | 20.9 combined |
| Second deck | 503 | 16.66 / 17.19 / 20.74 | 0.57 / 1.00 / 1.09 | | |
| 1224/p5 first hold | 43 | 16.61 / 17.14 / 17.52 | 0.72 / 1.47 / 1.49 | 237 / 525 combined | 11.2 combined |
| 1224/p5 second hold | 43 | 16.67 / 17.64 / 18.53 | 1.25 / 1.48 / 1.49 | | |

A recording can skip a slow renderer frame. Across all 3,389 handoffs
bracketed by the 8946/p3 recording, the worst interval was 52.00 ms
between 2.16 and 2.20 s, with 8.29 ms of GPU work. The flower and
boundary flights reached 39.65 and 40.91 ms across all handoffs.
The neighbouring gap remained empty after return. Crossing the page
boundary retained the same nearest plant and fragment.

The eight journeys, including the regional ice comparison, passed 181
checks with 4,761 paired camera samples, plus 60 standalone Cornell
timings. This count includes both orbit controls and the reference
journey. It excludes the additional ridge, mineral and inland runs.

The first standalone run measured 3.40 ms median and 4.49 ms p95.
To check the increase over the [3.64 ms reference](milestone-5.md#lighting-and-detail),
we ran the previous, current, current and previous executables in
that order on the same device with the same geometry. Their p95
times were 3.66, 3.69, 3.69 and 3.68 ms respectively. The larger
difference didn't repeat. No physical display latency was measured.
[Hosted processor checks](https://github.com/splativerse/ray/actions/runs/52619910943)
stopped during compilation with exit 143. The clean local build passed
the distant, canopy survey and forest density tests.

#### Mineral ground at walking height

![At walking height, p5 has pale broken ground and long fragment shadows. The reconstructed moon view is dark and fine grained.](figures/mineral-return.jpg)

We revisited the original p5 coordinates and reconstructed a second
view from the rounded moon HUD. Both 1869 × 1270 framebuffers showed
fragment shadows at a 10.4° light elevation. The two sweeps paired
211 and 229 camera frames. Both completed all recorded checks before
the capture batch exited with status 143. The stills preserve all
1,869 columns. The video encoder crops one column.

* **190/p5** · At −7.3377269°, −28.3366886°, heading 85.36° and
  pitch −30.49°, the walker settled within 2 cm of the reported
  elevation. The page accepted 1,157 placements. At fixed +0.5 stops,
  1.54% of green values were below 48. The earlier material-only trial
  measured 0.09%. The new frame includes long dark shadows from rocks.
  This count can no longer isolate darkening from ground shading.
* **190/p4.m1** · At 23.668°, −156.039°, heading 281.1° and an
  assumed pitch of −73°, the walker settled at −41.0 m, 571.3 m
  higher than the original HUD reading. The page accepted 1,428
  placements. This verifies the current moon rendering at the stated
  coordinates. The original defect on that moon remains unconfirmed.

#### Inland comparison with Milestone 5

The same `./splat journey regions --seed 5158` route began at the
[previous shoreline](milestone-5.md#performance-and-residency).
All 33 checks passed. The inland movie paired all 634 distinct
camera records. Median and p95 intervals were 10.54 and 16.79 ms,
compared with 9.61 and 16.78 ms for the 565 matched samples in the
earlier run. GPU median and p95 rose from 6.85 and 11.12 ms to
6.97 and 12.02 ms. The worst sampled interval was 22.11 ms versus
148 ms previously. The complete handoff log reveals a 47.70 ms
interval between 12.72 and 12.76 s. GPU time there was 8.62 ms.
The earlier recording lacked some timings and the generated
populations have changed. These samples don't establish a speedup.

The current inland run reached 2,967 MiB RSS, 5,039 MiB resident
device memory and 53.1 MiB on disk. Memory sampling and device
accounting differ from the previous release. Including this route,
the mineral sweeps and four sunrise holds brings the review to 238
checks and 6,412 matched camera records. Counts exclude independent
compiler tests, the Cornell timing series and the additional arrival
movie after the inland leg.

### Detail on final approach

![The same patch of grass from two filmed approaches. In the earlier build the first three views show blurred ground. The later build already shows leaves in the first view.](figures/arrival-detail.jpg)

The top row shows [the original flight](#what-came-back-after-orbit)
and the bottom row shows [Ray 7c5e80ee](https://github.com/splativerse/ray/commit/7c5e80ee)
through ordinary `./splat`. Read across at 0, 160, 400, 800 and 1,400 ms
after the camera first came within 25 cm of the surveyed walking pose.
Both recordings reached that point at frame 261, 10.44 s into the film.
It precedes the end of the camera turn and the switch to walking.

| 8946/p3, first sample relative to arrival | Placement digest | Home and small detail resident |
| --- | ---: | ---: |
| Previous main | +280 ms | +760 ms |
| Prioritise pages already requested | +120 ms | +160 ms |
| Prepare the landing branch on approach | −80 ms | −80 ms |

The worker could finish the right page before the renderer could
use it. Each split needs its siblings. During the last 18% of an eased
surface flight, Ray requests one branch of the ground and scatter trees,
including each set of four siblings under a ready parent. A refused
sibling stops that branch under memory pressure. The normal view still
chooses what to display. The extra requests stop with the flight.
No provider changes its placement or stores extra entities in the graph.

All three runs kept the same 6,944 placements and digest. At 25 fps,
events in one slot may still be almost 40 ms apart. A ready page
doesn't guarantee a visible blade. Compare the decoded frames above.
In the normal launcher run 1,003 movie frames matched the camera log,
one repeating a Ray frame. Among the 1,002 unique samples, p95 frame
interval was 17.46 ms and p95 GPU time was 8.41 ms, compared with
17.55 and 8.59 ms before. Peak process memory was 4,529 MiB and GPU
residency was 5,049 MiB. This is one paired flight on one machine.

The 5158/p3 flower and its neighbouring gap passed 35 checks through
orbit and restart. Its first detail was already resident 80 ms before
arrival on both builds. The 8946/p3 flight passed 30 checks.
[Reproduce the comparison and inspect the film](../../programs/README.md#when-does-the-ground-come-into-focus).

#### When did the flower enter the frame?

![The camera dives from the treetops into the grass. A pink flower enters the frame in the fourth view.](figures/short-approach.jpg)

Read across frames 60, 67, 69, 71, 73 and 83 of a separate
[614 m approach on 5158/p3](../../programs/README.md#revisit-a-surface-entity-through-orbit).
The final page and small detail were ready in frame 69. The flower
appeared in frame 71. The camera came within 25 cm of the walking pose
in frame 73, 160 ms after the page was ready.

To check the sudden appearance, project the pink pixels in frame 83
back through the camera poses. With the petals between 50 cm and the
reported plant height of 72 cm, even the lowest projected edge sat
above the picture in frame 70. The camera tilted down another 6° in
one frame and brought the flower into view. This is an estimate of
the outline. Only the rendered image shows which petals were visible.

All 30 checks passed. The recording paired 796 distinct frames and
one repeat with the camera log. The p95 frame interval was 17.08 ms
and p95 GPU time was 9.56 ms. A short flight to an uncached region
under memory pressure is still untested.

### Release criteria

Open work includes broader generated mixtures across seeds, ecological
competition for resources, material supply and wear, weather sources,
continuity under motion and explicit edit persistence. The terrain
guide and learned volume fitting stay offline. A closed overhang still
needs collision and streaming checks. The combined replay above covers the current
main revisions. Repeat affected routes after further changes.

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

Repeat the independent landing and orbit alongside the saved controls
for future releases. Compare the physical queries before and after
restart. Keep the [choice of a generated opening](https://github.com/splativerse/splativerse/issues/39)
for operator review.
