---
contract: adr/v1
kind: decision
verb: add
capability: rendering
basis:
  - precedent: ADR-101
  - precedent: ADR-102
  - operator: aaronsb
    level: directed
    said: "…the general mode is an eased travel experience, possibly magnitudes faster than light speed. but one can just 'snap' to it, which loads all the resources then renders it as soon as possible"
    via: Splativerse design discussion, 2026-12-26
  - operator: aaronsb
    level: guided
    said: "…the velocity becomes a component of how detailed to render as well, and foveal detail is helping reduce compute too."
    via: Splativerse design discussion, 2026-12-26
observable:
  - 'see: Cancel on a bend, preserve the last displayed pose and immediately look around.'
  - 'see: Under load the trip keeps its timing and local detail continues to resolve after arrival.'
agent:
  name: codex
  model: gpt-6
considered:
  - operator: aaronsb
    said: "for the travel sketc, ray should protect the view and let the destination fnish refining after arrival"
    via: Splativerse design discussion, 2026-12-26, after viewing the turn and arrival sketch
    covers: [arrival]
status: proposed
date: 2026-12-26
deciders:
  - Aaron Bockelie
related: [ADR-101, ADR-102]
---

# ADR-103: Use camera trajectories to schedule rendering and generation

## Summary

Navigator plans a cancellable flight and shares predicted camera views. Ray protects the current view. The host and Ray use spare capacity to prepare what will soon matter, even if it is behind the camera today. A late destination finishes refining after arrival.

Prediction spends memory and risks doing work the observer never sees. The scheduling policy is **reversible**. Dropping all predictions must still leave a working renderer and the same route, world and observer.

*Confident (arrival):* When capacity runs out, should Ray protect the current view and let the destination finish refining after arrival?

**Inversion.** Waiting for full detail gives generation control over travel time. Drawing only what is visible now loses the advantage of knowing the destination. Keep the current view usable and let preparation run within the remaining budget.

## Context

A planet may occupy four pixels now and fill the screen in seconds. A nearby object may fill a corner for two frames and disappear. They need different answers to “how much should we draw?” and “when should we start preparing it?” The same problem occurs turning toward a gem in a room.

Ray already budgets some expensive light queries. A planned camera path adds information about future demand. These rules propose how to use it. The figures are design sketches. No performance gain or fully prepared arrival is assumed.

## Decision

### Commit to a destination, keep the actual pose

Resolve the [address and view](ADR-102-keep-observer-addresses-independent-of-travel.md) before moving. Browser selection alone never initiates a flight or destination render.

| Operation | What the observer sees | Work to keep |
| --- | --- | --- |
| `go` | Default eased flight from the displayed pose to the requested view. | A coherent view at every point, plus bounded preparation ahead. |
| `snap` | Keep the old view until resources required for the first coherent destination frame are ready. Switch directly as soon as that frame can be presented. | Prepare the destination without intermediate views. On failure retain the original pose and explain the error. |
| `stop` or Esc | Immediately return control at the last displayed pose, including mid-turn or in a void. A pending snap leaves the original view intact. | Withdraw the forecast, keep valid local results and refine here. |

The transition owns a travel clock and a destination. The observer owns the actual pose. Arbitrarily fast travel consumes presentation time. It never advances simulation time by distance travelled or implies a light travel delay. If the simulation clock runs independently, evaluate moving anchors at the corresponding simulation instant and revise the approach as needed.

### Blend movement and gaze

For a destination behind the observer, begin a gentle turn and translation together. Accelerate as the camera aligns, look a little way along the curve, then decelerate and blend into the requested final orientation. The shaded wedges show predicted views. The narrower bands show where to favour detail.

![A right-facing camera curves back left toward a target. The flight can stop anywhere. A destination outside the initial view can already receive preparation work.](figures/ADR-103-flight.svg)

- Plan a smooth path, such as a piecewise spline, with a separate orientation curve. Limit angular speed and acceleration. Preserve a stable up direction through reversals and near zero speed. Respect known clearance bounds and ease into any local horizon. A chosen camera path need not be a physical orbit.
- Use continuous displacements across a periodic seam. Choose the nearest periodic image at planning time, then keep that route continuous. Compute and rebase segments in local frames to retain endpoint precision. Never interpolate two enormous, wrapped coordinates as ordinary floats.
- Stop at the pose actually shown, even when preparation is several views ahead. Change of destination starts a new plan there. Preserve the departure breadcrumb for a return visit. In empty space use the spatial frame.

### Publish a bounded forecast

Navigator supplies a plan revision and a bounded sequence of predicted views. Each sample gives a presentation time, corresponding simulation time, reference frame, position, orientation and projection including field of view. Include the destination even when intermediate samples cover only the next bend. Send changes when the route, clock or projection changes. Free look and standalone Ray can supply the current view alone.

The host queries the spatial index for the regions swept by those views. Sample turns closely enough to cover the gaps or expand the bounds conservatively. Deduplicate by instance and requested representation. Ask module providers for progressively finer data, costs, dependencies and validity. Keep graph evaluation outside Ray's tracing loop. Ray receives local representations and camera samples and owns rendering, acceleration structures and localized ray tracing.

### Rank drawing and preparation separately

| Work | Inputs to its priority | Example |
| --- | --- | --- |
| Draw the present view | Projected size and error, predicted pixel motion, visibility duration, distance from the focus region and cost. | Keep a moving silhouette continuous. Reduce fine shading on a peripheral object about to leave. |
| Prepare future views | Earliest useful time, expected cost including transfer and dependencies, likely visible benefit and confidence in the route. | Start the distant planet's expensive terrain work while it still renders as a point. |

Use screen motion, including rotation, depth and object motion. High travel speed alone says little about a distant object straight ahead. During guided flight concentrate samples near the direction of attention and taper smoothly into the periphery. Treat the centre as an estimate of attention. Preserve peripheral coverage, important occluders, unresolved light and stable transitions between levels of detail. Restore normal priorities when guidance ends.

1. Reserve CPU time, GPU time, transfer bandwidth and resident memory for the current view and interaction. Keep a coarse representation available even during cruise. A missing result cannot establish empty space.
2. Use measured headroom for bounded batches. Resolve cheap dependencies far ahead, then generate regions, prepare assets, transfer data and build local acceleration structures as their deadlines approach. Admit work early enough to cover its estimated remaining cost. Cap both queued and resident speculative work.
3. Reclaim unused detail behind the observer before evicting current coverage. Keep current visibility, nearby hits, reflections and changing lighting responsive. If the budget shrinks, drop speculative work first. Keep the planned arrival time and continue refinement in place.
4. On cancellation or replanning, invalidate old requests by plan revision. Do not let late completions move the camera or replace the current view. Reuse a completed asset only if its actual dependencies still match, including reality, generation and provider revisions, identity, detail, time validity and relevant lighting or transform inputs.

### Use startup time before a destination is known

Start with a small, optional read-ahead of compiled shader files while the session opens. Ray's build produces SPIR-V. The operating system can cache these files before a graphics window exists. Ray owns Vulkan pipeline creation because the device, scene and specialization settings affect the result. Defer speculative pipeline compilation until those inputs are known and timing shows that it will shorten the first visit. Measure cold and warm time to the prompt and first usable frame separately. A cache miss or failed hint must leave browsing available.

### Reuse recent views when motion permits

Preparation looks ahead. A second, optional optimization uses quiet frames to cache directions around the observer for pans and small movements. Start with a wider view. Refresh sections of a cube map only if the extra coverage earns its cost. Keep original linear radiance, source pose, projection, age and depth or layer information where available.

For a turn at a fixed eye, resample valid directions directly from the source. For translation, reproject only where depth or a conservative parallax bound keeps projected error small. Prefer distant layers. Draw newly exposed regions, nearby geometry and uncertain samples afresh. Crossfade a valid estimate into the new render only while visibility agrees. Never feed a warped image back as the next source.

Expire history on incompatible scene revisions, cuts, excessive motion, age or changed illumination. Moving water, clouds and shadows need their own validity checks. Reject uncertain history immediately. A cached pixel cannot supply a physical hit or a graph fact. Keep this optimization independently switchable until comparisons justify its memory and refresh costs.

## Consequences

Use the same trajectory with prediction off and on. Compare frame-time spikes, time to usable destination detail, peak memory and work discarded on cancellation. A faster arrival that stalls the current view fails the decision.

- Try a turn toward an object behind the camera and cancel mid-turn. Check pose continuity, immediate free look and rejection of a late completion. Repeat across a seam with no nearby anchor.
- Limit preparation capacity during an approach. Confirm arrival on schedule, a coherent first view and subsequent refinement. Verify snap skips intermediate generation and leaves the old view intact on failure.
- Compare a stationary pan and a small translation against fresh renders. Inspect sharp edges, disocclusions, moving cloud shadows and water for trails. Check a local reflective scene with prediction disabled to protect standalone Ray.

## Alternatives considered

A straight line with an immediate camera reversal is simple but creates an abrupt turn. Slowing down to hide late generation makes the same trip depend on hardware and cache state. Prefilling an entire cube every frame spends work on directions the observer may never see. Bounded forecasts and independently validated history let us measure each trade separately.

## References

- [Ray's design for estimating and refreshing light queries](https://github.com/splativerse/ray/blob/61138cc/docs/adr/ADR-016-good-enough-now-exact-later.md) describes the existing motivation for bounded local work.
