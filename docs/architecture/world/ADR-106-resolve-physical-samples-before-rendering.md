---
contract: adr/v1
kind: decision
verb: constrain
capability: entities
basis:
  - precedent: ADR-100
  - precedent: ADR-105
  - operator: aaronsb
    level: directed
    said: avoid unnecessary special casing
    via: Milestone 3 approval, 2026-12-28
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: A frozen sea prevents a live wind study even when its terrain address matches a liquid sea.'
  - 'see: A changed liquid density reaches Ray through the existing material form.'
  - 'see: A partial sea has no point coverage until a compatible shoreline provider supplies it.'
status: accepted
date: 2026-12-28
deciders:
  - Aaron Bockelie
related: [ADR-100, ADR-101, ADR-105]
---

# ADR-106: Resolve physical samples before rendering

## Summary

Providers describe physical state. A registered adapter resolves the local inputs an engine can use. The engine reports what it applied. An inspector can compare all three without participating in rendering.

## Context

A sea fraction of one once became 95% in the renderer because its coast table required a dry starting place. A diagnostic accepted the resulting terrain address as evidence of liquid water even when the surface was ice. Each operation was locally plausible. Together they invented a shoreline and waves on a frozen world.

A surface observation needs scope. The graph can estimate sea material across a body while knowing nothing about the exact position of a shore. A renderer may have its own approximate terrain. A diagnostic can ask what waves a chosen wind would produce there. These observations answer different questions.

## Decision

```mermaid
flowchart LR
    Providers[Independent providers] --> Graph[Latentverse resolution]
    Graph --> Point[Point or footprint query]
    Graph --> Adapter[Registered adapter]
    Ray[Ray] -->|advertised forms| Adapter
    Adapter -->|local scene and resources| Ray
    Point -->|optional static measurement| Probe[CPU terrain provider]
    Probe -->|supported protocols| Schema[Assembled provider schema]
    Schema -->|available measurements| Inspect
    Map[Indexed Standpoint layer] -->|centre cell| Inspect
    Map -->|palette and indices| Ray
    Probe -->|height and wetness with filter and projection| Inspect
    Point --> Inspect[Navigator and CLI]
    Ray -->|applied values and pose| Inspect
    Inspect -->|explicit request| Study[Registered diagnostic]
    Study -->|inputs, extent, result, limits| Inspect
```

1. Latentverse checks declared requirements before publishing an extension. Vocabulary for a body, a weather model or a liquid belongs in a provider. Export the assembled schema from the running configuration. Expect a required dependency to fail registration and an omitted optional module to leave unrelated work usable.
2. A query identifies the reality and revision, host, entity, frame, coordinates, epoch and footprint. Report resolution, units, origin, uncertainty and model limits when known. Preserve omitted fields, explicit unknowns with reasons, measured zero and inapplicable values. A reference value such as density at a stated temperature must retain those conditions.
3. An adapter checks form support and validates resolved facts, including authored overrides. Send numeric optical and mechanical properties to Ray. Hold graph traversal and sample preparation outside the frame loop. Keep old scenes runnable and describe substitutions. A supported input does not guarantee a supported combination.
4. For comparisons, capture the applied state with its camera and terrain. Compare the same position and time or disclose their difference. A paused session epoch is distinct from a local animation clock. Use explicit site and material identity when joining records. A terrain address alone cannot establish either.
5. Navigator can inspect another location without steering Ray. A study records the actual probe, including any offset from the camera, grid resolution, clipping and user-supplied forcing. Changing an analysis input has no effect on the observer or the underlying physical state. Applying a change takes an explicit action.

## Consequences

The same engine can simulate numeric liquids on different geometries. A local Cornell scene can omit celestial providers. Graph queries can run without Ray. Terminal clients can run without the Navigator window. Each independent data path needs a small substitution test and an integrated comparison.

The [shoreline journey](../../../programs/README.md#compare-sea-phase-and-wave-response) is the first example. A full ice cover uses a continuous surface. The seabed depth is synthetic. A partial sea exposes approximate rendered terrain. Wind studies use that geography, so they cannot establish the real phase at the graph query point. Unknown local coverage remains an honest result.

### Local state and its scope

The host supplies an executable path. The optional provider negotiates
point and footprint protocols before registration. Inspectors use the
resulting schema to offer measurements. Each reply still needs its own
coordinate, protocol and filter checks. An unavailable probe leaves the
physical observation intact.

A map category refers to the cell containing the selected centre at the
map's resolution. The report records its layer, index and colour. The
same indexed layer feeds the geographic overlay. Ray projects it with the
active camera, while the selection remains independent of camera motion.
An area statistic must name its sampling method separately.

An optional CPU terrain provider uses the same projected terrain identity as the scene adapter. The independent point result carries its own provider, revision, position, radius and spatial filter. It cannot overwrite physical coverage. A stated wind observation anchors the wave calculation in a body-fixed tangent chart. A diagnostic can evaluate the same shoreline independently. Its hypothetical wind only becomes an input when explicitly stated.

A dry vacuum surface can supply two energy fluxes, uniform heating and absorbed starlight at normal incidence. The adapter supplies the fluxes separately from reflectance. Ray computes incidence locally and reports the applied flux and band radiance. The user-facing display mapping stays separate from those physical values.

## Alternatives considered

Matching material names in engine shaders would require engine changes for each new liquid. Passing the entire graph into local tracing would put relationship resolution in the rendering loop. Treating a familiar-looking preview as a measurement would hide mismatched scales and invented data.

### Two consumers of the same measurement

```mermaid
flowchart LR
    A[Resolved density and phase] --> B[Local fluid boundary]
    B --> C[Hull displacement and drag]
    B --> D[Reflection and surface waves]
    E[Composition and pressure] --> F[Optical depths and scale height]
    F --> G[Direct transmission]
    F --> H[Scattered sky and reflections]
    C & D & G & H --> I[Survey of applied inputs and results]
```

The local collision solver samples the bed independently of the liquid
surface. An ice sheet provides support. Open liquid displaces a submerged
hull, including when it touches the bed. A resolved sea packet feeds
both reflection and buoyancy. A point survey uses its unfiltered modes.
For each hull the solver filters those modes with a Gaussian footprint,
then evaluates the local tangent plane. The last submitted packet can
lag the display by one frame. Lakes share a bounded wind-driven packet.
Missing modes use mean level. In an explicit clock preview, Ray defers
confirmation until the hull has sampled the requested sea epoch. It
records that step before waiting for GPU completion.
The approximation excludes current, fluid velocity and wakes.

```mermaid
flowchart LR
    Input[Liquid and wind observation] --> Waves[Local sea packet at time t]
    Waves --> Pixel[Pixel-filtered reflection]
    Waves --> Point[Height and slope at a point]
    Waves --> Hull[Hull-filtered tangent plane]
    Material[Companion reference density] --> Box[Opt-in local solid]
    Assembly[Frame and dimensions] --> Box
    Box --> Mass[Mass from collision volume]
    Box --> Hull
    Hull --> Force[Displaced volume and buoyancy]
    Mass --> Force
    Point --> Report[Survey]
    Force --> Report
```

The [flotation journey](../../../programs/README.md#float-a-reference-solid)
uses a companion material property independently of the phase at the
surface. A placed sample has a frame, dimensions and an initial pose. It
does not change the sea state. Ray accepts a generic box and density.
A local physics step can use that density without access to the graph
or the name of the material. Explicit specimen placement, generation of
an ice field and the prediction of a phase change are separate operations.

The gas provider converts composition and pressure to vertical optical
depths. The renderer integrates those coefficients along each light path.
The adapter records its zero-absorption assumption when no absorption
measurement exists. The graph keeps that quantity unknown. The
[transmission journey](../../../programs/README.md#measure-atmospheric-transmission)
checks a separate integral and a controlled image difference.

### Matching a footprint

```mermaid
flowchart LR
    Selected[Selected location] --> Query[Frame, epoch, radius, filter]
    Query --> Fields[Registered observations]
    Fields --> Probe[CPU terrain probe]
    Probe --> Evidence[Centre and four rim points]
    Observer[Live camera] --> Survey[Rendered terrain survey]
    Evidence --> Compare[Compare matching samples]
    Survey --> Compare
```

The observing client identifies the catalogue and its revision on each
request and checks the reply. A provider declares which spatial support
it can measure. For example, a dry centre can coexist with wet points
on the rim. A point property stays unsupported on a disc unless the
provider defines its aggregation. The five-point fraction carries its
own field identity, method and filter width. Its uncertainty is unknown.
The optional probe and the live survey share a geodesic displacement
function. The graph core has no terrain, projection or sampling pattern.

### Geometry and restoring an observer

```mermaid
flowchart LR
    R[Resolved radius] --> A{Adapter and renderer support this geometry?}
    A -->|yes| M[Physical radius rounded to metres]
    A -->|no| F[Reported reference sphere]
    M --> S[Surface identity]
    F --> S
    S --> V[Camera and neighboring frames]
    S --> G[Terrain and local collision]
    V --> P[Saved observer]
    G --> P
    P --> C{Same surface identity and applied radius?}
    C -->|yes| T[Restore local pose]
    C -->|no| D[Decline stale coordinates]
```

An explicit radius changes the terrain address. A surface query has a
separate footprint radius. Neither identifies the particular reality or
epoch. The observer needs all three. A camera at a given height above a
small moon sees a smaller disc than the same camera above a larger body.
When both endpoint sightlines hit the body, Ray interpolates the camera's
offset from nadir relative to that changing disc. The
[orbital check](../../../programs/README.md#check-ground-emission) measures
the illuminated limb from pixels independently of the renderer’s reported
radius.

### Sampling the ground in a tilted view

The camera survey projects the eye radially onto the reference surface.
An image sample follows a beam. Selecting its intersection changes the
query while the camera remains still. Keep the two positions distinct
even when the frame, epoch and body agree.

```mermaid
flowchart LR
    Eye -->|radial projection| A[Survey point]
    Eye -->|optical axis| B[Beam intersection]
    A --> P[Thermal provider]
    B --> P
    P -->|point and validity| S[Site report]
    P -->|flux at A| V[Check applied survey]
    P -->|temperature at B| I[Check measured infrared pixel]
```

Bodies supplies the thermal model and the primary direction at the
selected epoch. Ray uses the resolved coefficients and direction for
each local normal. The comparison allows for displacement of the beam
intersection by relief. The renderer never calls a provider per pixel.

### Resolving a distribution and a picture

```mermaid
flowchart LR
    Rows[Resolved catalogue and epoch] --> Sample[Bounded orbital sample]
    Sample --> Spatial[Spatial diagram]
    Sample --> Transform[Subtract focus position and scale]
    Transform --> Spheres[Distant spheres]
    Rows --> Plate[Reference layer and map]
    Plate --> Spheres
    Spheres --> Frame[Applied frame]
    Frame --> Check[Compare pose, size and image]
    Plate --> Check
    Sample --> Check
```

A population and its visible representatives have different meanings.
Each member has a stable identifier within the distribution. Its weight
belongs in the population estimate. Its actual diameter and relative
position belong in the local scene. Hold the origin on the same member
when the clock advances. The canonical groundless camera uses fixed axes
so a hidden terrain seed cannot redirect the sightline.

For a mapped envelope, compare the decoded image and applied sphere
with the provider at each epoch. A changing orientation can reuse the
same image. The available observations determine whether a surface
view exists. Rendering a sphere alone conveys no claim about ground.

## References

- [Body provider rules](https://github.com/splativerse/bodies/tree/main/system#sea-material)
- [Registered rendering adapters](https://github.com/splativerse/bodies/tree/main/modules)
- [Physical acceptance work](https://github.com/splativerse/splativerse/issues/27)
