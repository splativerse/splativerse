---
contract: adr/v1
kind: decision
verb: constrain
capability: entities
basis:
  - precedent: ADR-105
  - precedent: ADR-106
  - precedent: ADR-108
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: A dry ground survey returns the same observations with Life disabled.'
  - 'see: A plant keeps its surviving attachment keys as it sheds leaves.'
  - 'see: Changing the optical compiler leaves the sampled formation and cloud state intact.'
status: proposed
date: 2026-12-28
deciders:
  - Splativerse maintainers
related: [ADR-105, ADR-106, ADR-108]
---

# ADR-109: Keep natural features independent of their render representations

## Summary

A site observation can explain why a feature occurs. The provider describes the feature at an epoch. An adapter can then offer several ways to draw it. A new splat fit should leave a saved observation meaningful.

## Context

A depression a few metres across can lie on the convex side of a ridge.
A regional estimate of ice content cannot identify the ice in a particular
grain. A cloud can occur on a world with no ground. If we collapse these
observations to one planet type, renderers and generators have to guess
which assumptions went into that label.

## Decision

Each contributor declares required inputs and optional capabilities. Resolve
them in a named frame with their units, actual spatial support, time,
validity, status and uncertainty. Preserve an observed zero, an unknown
quantity, an unsupported scale and an inapplicable process separately.
Resolve physical causes before choosing a study, shape or representation.
Only a reference replay can inherit the laboratory defaults.

```mermaid
flowchart LR
  H[Host frame and epoch] --> T[Terrain]
  H --> A[Atmosphere]
  H --> M[Material and phase]
  T --> S[Registered observations]
  A --> S
  M --> S
  S --> P[Plantae growth]
  S --> L[Lithos formation]
  S --> C[Cloud volume]
  P --> D[Scene adapter]
  L --> D
  C --> D
  S --> I[Site inspection]
  D --> R[Ray geometry and optical detail]
```

The observation box represents separate graph queries. A consumer asks for
only what it needs. A prior epoch or an explicitly separate potential state
can supply feedback such as shelter from a canopy. A query for current cover
cannot depend recursively on its own answer.

| Feature | Provider evidence and stable identity | What the adapter needs to preserve |
| --- | --- | --- |
| Flowering shoot | Occupied root, local water and usable light. Root ID, birth path, organ and ordinal. | Parent attachment, local metres, bounds under bending, surviving leaves, projected area and response to light. |
| Exposed chip | Supported solid, material evidence, formation and wear. Formation ID and fragment slot. | Contact and burial, bounds, surface response and the share of loose cover displaced by the chip. |
| Cloud clump | Pressure or height reference, condensate and transport. Layer ID, feature key and evaluation epoch. | Local bounds, motion in the declared frame, extinction per metre, scattering and response to moving lights. |

Scope identity to the reality, generation revision, provider and host.
Record generator, shape and optical compiler revisions separately. An
environment change invalidates dependent observations and shapes. A new
optical compiler invalidates its derived buffers. A camera move can change
which buffers are resident. Keep authored edits outside those caches.

Parents represent a bounded region until replacement detail is available.
Account for each contribution once, including during transitions. Compare
silhouette and shadow for surfaces, and transmission along a fixed path
plus illumination from inside the volume for clouds. Measure the cost of
keeping both levels resident. Keep a direct analytic comparison available
when evaluating learned compression.

### Training a model on a physical process

Keep each solver with its provider. Reuse geometry and measured inputs
across processes when the frame, epoch, units and footprint agree.
For example, gravity and a terrain gradient give the components of a
load. An estimate of how much material moves also needs evidence for
the stock and its resistance. A column's annual maximum cannot supply
an instantaneous particle count.

For a [declared layer](../../reference/milestone-6.md#where-can-loose-material-start-to-move),
keep the source disk separate from the terrain footprint. Reject partial
coverage. A material provider can be replaced if it preserves units, host
support and the area the evidence covers. The slope calculation consumes
those observations. It cannot create material, extend a survey across
a boundary or infer transport from a static threshold.

A provider may [derive the layer from mass](../../../programs/README.md#supply-a-loose-material-inventory).
Use bulk density with void space to convert mass per slope area to depth
normal to the plane. Use basal cohesion with the same mass per area to
compute additional resisting acceleration. Static friction remains
independent. A projected area or a budgeted list of visible fragments
cannot establish either the available stock or its strength.

In a training run label each input as a survey, a model result or a
controlled assumption. Hold out complete regions, then vary a physical
input or withhold a host. Compare a candidate with the original solver
and a simpler calculation at the same cost. Check conservation, transfer
direction and decisions at individual sites. Use measured inputs or
return the applicable missing status outside a supported regime.
Keep model weights and their training environment optional.

## Consequences

The [flowering plant journey](../../reference/milestone-6.md#one-root-through-orbit-and-restart)
exercises optional optical grouping. Life identifies coherent parts of
the mesh. Bodies exports their triangle ranges when Ray advertises
support. Ray measures the bent mesh once per representation and uses the
same reduction rule for drawing and shadows. Grouping changes the drawing
resource key. The placement record and individual identity survive.

[Boulder placement](../../reference/milestone-6.md#where-do-boulders-collect)
uses the same terrain as contact. Ray supplies optional edge and
intermediate elevations from its existing samples. Bodies interprets
the slope break, decides how much of a bank is connected and constrains
fragment dimensions before collision checks. A local profile cannot
establish the origin or wear history of a deposit. The assumption stays
visible in placement facts. Future faulting, folding or erosion providers
can contribute evidence separately. A visually similar slope alone cannot
establish which process produced it.

Register reusable observations and placement results with Latentverse.
For example, Bodies registers `bodies.bank-rise` against a terrain profile
in metres. A landscape survey and a placement worker can supply profiles
independently. The worker binds one measured cell to the survey point
and asks for `bodies.fragment-count`. The same cached observation carries
the immutable proposed fragments. The worker can release the page and
later reproduce its IDs. Neither graph storage nor the renderer needs a
rock type for each proposal. Keep the final accepted count separate so
contact exclusions remain observable.

A [terrain experiment](../../reference/milestone-6.md#learning-from-loose-material)
also showed why predictions require explicit limits. A small model
diverted a route even after every cell along its proposed corridor had
been sampled. Keep the authoritative drainage survey available. A
partial survey can report a confirmed route only when its dependencies
are known. It cannot establish upstream area.

The [short solver](../../reference/milestone-6.md#can-we-learn-a-shorter-solver)
preserved stock and still put material in the wrong cells. The
[horizon trial](../../reference/milestone-6.md#which-hills-hide-a-low-light)
found a simple threshold rule as effective as the fitted selector.
Both stay offline. The [seasonal column](../../reference/milestone-6.md#when-does-the-model-predict-the-most-ice)
exposes the orbital trial separately so the annual baseline remains reproducible.

The [seasonal sheet](../../reference/milestone-6.md#can-one-climate-zone-supply-a-visible-layer)
keeps the source latitude on the host. A local query samples the resulting
field without moving its source. A failed local ascent and zero depth
outside an active band can coexist. Preserve both observations. Explicit
optical controls remain separate from climate estimates.

The [particle comparison](../../reference/milestone-6.md#does-particle-size-change-the-view)
keeps three registered observations separate. Supply describes one
selected parcel before loss. Optics reports the remaining mass and
reference mean depth. The sheet distributes that depth in the rotating
frame. An unknown wind can block the sheet while leaving the first two
observations available. Navigator displays these distinctions. Ray only
needs the resulting optical field.

A [seasonal boundary](../../reference/milestone-6.md#does-changing-the-season-move-the-cloud-pattern)
can change optical depth and altitude. Compute angular displacement in
a stable reference frame. Using the current radius for the entire time
since the epoch would rewrite the path already travelled. The same rule
applies to the spacing of features that persist across a boundary.

For [drift from ascent](../../reference/milestone-6.md#how-fast-does-the-whole-layer-drift),
Bodies estimates the angular rate from host spin and the change in
radius of rising ice. Seasonal estimates use the same year of supported
mass at every query. A change in local supply can change the image
without resetting the phase. Choose either this model or a stated speed.
Preserve the choice and its evidence on the graph observation and scene
receipt. Ray consumes the rate in both cases.

The [radial profile](../../reference/milestone-6.md#what-is-inside-the-cloud-deck)
separates the retained pressure samples from their optical approximation.
Bodies integrates suspended mass and supplies normalized depth fractions.
Ray accepts fractions for a finite layer independently of its composition
or the presence of a detail map. Keep the uniform interval alongside the
profile for older consumers. Inspect the applied geometry and fractions
before comparing images. Both representations share the horizontal
maps and the same mean optical depth.

For [wind at two heights](../../reference/milestone-6.md#what-changes-when-the-upper-wind-differs),
Bodies converts the supplied speeds into angular rates in the body
frame. The scene adapter negotiates `sheet-shear`. With a profile,
Ray can sample each half at its own phase on both camera and light
paths. With only one rate, Ray moves the entire mask together. A
stationary upper layer requires an explicit zero. Preserve this
distinction through inspection, scene changes and clock reversal.

The [ascent comparison](../../reference/milestone-6.md#how-fast-does-the-upper-layer-fall-behind)
adds a second way to supply that motion. Bodies can estimate the upper
rate from a stated fraction of torque-free ascent, the lower wind,
the host spin and two profile radii. Preserve the inputs and the
number of profiles with the observation. Reject competing explanations
for the upper rate. Navigator labels the estimate. Ray still consumes
just the angular rates, profile and maps. The browser
[studies](https://github.com/splativerse/studies) remain independent
references for evaluating the native implementations.

A wind can move fine structure without carrying a second copy of a
storm. Keep both interpretations inspectable. For a shared outline
Bodies supplies the transport coefficients and point depths. Ray
evaluates the same displacement on view and light paths at the
requested epoch. A clock jump requires no intermediate timesteps.
Preserve the independent drift mode as the control.

An aerosol provider may consume column mass and pressure reference
without a condensate provider. Keep unknown, explicitly clear and
positive optical depth distinct. Looks checks that the requested
layer fits outside any rendered sheet. Ray receives only spherical
bounds, optical depth and scattering albedo. The first approximation
does not support overlapping layers or multiple scattering.

[Projected fragment area](../../reference/milestone-6.md#how-much-ground-could-fragments-cover)
precedes occupation and rendering budgets. Record the footprint, grade
source and exclusions. An area and a count of visible stones cannot
establish an independent thickness or a resistance to motion.

The optical transition under moving light and the cloud representation
still need end-to-end measurements. Laboratory references can evolve
independently. A runtime never needs an external prototype checkout.

## Alternatives considered

A triangle per splat makes density depend on tessellation. A single baked
image loses the ability to change illumination. Either can serve as a
comparison where appropriate. Keeping the source description makes it
possible to replace either representation without regenerating the world.

## References

- [Milestone 6](../../reference/milestone-6.md)
- [Site evidence](https://github.com/splativerse/bodies/tree/main/modules/landform)
- [Plantae reference](https://github.com/splativerse/life/tree/main/plantae)
- [Lithos reference](https://github.com/splativerse/bodies/tree/main/modules/lithos)
- [Cloud layers](https://github.com/splativerse/bodies/issues/9)
