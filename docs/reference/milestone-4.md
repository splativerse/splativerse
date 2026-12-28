---
id: 01.005.R
domain: world
mode: reference
related:
  - "[[ADR-102]]"
  - "[[ADR-105]]"
  - "[[ADR-106]]"
  - "[[ADR-107]]"
  - "[[ADR-108]]"
aliases: []
---

# Milestone 4 · Honest procedural generation, objects on surfaces and motion

[Replay and measured limits](#reproduce-the-integrated-route) · [Integration issue #41](https://github.com/splativerse/splativerse/issues/41) · [Work tree #10](https://github.com/splativerse/splativerse/issues/10)

## Goal

Discover a generated coast through a bounded search, inspect a mixed community in Standpoint, walk from wet ground into a forest and watch the sun set and the stars rise. Fly out, hold an inertial view as the body turns, then return to the same site and time. Repeat the surface checks on an airless mineral world and an ice world without Life. Explain every observed difference through provider data, an explicit approximation or a recorded defect.

## 1 · Honest procedural generation

**Question** · Can we explain why this place exists and reproduce it without a privileged seed?

- [Save the query and results](../../programs/README.md#save-and-review-a-generated-search) with bounds, provider revisions and truncation. [Scalar predicates](https://github.com/splativerse/latentverse/issues/4) now support the convergence check. Inspect a match, open it or travel when a route exists, then [pin it](https://github.com/splativerse/splativerse/issues/38) and restart. Keep startup, resume and authored content separate.
- Reconcile stellar inputs, pressure, surface temperature, material phase, clouds and local water availability. Distinguish unknowns, measured zero, inapplicability, unsupported inputs and substitutes. Vary pressure at fixed terrain and illumination. Prove a liquid coast can remain sterile.
- Give an inhabited world a bounded [species pool](https://github.com/splativerse/life/issues/2). Use underlying Standpoint fields to weight regional abundance. Carry identity through transitions, with dominant species, understory, gaps and rare patches. Compare similar climates on different worlds. Map resolution, camera motion and generation order must leave individuals unchanged.
- Review [a generated starting world](https://github.com/splativerse/splativerse/issues/39) visually before changing defaults. 17305/p2 is a candidate. Preserve 190, 278, 1797, earlier saves and the anchored Cornell meadow.

**Exit check** · Run the same query twice, revisit a matched footprint after restart and explain both inclusion and rejection. Compare the graph, map, survey and Ray's actual inputs at matched times. A different seed must produce a distinct population without changing the rules.

## 2 · Objects on surfaces

[Run the recorded coastal walk](../../programs/README.md#walk-inland-on-a-generated-coast). The [placement contract](../architecture/world/ADR-108-resolve-surface-populations-before-choosing-render-detail.md) separates patch membership from mesh choice, terrain contact and what Ray submitted. This first patch covers 176 m. [Mineral and frozen controls](../../programs/README.md#compare-mineral-ground-and-frozen-water) exercise a separate provider with Life absent, including filtered fines at walking height. The forest beyond the patch and distant aggregation remain open.

**Question** · Does the same patch make sense from orbit, at eye level and under a dropped light?

- Isolate [walking-height blur, facets and dark patches](https://github.com/splativerse/ray/issues/127) on p5 and the reported p4.m1. Compare unlit color, shading normals, support and visibility. Keep a forest floor as a second control.
- Use bounded, deterministic contributions. A tuft produces blades, a stand contributes litter, an outcrop supplies blocks, gravel and fines. [Mineral and frozen substrates](https://github.com/splativerse/bodies/issues/8) can expose different fracture, deposition and sublimation behavior. Distinguish exposed ice, coatings and inclusions. Avoid wind-driven transport in vacuum.
- Register independent [water-dependent Life modules](https://github.com/splativerse/life/issues/3). Exercise aquatic phototrophs, lichen associations, mosses, herbs and tall vascular forms. Vary hydraulic lift, flow losses, gust loading and anchorage independently. Compare a late-branching pole with a branching crown. Preserve the [scientific and ecological distinctions](https://github.com/splativerse/life/blob/5c56d75/SURFACE-LIFE.md). Leave other biochemistries for later.
- Extend [the tree renderer's projected detail selection](https://github.com/splativerse/splativerse/issues/40) to instances, splats, aggregates and filtered cover. Skip unnecessary stages. Preserve coverage and stable placement across tile boundaries. Physical support, occlusion and reflected rays have independent needs.

**Exit check** · Walk a transect in both directions, stop, change the lens and place a light. Check wet margins, canopy, clearing, stone and ice. Inspect shadow motion, contact and reflections. Compare two materials with the same base color. Remove Life and repeat on frozen ground.

## 3 · Motion

**Question** · At a given time, do the observer, ground, sky, neighbors and shadows agree?

[Motion #42](https://github.com/splativerse/splativerse/issues/42) extends the [paused clock](../architecture/world/ADR-107-resolve-the-session-at-a-paused-epoch.md). Providers own motion. The observer has a pose in a chosen frame. Ray draws relative to a nearby origin. For a surface view, keep nearby geometry in body coordinates and transform the sky and distant objects. In inertial flight use the same relative transforms to see the body rotate. Track position, orientation and aim independently.

```mermaid
flowchart LR
    Clock[Session time and rate] --> Frames[Provider transforms over a bounded interval]
    Observer[Observer frame and pose] --> Adapter[Local render adapter]
    Frames --> Adapter
    Frames --> Map[Navigator and sampling]
    Adapter --> Local[Resident local geometry]
    Adapter --> Sky[Sky orientation, nearby bodies and lights]
    Local --> Image[Ray frame at one instant]
    Sky --> Image
    Image --> Check[Confirm pose, time and applied inputs]
    Check --> Pause[Pause, survey and save]
```

### Input sampling and camera response

[The live coastal replay](../../programs/README.md#measure-input-at-different-clock-rates) measures walking and looking under five clock settings. The private display gives a camera sample and GPU timings. Physical presentation still needs a separate measurement.

- Start from [Ray’s existing pointer batching and optional easing](https://github.com/splativerse/ray/blob/081cce49/docs/scene-controls.md). Accumulate relative motion once per frame, preserve button and key transitions, and integrate held controls using real elapsed time. A paused, accelerated or reversed world clock must leave the operator in control. Provider updates must never pace camera input.
- Replay the same timestamped mouse-look sweep, orbit drag, walk and flight at different input rates and render cadences. Include short taps, direction reversal, a sudden stop, a slow frame and a switch between attached and inertial views. Compare final heading, orbit radius, distance and stopping behavior in the chosen frame. Compare easing off and on.
- Match input receipt, camera application, GPU completion and presentation by frame ID. Report median and p95 input age and presentation delay, missed or repeated frames and any drift after release. Separate synthetic timings from [physical display measurements](https://github.com/splativerse/splativerse/issues/22). Record missing feedback explicitly.

### Frame and lighting updates

[The moon journey](../../programs/README.md#compare-frames-at-a-moon) checks three observer frames across signed steps and restarts. Translating follows the centre in fixed axes. Inertial holds a pose relative to a fixed system origin. Both currently require paused steps. A moving primary in a binary cannot supply that fixed origin.

[Record a sunset and rewind](../../programs/README.md#watch-the-same-coast-through-sunset) to compare confirmed endpoints with short interpolated intervals. The optional interval reduces large steps. Some frames still hold their prior sky while the next sample is resolved.

- Compare attachment to a spinning surface, following a translating center without spin, and holding an inertial pose. Include a moon and a nested local frame. Preserve the observer pose through frame changes. Evaluate the full chain at one time.
- Test bounded interpolation at render cadence between provider samples. Rotate the lookup direction into the fixed star catalog. Include translation for finite bodies. Resolve each illumination source. Enforce a validity interval and hold the last coherent state when data runs out. Discard stale updates on reversal, seek, scene change or failure.
- Profile before selecting an update policy. Separate light uploads, map generation, acceleration structure builds, GPU execution and presentation. Refresh costly caches by measured error and budget. Verify actual geometry changes still trigger rebuilds. A stationary camera with only changing light is the first isolation case.
- Compare paused, 60×, 600×, 3600× and reverse playback. Measure directional error against exact samples, repeated frames, shadow lag and frame-time percentiles. Report step size in pixels for the current lens. Separate preview sampling rate from simulated speed and rendered cadence. Publish the tested operating range per device. Report unavailable presentation measurements.
- Pause at an intermediate instant and compare the full resolved state with the last displayed pose. Restart and reverse through zero. Reversing the sampled world clock need not undo interactive local physics or edits.

**Exit check** · Repeat the same camera sweep with time paused, accelerated and reversed. Check for lost input, overshoot and added latency during shadow refreshes. At a quarter turn, compare star separations, one identified direction, the light, moon, observer and shadows against exact samples. Include a binary and a long lens. Review video across pause, reversal and a change of attachment. Explicitly record discrepancies.

[SpaceEngine's camera bindings](https://spaceengine.org/manual/making-addons/scenario-scripts/) illustrate the difference between following translation and matching surface spin. [NAIF's frame transformations](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/cspice/pxform_c.html) provide a reference for mapping orientations at a stated time. No external simulator or ephemeris library is required.

## Delivery and ownership

Start with site identity, sample validity, frame and time contracts and baseline recordings. Run generation, local surface detail and motion work in parallel once those interfaces agree. Integrate first on a single generated shore. Then substitute the sterile, mineral, ice, second world and standalone geometry controls.

Latentverse owns resolution. Independent providers supply physical facts. Adapters translate samples to advertised capabilities. Ray keeps graph traversal out of the render loop. Navigator explains observations. The application coordinates the session and automated journeys. Check a habitat without Bodies, headless samples without a renderer or UI, optional module absence, failed required registration and standalone Cornell tracing.

Keep linked issues, the programming guide, contributor instructions, architecture records and the work tree current. Preserve branches and reference builds. Verify compatible main revisions from fresh checkouts with the standard launcher. Retain input scripts, recordings, telemetry and a short visual review. Compare local tracing cost, first usable frame and revisits with the previous milestone, including the existing 5–10 second startup target. Record device, resolution, cache state, limitations and unresolved defects.

## Reproduce the integrated route

The combined route and no-Life control used these revisions on main. The walk uses
a retained GPU driver shader cache and an isolated observer profile.
Give each run a new output directory.

| Application | Latentverse | Bodies | Life | Navigator | Ray |
| --- | --- | --- | --- | --- | --- |
| 6c1889a | 7d9cd4d | 6e855b7 | 5ae3bb3 | 463e6bc | 6cc13f6 |

Use the [sibling build](../tutorials/meadow-to-moon.md#build-the-siblings).
Clone Life alongside Bodies. From the directory containing the checkouts,
run the commands below after building the base projects.

```sh
gh repo clone splativerse/life life -- --branch main --single-branch
cmake -S life -B life/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build life/build --parallel 8
cmake -S bodies -B bodies/build -DLIFE="$PWD/life"
cmake --build bodies/build --parallel 8
cd splativerse
SPLATIVERSE_CLOCK_BLEND_MS=148 ./splat journey coast-orbit --output "$PWD/output/walk-1"
python3 -m runtime.coast_compare --journey output/walk-1 > coast.json
```

The [programming guide](../../programs/README.md#walk-rewind-fly-and-return)
identifies the contacts, camera cuts and files to inspect. Use
`./splat journey frame-step` for the moon restart,
`./splat journey coast-input` for the walking control and
`./splat journey flight-input` for right drag and flight. The [fragment
control](../../programs/README.md#compare-mineral-ground-and-frozen-water)
uses a separate Bodies build with `-DLIFE=`. Keep the ordinary opening,
saved worlds and the Cornell meadow available for comparison.

### Replay results · 28 December 2026

| Journey | Checks | Seconds | Observation |
| --- | ---: | ---: | --- |
| `coast-orbit` | 63 | 187.41 | Nine surveys, one placement file. Final position 1.10 cm from the start. |
| `fragments` | 10 | 36.79 | At +800 m Ray retained 138 of 588 mineral and 149 of 597 ice pieces. All others were below a pixel. |
| `frame-step` | 25 | 20.66 | The moon moved 144.4 km relative to the inertial observer over a 20 s step. |
| `coast-input` | 31 | 88.09 | Ten matching turns. No creep after stopping. |
| `flight-input` | 25 | 45.86 | Orbit, reversal and braking under two easing settings. |

The last three controls used the same release series before the
optional grain layer. The combined journey and fragment comparison
ran after the final rebuild. Both used fresh sibling clones.
The four Ray clips on the coast had 2,251 video frames with matched
samples and 13 repeated source frames. The six fragment clips
had 646 matched samples. A repeat can occur when the recorder holds
the latest completed render. Use the display movie for the whole
sequence, including changes of scene and restart.

Look for the waterline about 40 m east of the starting point.
Moving inland, canopy cover rises from 4.3% in the clearing to
14.2% in the grove about 32 m west of the start. The lamp is visible
among the trees. The sky warms and darkens, then brightens on rewind.
There were 41 forward and 43 reverse observations. The surface
view is still bright at dusk. The separate above-cloud recording
isolates star motion. After the camera correction the terrain stayed
visible through ascent. Earlier recordings put the optical axis
15.1° above the geometric horizon. The corrected peak was 4.1°.

### What the measurements mean

The bounded search through 20,000 systems selected 17305/p2 by its
distance from 9.81 m/s² among the established matches. It has 9.24 m/s²
surface gravity, 1.35 bar, mean temperature 293.9 K, 1.066 times Earth's
irradiance and a 34.36% liquid reference sea. The current scenario
requires a minimum age of 0.5 billion years and uses a 0.5 occupancy
fraction among eligible worlds. This world's age is 2.76 billion years
and its draw is 0.254. These are scenario assumptions. The sterile
control 9354/p6 also passed the physical filter and drew 0.966.

The [growth controls](https://github.com/splativerse/life/blob/5ae3bb3/tests/growth.cpp)
separate water transport from support. With 150 kPa available the tall
test stem falls short by 65 kPa. Dropping gravity to 5 m/s² gives it
35 kPa of margin. Increasing air density to 2.4 kg/m³ in the mechanical
control overloads the roots by 600 N·m while the stem still has
400 N·m to spare. The proxy meshes illustrate viable stages. These
test loads are assumed independently of local weather measurements.

The scene uses a 6,371 km reference terrain radius and rounded sea
fraction of 0.34. The physical radius is 0.921 Earth radii. Ground
contact comes from Ray's terrain. The map cell and seasonal conditions
have much coarser support. At the coast the eight-metre survey estimates
16.3% ground cover and 4.3% canopy. At the same centre a 100 m survey
estimates 21.5% and 6.3%. On 5158/p3 the smaller survey finds a different
pool, 84.9% and 43.4% respectively. The sterile site has zero terrestrial
cover. An inundated centre has no terrestrial observation.

On the 17305 patch, the independent terrain probe rejected 143 wet roots
out of 10,726 supplied. Ray omitted another 4,429 small meshes for tile
capacity and retained 336 trees and 5,818 grass clumps. The renderer
uses estimated growth stages to scale stock assets. Crown area, grass
blades and projected litter do not reproduce all inferred cover. The
population ends at the edge of a 176 m square. The return check compares
the resource identity, contact, pose and actual sampled community.

### Controls and limits

- A standalone station habitat exercises cover, growth and placement
  through Life without Bodies. In a separate controlled habitat, cooling
  from 294 to 280 K reduced canopy from 39.6% to 5.1% within the same
  pool. Changing only the world gave 60.4% canopy at the original
  temperature. Dry and sterile samples each gave zero, while missing
  moisture information gave an unknown result.
- The mineral and frozen controls use
  local light and ascent with Life absent. Chips and blocks use angular
  proxies. Fine grains use a filtered material and the frozen scene
  still uses the nominal radius. There is no particle collision model for the chips.
- Body-fixed surface playback updates the angular sky, primary light
  and finite sphere positions. An independent 9,298-star quarter-turn
  capture on Cube agreed with a newly loaded endpoint to within one
  code value per RGB channel. Preview updates can hold the previous
  sky between samples. The 148 ms interpolation setting is experimental.
  Shadow age and multiple moving light sources remain unverified.
- The terrain flight and globe are two representations with distinct
  cameras. The globe can look different from the terrain map. In live
  focus playback only the selected sphere and its light follow the
  camera. Translating and inertial modes currently require paused steps.
  The moon camera survived restart even when Navigator reopened at the
  parent system. Auto exposure can settle to a slightly different value.
- The private display measured input, frame handoff and GPU timings.
  It could not measure physical scanout. The orbit comparison returned
  within 0.000001° at 40 and 240 Hz with easing off and at 12 ms.
  A timed out-and-back flight missed its starting point by up to 0.36%
  of the outward distance. No continued movement above 1 µm was observed
  after the 2.5 s braking interval.

### Local tracing

A standalone 800 × 600 comparison used an RX 7900 XTX, virtual KWin,
identical scene files and separate empty shader caches. Both builds had
5,217 plants in the local ray tree and 15,673 in splats. The comparison
predates the new optional small mesh sampling policy. The stock scenes
do not request it. The reference compiler flags were unavailable.

| Measurement | Ray 081cce49 | Ray 79bcbc1 |
| --- | ---: | ---: |
| First forest handoff, cold | 10.795 s | 8.596 s |
| First Cornell switch, cold | 22.701 s | 15.228 s |
| Forest restart, warm | 4.499 s | 4.409 s |
| Cornell switch, warm | 102 ms | 130 ms |
| Median forest GPU time, 90 settled frames | 10.727 ms | 10.541 ms |
| Median Cornell GPU time, 90 settled frames | 3.730 ms | 3.584 ms |

The cold geometry switch still takes longer than ten seconds. Shader
preparation accounted for about 13 seconds. A single pair of runs cannot
establish a speed improvement.

### Clock and input budget

The deterministic input replay covered 96 combinations at 30, 60 and
144 frames per second with 125 and 1,000 Hz reports. This isolates the
controller. The window tests below use actual key and pointer events on
a private desktop. Right-drag and flight used both immediate response
and 12 ms easing, with time paused and at −120×. The first attempt to
run the second flight window coincided with relinking Ray and failed
to launch. The measurements use the completed build.

The walking control used 40 and 240 Hz pointer reports on virtual
Xwayland at 800 × 600, with paused time and rates of 60, 600, 3600 and
−3600. Each sweep turned 13.751°. Outward walks were 0.973–1.031 m.
Return error was at most 5.19 cm and there was no measured drift
after stopping. Across those ten legs the p95 delay from the first
event in a batch to its camera sample ranged from 14.18 to 15.63 ms.
Sample to frame handoff p95 ranged from 4.73 to 8.42 ms. These are
separate distributions. Neither measures display scanout.

On an earlier 416× coast sweep with the 148 ms preview, the p95
projected light step at image centre was 3.85 pixels per provider
update and 0.48 pixels per rendered step. Of 1,250 frame intervals,
445 held a sample, two exceeded 33.3 ms and one direction mismatch
occurred on reversal. Frame interval p95 was 17.17 ms, GPU p95
6.61 ms. This explains why the preview is still optional.

The RTX 4060 Ti control used a fixed 1280 × 720 forest view, an
authored light rotation and no graph traversal. At 600× and 4 Hz it
received 16 updates in four seconds and the median step was 0.625°.
At 60 Hz it received only 25 replies in the same time. Median GPU
time stayed near 13 ms in both cases. Raising the request rate alone
doesn't make the light move smoothly. In a separate p5 moon sweep,
the crescent centre returned to within 0.08 pixel of the reference,
with up to 26 code levels of variation along its edge.

### What happened to the dark cells

At the reported 190/p5 stance the ground-hit probe found continuous
terrain. Direct visibility stayed high over dark regions. The large
procedural slopes turned the shading normal away from the low star.
Nearest-site material noise added visible cell edges. On Cube, filtering
and limiting those slopes reduced the fraction of settled pixels with
green below 48 from 6.883% to 0.156%. The same statistic under p12 trees
changed from 64.101% to 64.058%. Genuine tree shadows remained. The
reconstructed p4.m1 site landed at −41 m instead of the reported
−612.3 m, so that particular moon report remains open.

In the new fragment controls each 40 m square reports a mean area
fraction for fines. Mineral ground provided 19.53% and frozen water
13.86%. Under a 180 mm lens a pixel at the ground covers about 0.40 mm.
The shader modulates the surface normal and colour at grain and cluster
scales and fades each band towards its mean as the footprint grows.
A regular grid was visible in the first close-up. Varying the sampling
coordinates within the patch made it less conspicuous. Some rippling
remains. The ice reads dark under its local illumination. These are
illustrative materials. The diagnostic does not establish mineral
composition from colour.
