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
  - 'see: Revisiting an owned cell recovers the same placements after release and restart.'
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
    Adapter --> Asset[Bounded placement page]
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

The [flower and gap baseline](../../reference/graph-first-generation.md#repeatable-baseline)
checks what can be reconstructed today. A later explanation of absence
will need access to the decisions before a candidate was discarded.

A generated entity needs a stable identity within its reality, revision
and host. Its current representation can change independently. Providers
must be able to rebuild an unchanged sample from its fixed inputs. A saved
edit, removal or authored attachment needs durable state keyed to that
identity before discarding a changed sample. Persistent edits to these
populations remain future work.

Life registers `life.population` for the exact surveyed patch and time.
Full streamed regions use the same scoped observation. A shoot retains
its parent's ID even if the renderer omits the parent. When the parent
lives across an edge, the receiving page holds a reference to the
owner. It does not count the parent a second time. A coarse canopy
estimate supplies no individual census.
Blades and seed heads are geometry within a shared prototype. Bodies
writes the requested geometry and the per-instance pose and scale.
The renderer receives no lineage rules. The same separation can apply to
mineral fragments under their own provider. Individual sand grains below
resolution can contribute to a material field without an ID per grain.

A self-contained authored scene can retain its entire placement list.
A generated world supplies pages on demand. Provider page release and
renderer eviction are independent. Either layer can still have the
answer when the other needs to resolve it again.

### Leave room for intentional placements

Preserve enough information to reconstruct the occupants of a bounded
region independently of a camera. A distant aggregate can stand in for
a stand of trees. It cannot answer whether one particular tree exists.
Keep the owning frame, generation inputs, stable local IDs and any
cross-boundary parent links available through the provider. An omitted
draw, an unloaded region and a confirmed empty region mean different
things.

For example, a future author could clear a small area and place a
structure there. The provider could regenerate the original occupants
and check the affected identities before applying the change. Only
the author's decision and the new attachment would need durable storage.
After a revision, an unresolved identity would need review before the
operation could affect a different occupant.

This is a constraint on optimization. It reserves no new graph type,
search syntax, edit format or renderer operation. Providers can still
discard every unmodified page.

### Tile capacity

For a streamed page, resolve the full local material grid before
limiting delivery. Budget up to 32,768 placements per reply, with
priority for primary roots and stable ID ranking within each group.
Keep the same subset across request order and travel direction. Verify
the declared shape dimensions against the provider at worker startup.
Reject a palette mismatch before attempting contact.

1. `omitted` counts candidates excluded by the delivery limit.
2. `supplied` counts delivered placements in this page.
3. `accepted` counts placements surviving receiving terrain checks.
4. `limited` counts scale constraints applied in the adapter.
5. Submitted geometry can change with projected size and the view.

Older fixed files can still use the `sample` policy and report
`capacityDropped` after support tests. Record which protocol produced
a measurement. The [coast comparison](../../../programs/README.md#compare-three-coasts-without-a-display)
pairs headless site estimates with the live observer's survey.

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

The original 176 m survey used 353 × 353 nodes. The live adapter sends
an 8 × 8 material grid per owned region.
The two channels are fine soil and organic mat. The sampled growth is
an estimate before Ray checks individual contacts. A local clearing or
wet exclusion can hide geometry without editing this immutable deposit.
The occurrence rules and the opening remain unchanged.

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
Bodies adapter → one placement page → Ray support tests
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

### Continuous exploration

The original 176 m coast remains a historical baseline. A generated
scene now publishes an immutable world resource and a model palette.
At launch the application selects the trusted provider program. The
renderer knows only how to exchange local measurements and typed
placements. The session never reads executable paths from a scene.

```mermaid
sequenceDiagram
    participant A as Splat
    participant B as Bodies and optional Life
    participant R as Ray
    participant N as Navigator
    A->>B: Resolve system, body and epoch
    B->>R: Terrain, immutable resource and models
    loop Background tile demand
        R->>B: Face, region, terrain measurements and footprint
        B->>R: Owned placements, material and optional facts
        R->>R: Check contact and select projected detail
    end
    N->>R: Survey the current observer
    R->>R: Inspect resident detailed pages in the search disk
    R->>N: Camera, support, owner page, nearby records and coverage
    N->>N: Save observation with system, body and clock
```

The reference frame divides each cube face into 65,536 regions along
each axis. A region spans 128 nominal chart metres and contains eight
cells per side. Chart distance varies with the surface and radius.
The provider receives the actual directions and grade. A half-open
interval assigns each centre to one owner. Detailed vegetation includes
a one-cell ring of neighboring measurements. Neighbors crossing a face
rotate the displacement into the destination chart. A shoot belongs to
the region of its root position and can refer to a parent in another
region. The undefined fourth diagonal at a cube vertex has no owner.

At a vertex the two neighboring faces also touch each other. When
evaluating a borrowed root, the provider unfolds the soil samples
around the root's own face. Planted resources declare this rule with
`vertexHalo: 1`. Older resources keep the original sampling rule.

A level-zero canopy request and a detailed request supply the same
border. Bodies unfolds adjacent cells into each stem owner's axes.
Life compares established primary stems within 10 cm before either
spread or deposition. Canopy takes priority over ground so omitting
ground in a canopy request cannot promote a different tree. A stable
draw from each ID decides within a stratum. Every original candidate
can exclude a neighbor even if another stem excludes it. This bounds
the decision to one comparison radius and makes page order irrelevant.

Planted streams declare `rootContactRevision: 1` separately from the
placement revision. An older stream keeps its original per-cell rule.
Sparse distant surveys sample separated plots and skip the cross-cell
test. Ray supplies measurements and selects detail. It has no access to
the ranking rule.

Explicit inspections use the same three owners. For each accepted
centre on another face, Ray compares the direct path across the shared
edge with the path across the third face. It ranks the centre once by
the shorter distance. Missing pages leave coverage partial. This query
does not grow additional shoots or change the resident set.

Separate the resource fingerprint from the identity of a living thing.
The resource can change when the scene epoch, model files or catalogue
encoding changes. Compare persistent IDs within the same reality,
revision and host. Compare material bytes and placement records at a
matched epoch. A contributed measurement carries its provider revision.
A saved survey is evidence at an instant. It never takes precedence over
the generator. Authored changes need separate durable storage.

Demand is asynchronous relative to the viewer. A tile builder may wait
for a reply. The source coalesces duplicate requests and keeps distinct
limits of 64 detailed and 256 coarse replies. The observation includes
`generation` for the resolved page and `renderGeneration` for the
independent renderer leaf. Both must change on a cold return. The
provider process retains its host catalogue without a growing history of
entity instances. The host changes with the scene and old requests are
cancelled before teardown. Visible small-instance slots prefer the
observer's own tile. Recently visited stands can use grouped pages when
their individual meshes leave the active set.

### Late arrivals and scene changes

An empty answer and an unresolved request have different meanings.
The walker can use provisional terrain during generation. When a
placement page arrives, refresh incomplete contact pieces and render
leaves without issuing provider calls from physics. Keep completed
meshes intact when only their inspection records have been released.
An interrupted worker gets one transport retry. A missing home page
can trigger one further asynchronous request per uninterrupted miss.

Navigator indexes 64 recent recipes by content digest. Up to 256
large assets can supply hard links for later recipes in the same
private session. The directories remain valid until exit because a
renderer can still be using an older recipe. In particular, disk usage
can grow with distinct clock pauses and different hosts.

When the observer crosses a cube edge, determine landing neighbours
with the same owner transform used by the sampling lattice. Late
prefetches must not evict a page in this neighbourhood while the
observer is still there. A page that has never arrived remains missing.
The [crossing check](../../../programs/README.md#inspect-neighbours-across-a-boundary)
compares coverage independently of the nearest record.

## Consequences

Survey and drawing answer different questions. A root that survives
contact checks can still be outside the view. The HUD, frame log and
`surfaceStream.nearest` describe the camera region. Explicit inspections
also return `nearby` from a single cache snapshot. Ray visits the full
pages intersecting a 16 nominal metre disk, including rotated adjacent
faces, without requesting data. Local label indices have meaning only
inside one page. Merge by provider revision and label content, compare
in the unfolded chart and return at most 16 group representatives.
Each record retains its owner's chart and provider identity. Missing
pages, unavailable facts, a cube corner or output truncation leave
coverage incomplete. Navigator presents that distinction. The
[replay](../../../programs/README.md#inspect-neighbours-across-a-boundary)
checks the same records from both sides and after restart.

The material channels describe locally filtered cover. The generator
resolves climate at a coarser scale. A ground pixel is insufficient to
infer a species, its presence on a neighboring cell or the number of
individual grains.

On small bodies a single ring can be narrower than the distance a
shoot or its soil influence reaches. Unvisited distant stands still
lack the full local distribution.
The [journey guide](../../../programs/README.md#walk-inland-on-a-generated-coast)
pairs return and restart observations with film for visual review.

## Alternatives considered

Choosing plants from map colors would entangle the population with a display palette and resolution. Recomputing site conditions per rendered instance would repeat terrain work on the render path. A bounded batch keeps the graph out of the frame loop and permits a standalone scene to be replayed.

## References

- [Milestone 4](../../reference/milestone-4.md)
- [Recorded coast](../../../programs/README.md#walk-inland-on-a-generated-coast)
- [Bodies land sampling](https://github.com/splativerse/bodies/blob/main/sample/README.md#seasonal-communities-on-land)
- [Life providers](https://github.com/splativerse/life)
- [Ray scene format](https://github.com/splativerse/ray/blob/main/docs/scene-format.md)
