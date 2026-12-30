---
id: 01.009.R
domain: world
mode: reference
related:
  - "[[ADR-110]]"
  - "[[ADR-109]]"
aliases: []
---

# Milestone 7 · Atmosphere thickness, light and sound

[Proposal #50](https://github.com/splativerse/splativerse/issues/50) · [Work tree](https://github.com/splativerse/splativerse/issues/10) · [M6 flight review](milestone-6.md#final-flight-review)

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
