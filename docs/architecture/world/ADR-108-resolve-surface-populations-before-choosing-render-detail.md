---
contract: adr/v1
kind: decision
verb: constrain
capability: entities
basis:
  - precedent: ADR-105
  - precedent: ADR-106
  - precedent: ADR-107
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: Moving a camera vertically or reversing a survey leaves the local lineage mixture unchanged.'
  - 'see: The same placement resource survives walking and restart.'
  - 'see: Changing the supported mesh budget leaves the material grid byte-identical.'
  - 'see: An explicitly sterile world has zero vegetation on surveyed land. Missing evidence retains its status.'
status: accepted
date: 2026-12-28
deciders:
  - Splativerse maintainers
related: [ADR-105, ADR-106, ADR-107]
---

# ADR-108: Resolve surface populations before choosing render detail

## Summary

A provider decides what can occupy a physical patch. The scene adapter translates those occupants into a bounded set of instances. Ray checks contact against its actual geometry and selects the detail level for drawing. Camera movement must preserve the identity of a surviving instance.

## Context

The old coastal preview could grow the same forest on two worlds even when one was explicitly sterile. A moving observer could also sample a different procedural patch by changing altitude. A useful test needs to distinguish world occupancy, an estimated local community, a proposed root and a visible plant.

## Decision

Resolve the site in a stable frame before evaluating the community. Keep the original request and its epoch, footprint, filter and graph revision. Use the world generation key, pool revision, lineage and fixed physical cell for persistent choices. A lens, map raster, query order or display frame must never choose a species.

```mermaid
flowchart TD
    World[World key and physical fields] --> Eligibility[Occupancy and pool]
    Ground[Terrain survey] --> Contact[Ground contact and grade]
    Contact --> Water[Seasonal water and rooting]
    World --> Water
    Eligibility --> Mix[Local mixture]
    Water --> Mix
    Mix --> Growth[Growth trials and constraints]
    Water --> Fines[Penetrable fine soil grid]
    Growth --> Attempts[Tufts and shoots]
    Fines --> Filter[Life establishment at each root]
    Attempts --> Filter
    Filter --> Instances[Stable cell placements]
    Instances --> Mat[Organic mat before display limits]
    Mat --> Material[Independent surface material grid]
    Fines --> Material
    Material --> GroundView[Ray surface shading]
    Instances --> Census[Root IDs and parent links]
    Census --> Shapes[Shared geometry per lineage and variant]
    Shapes --> Adapter[Scene adapter and proxy selection]
    Census --> Adapter
    Adapter --> Asset[Bounded placement file]
    Asset --> Terrain[Ray water and clearing checks]
    Terrain --> Budget[Stable subset per occupied tile]
    Budget --> View[Mesh or splat and local tracing]
    Terrain --> Receipt[Support rejections]
    Budget --> Count[Capacity omissions and accepted count]
    View --> Active[Submitted mesh and sketch counts]
```

Latentverse provides the sample identity, dependencies and validity. Bodies supplies the terrain projection, climate and example soil assumptions. The optional Life providers own the plant pool, local suitability, transport and mechanical checks, and placement candidates. Navigator requests observations. The application selects the profile and runs the journey. Ray receives only ordinary scene resources and optical or geometric inputs.

The adapter can thin a proxy set against mesh width and available slots. It preserves the physical estimate and reports limits. Keep generated or authored positions independent of a renderer's tile ordering. A sterile site is a valid empty community. An underwater centre has no terrestrial column. Without a terrain probe, local cover is unavailable. Unsupported scene features must be reported.

### What the scheduler may forget

A generated entity needs a stable identity within its reality, revision
and host. Its current representation can change independently. Providers
must be able to rebuild an unchanged sample from its fixed inputs. A saved
edit, removal or authored attachment needs durable state keyed to that
identity before discarding a changed sample. Persistent edits to these
populations remain future work.

Life registers `life.population` for the exact surveyed patch and time.
A shoot retains its parent's ID even if the renderer omits the parent.
Blades and seed heads are geometry within a shared prototype. Bodies
writes the requested geometry and the per-instance pose and scale.
The renderer receives no lineage rules. The same separation can apply to
mineral fragments under their own provider. Individual sand grains below
resolution can contribute to a material field without an ID per grain.

Ray retains the bounded scene placement list. Its forest scheduler can
release near mesh slots, coarser Gaussian pages and cached tiles. Returning
rebuilds the view from the list. Reloading the scene regenerates the list.
A traversal across multiple generated patch boundaries still needs
provider-side paging. The current 176 m survey does not exercise it.

### Tile capacity

The adapter can send a denser candidate population when Ray advertises
`scatter-sample` as well as `scatter-v1`. It explicitly requests the
`sample` policy for small meshes. Old readers receive the smaller file.
Strict files and oversized tree groups keep their load errors.

Ray evaluates support first. When a tile is full it ranks the remaining
small meshes by a stable function of instance ID. Neither JSON order
nor the camera changes the subset. Moving a clearing can admit different
roots from the same candidates. The population provider never needs the
renderer’s tile coordinates. For the initial 176 m coastal patch, read
the counts in this order.

1. `supplied` counts all roots in the resource.
2. `supplied - accepted - capacityDropped` counts unsupported roots.
3. `capacityDropped` counts supported roots that did not fit.
4. `submitted` describes current render work. It can change with the camera.

The [coast comparison](../../../programs/README.md#compare-three-coasts-without-a-display)
uses the same terrain and an independent survey of each proposed root.
Expect wet roots to explain support rejection on a plain plate with no
additional water or clearing. An authored clearing needs its own evidence.

### Resolve the substrate before drawing plants

In the first meadow prototype, Ray inferred bare earth from the area of
low blades in a live canopy map. Removing a mesh to save a slot could
change the apparent ground beneath it. A renderer must be able to draw
the same material on an empty surface.

1. Bodies resolves `bodies.soil-rooting` at the surveyed contacts. Its
   soil module models penetrable fines on a body-fixed half-metre grid.
   The coarse observations bound the procedural values. Missing evidence
   fails the survey. Flooded cells have no terrestrial soil column.
2. Life samples a candidate by its stable ID and the fine fraction at
   that position. A shoot crossing a plot boundary uses its own sample.
   The same soil can support multiple species. Woody growth still uses
   the plot-scale model.
3. The population projection estimates organic mat from the resulting
   roots. The model considers up to six woody and 128 ground candidates
   per 16 m plot and one generation of shoots. Mesh sizes and supported
   scene features do not choose those candidates.
4. The adapter can emit an independent `surface-mix` resource and a
   separately bounded `scatter` resource. Each has its own ID.
   Changing mesh budgets, lookup order or projected size must preserve
   the material bytes. Light and shadows can respond to displayed geometry.

The first projection uses 353 × 353 nodes in one fixed 176 m survey.
The two channels are fine soil and organic mat. The sampled growth is
an estimate before Ray checks individual contacts. A local clearing or
wet exclusion can hide geometry without editing this immutable deposit.
Broader use requires stable coordinates and shared boundaries across
streamed surveys. The occurrence rules and the opening remain unchanged.

### Secondary growth

Life takes all the selected stems in one local frame and resolves one
generation of shorter shoots across cell edges. Each parent provides a
stable identity, local lineage fraction and viable stage height. Bodies
maps each shoot back to the surface, inherits the parent's color variant
and emits a separately grounded instance. Ray never needs the lineage or
dispersal rule.

```text
Life stems ──→ primary roots ──────────────────┐
     └──────→ shorter shoots with parent ID ──┤
                                             ↓
Bodies adapter → one placement file → Ray support tests
                                      ├─ primary budget
                                      └─ secondary budget
                                             ↓
                             local meshes → filtered splats
```

The `layered` policy requires `scatter-layered` and the extended mesh
palette. Independent ID rankings keep the original roots stable when
additional detail is enabled. A shoot can survive even if its parent's
mesh is culled. Each root must pass the receiving ground's support checks.
This is a local distribution model. It does not update site cover or
simulate reproduction over time.

### Stand density and the cost of distance

Give each occupied location a distribution of heights and densities
that is stable as the camera moves. Life combines the viable tuft
cover and height ceiling with a continuous field in patch metres.
Bodies chooses a mesh within the negotiated palette. The root budget
stays fixed when a group gains blades.

```text
Life cover and growth trials → stand density and height → Bodies mesh choice
                                                              ↓
Wave wind vector → Ray steady deflection → shared root-fixed geometry
                                          ├─ nearby ray intersections
                                          ├─ projected Gaussian levels
                                          └─ compact shadow shapes
```

A field that subtends only a few pixels needs groups per material and
occupied tile. Merging preserves area and spatial moments before shading.
A tree crown and low grass have different effects on the ground. Keep
near low instances out of the canopy litter estimate. Store their leaf
area separately to attenuate diffuse sky light on the soil. The steady bend
uses the same wind forcing as the waves. A time-varying wind field would
also need consistent deformation of grouped covariance, shadow and local
intersection data.

## Consequences

The initial coast uses a static plate projection, an 11 by 11 grid of 16 m squares and one validated batch of five-point surveys. Climate support remains much coarser than local placement. The screen uses explicit illustrative loads. The current tree and grass assets approximate growth forms. The same file supplies near meshes and intermediate sketches. The meadow path merges placements through tile level six. Overlap across cell boundaries, exact blade coverage and open-ended streaming remain unresolved.

The placement file and the camera observation expose different evidence. An unchanged file digest proves which instances were supplied. Accepted counts show which passed terrain checks. Neither proves visual fidelity or visibility. Review the movie alongside the telemetry.

## Alternatives considered

Choosing plants from map colors would entangle the population with a display palette and resolution. Recomputing site conditions per rendered instance would repeat terrain work on the render path. A bounded batch keeps the graph out of the frame loop and permits a standalone scene to be replayed.

## References

- [Milestone 4](../../reference/milestone-4.md)
- [Recorded coast](../../../programs/README.md#walk-inland-on-a-generated-coast)
- [Bodies land sampling](https://github.com/splativerse/bodies/blob/main/sample/README.md#seasonal-communities-on-land)
- [Life providers](https://github.com/splativerse/life)
- [Ray scene format](https://github.com/splativerse/ray/blob/main/docs/scene-format.md)
