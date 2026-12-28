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

Active goal · [Integration issue #41](https://github.com/splativerse/splativerse/issues/41) · [Work tree #10](https://github.com/splativerse/splativerse/issues/10)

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
