---
contract: adr/v1
kind: decision
verb: add
capability: rendering
basis:
  - precedent: ADR-104
  - precedent: ADR-105
  - precedent: ADR-106
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: Clear reproduces the existing disc and camera output with no extra passes.'
  - 'see: A moving cloud gradually reveals glare with a stationary camera.'
  - 'see: Droplet drift changes direction with relative motion even at constant gaze.'
status: proposed
date: 2026-12-29
deciders:
  - Splativerse maintainers
related: [ADR-104, ADR-105, ADR-106]
---

# ADR-111: Offer optional observer optics

## Summary

Let each explorer choose the response of the instrument they look through.
Keep **Clear** as the default. Opening the same scene with another profile
leaves the light on the ground, the weather and the readings of other
observers unchanged. This proposal extends [shared camera settings](https://github.com/splativerse/splativerse/issues/35).

## Context

Hold a camera on a star behind moving clouds. First the cloud edge
brightens. A narrow opening admits a little direct light. As more of
the disc emerges, a veil may spread over the view or a lens reflection
may become visible. A camera pointed at bright cloud after the star sets
should still see the cloud without a phantom star.

## Decision

Propose **Optics & Light** in the existing Light tab. Keep a single set
of camera settings behind Navigator, the terminal and Ray. Show the
active observer and distinguish scene inspection from camera edits.

| Section | Question it answers | Controls or readings |
| --- | --- | --- |
| Light | What illuminates this place? | Source, incident spectrum, atmosphere and occlusion where known |
| Spectrum | Which wavelengths am I viewing? | Existing editor, saved mapping, applied mapping |
| Camera | How is the image formed? | Focal length or field of view, focus, aperture and exposure where supported |
| Optical effects | What does the observer see through? | Clear, Eye or Lens, strength, independent wet surface switch, momentary comparison with Clear |

Start with a soft veil in **Eye** and one small set of internal reflections
in **Lens**. Keep Eye separate from the existing `eye` spectral mapping and
automatic exposure mode. Later lens profiles could describe coatings,
ghost size and tint, aperture spikes or streaks. Glare around extended
highlights can use a separate bloom response. Show only supported choices.
People who prefer a clean view can disable each effect or bypass the module.
Keep wetting off by default, even with a lens profile.

```mermaid
flowchart LR
    World[Providers at observer and epoch] -->|medium and relative velocity| Wet[Optional lens surface]
    World --> Scene[Ray scene lighting and visibility]
    Scene --> Meter[Existing exposure meter]
    Scene -->|visible direct light| Response[Optical response]
    Session[Observer and selected profile] --> Response
    Session --> Wet
    Scene --> Image[Camera image]
    Response --> Image
    Wet --> Image
    Image --> Display[Display transform and HUD]
```

The optics module supplies profiles and declares the inputs each needs.
Ray advertises supported operations and executes local image work.
The session persists the requested profile. Report the applied profile,
bypass reason and effect strengths with the recorded camera. Missing
capability falls back to Clear and keeps the request inspectable.
Leave raw scene measurements, picking, shadow maps and exposure metering
upstream. Keep UI and diagnostic overlays legible after compositing.

### First measurement · a moving cloud edge

Ray's [sky](https://github.com/splativerse/ray/blob/99ca9471/shaders/includes/field/air.glsl)
already separates the primary disc. Its [splat resolve](https://github.com/splativerse/ray/blob/99ca9471/shaders/splat_resolve.comp)
combines the packed disc contribution with
[cloud transmission and solid coverage](https://github.com/splativerse/ray/blob/99ca9471/shaders/includes/display_curve.glsl).
Use this as a starting point on that path. It is already exposure-scaled.
Do not apply exposure or cloud attenuation twice.

1. Reduce the visible direct contribution over the projected disc before
   display compression. Weight partially covered samples by area and
   account for pixel solid angle when the field of view changes. Preserve
   colour. A single centre ray would switch the entire effect on halfway
   through a reveal. A clipped white pixel would lose the rise in intensity.
2. Drive a bounded, gradual response from that signal. Try a small lookup
   texture for the veil and a few analytic ghosts aligned with the optical
   centre. Budget by affected pixels. Keep the reduction on the GPU. Verify
   the colour space and blend point on each supported render path. Do not
   assume every path exports a linear image or independent discs.
3. Compare the unfiltered signal first. If sampling causes sparkle, test a
   short time-based filter. Drop stale light immediately on full solid
   occultation, scene cut, seek or profile change. Never use a screen
   coordinate alone to invent light from a hidden or unobserved source.

Repeat a fixed-exposure crossing in both directions with Clear, Eye and
Lens. Record disc contribution, effect intensity, visibility, exposure,
camera and frame timings. Compare covered, partly exposed and clear holds.
Check a ridge, a bright cloud with no disc, a turn across the frame edge,
two exposure settings and a standalone lamp. Only claim additional sources
once each can supply its own visibility. Repeat with automatic exposure to
check for pulsing. Record median and p95 GPU cost against Clear.

### Second measurement · through liquid cloud

Model a thin virtual surface ahead of the observer. Ask the local medium
provider for condensate phase, liquid amount, validity, frame and flow.
An optical depth alone cannot establish liquid contact. Leave a dry lens
dry on unknown input, in vacuum and in an ice-only or dust layer. If a
provider supplies liquid and relative motion, estimate arrivals from
intercepted flux and the exposed face. Limit the number of beads. Existing
drops may drain after exiting the cloud.

Use the current projection to map **relative travel** into image space.
For a first perceptual approximation, let `p` be a normalized lens position
relative to the optical centre, `v` the observer velocity minus local flow
in camera axes (right, up, forward), and try a drift proportional to
`v.forward * p - v.xy`. Cap the result and integrate over elapsed time.
Forward travel spreads drops out from the vanishing point, strafing carries
them across the lens, and reverse travel can draw them inward. A projected
gravity term can pull slow beads down. Pure head rotation should not
create translational flow. Reuse the foveal coordinates only when their
origin agrees with the projection. Looking away from the direction of
travel must leave the motion cue intact.

This is a visual approximation of wet glass. Compare a short seeded
crossing with the effect on and off, then strafe, stop, look sideways,
back up and exit. Verify bounded lifetime, no buildup at the centre,
no wet HUD, immediate bypass and clean state on discontinuous travel.
Avoid simulating a full fluid surface until measurements justify it.

### What runs on main

[Ray 2f1cd776](https://github.com/splativerse/ray/commit/2f1cd776)
and [Navigator 626b775](https://github.com/splativerse/navigator/commit/626b775)
ship [three profiles and two switches](../../../programs/README.md#adjust-the-observer).
The first implementation uses the visible primary disc on the landscape
splat path. A small reduction drives the display pass. Clear skips the
reduction. Shared shader code and buffer bindings remain. Separate
strength controls, additional sources and calibrated optics remain open.

The integrated run checked profile changes, a turn away, a cloud view,
independent switches and scene replacement. The live clock reported
8–13 intermediate frames per measured update. Two standalone movies
matched 13 camera samples to 123 overcast frames and 230 lake frames.
In cloud the liquid estimate reached 0.637. Leaving the lake produced
beads that drained over the next few seconds. The estimate comes from
local optical density or immersion. Individual puff animation and a
physical film model remain outside this approximation. A quantitative
moving-edge sweep remains open. [Local sound](ADR-110-observe-local-sound.md)
can use the same contact estimate with the visual effect disabled.

## Deferred proposal for close focus

The prairie experiment let an observer inspect a flower and pull focus
to the hills. Keep the clear view available. A future design could
offer manual distance in metres and optional tracking of a selected
subject. Hold the last valid depth during occlusion or eviction. Reacquire
the same identity or wait for an explicit new target. Keep aperture,
focus, exposure and field of view separately controllable.

The sandbox used a depth-aware filter. Compare it with broadening
projected splats outside the focal plane only if this work resumes.
Check brightness, halos, foreground occlusion and frame pacing at full
resolution. A focus change must preserve identity, picking, the clock
and physical shadows. This experiment adds no production controls.

## Consequences

Profiles and wetting can evolve independently. Aim to avoid extra allocation,
shader preparation and dispatch in Clear. Capture the raw and presented views
for comparison. A missing input is a reportable limitation of an effect.

## Alternatives considered

A fixed screen sprite follows the star behind an obstruction. A full
optical ray trace through lens elements makes an expensive first test.
Measure a small response model before committing to more detail.

## References

- [Camera and lens work](https://github.com/splativerse/splativerse/issues/35)
- [Current Light editor](https://github.com/splativerse/navigator/blob/677bb31/line/README.md#mappings)
