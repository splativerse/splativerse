---
contract: adr/v1
kind: spec
capability: entities
status: proposed
deciders: [splativerse]
date: 2026-12-26
related: []
---

# ADR-100: Anchored entities and point queries

## Purpose

An object should keep its identity and local dimensions when its parent moves, when the camera changes frames, or when the renderer replaces detail with a distant approximation.
An authored scene, a generated settlement and a vehicle can all occupy a place.
A program must be able to ask what is there without opening a window.
Ray must still load an ordinary scene on a machine with no graph or planetary data.

This proposal is reversible while the examples are the only consumers.
Persisting addresses across releases will require a version and migration policy.
The [reference](../../reference/scene-nodes-and-renderer-resources.md) separates the working subset from the proposed extensions.

## Reality and identity

A reality is one graph instance. Its implicit origin frame `world` is sufficient for a local scene. The host chooses a vocabulary for each graph. A repository can publish several independent modules. Each registers only its own contributions and declares what it needs. The graph schema exports the currently registered vocabulary. An export with no domain modules must let the application play an authored scene with a camera, geometry and a light.

The parent edges form a rooted tree of placements. The whole graph can also carry typed references. A planet can have a system as parent and orbit a barycenter. A ring fragment can belong to a ring and orbit a planet. Groups and clusters can be omitted. A spatial search index can subdivide space independently of these relationships. Refilling a cache or changing a level of detail must preserve identity. Bind durable addresses to a generator revision and a reality, and distinguish an unavailable revision from an absent entity.

## Ownership and registration

| Owner | Registers or supplies | Must preserve |
| --- | --- | --- |
| Latentverse | Entry types, allowed parent relationships, property rules and point queries | Stable identity, deterministic evaluation, provenance and explicit missing values |
| An optional domain module | Its kinds, legal parents, units, local frames, time evolution and property providers | Other modules' facts, the meaning of existing seeds and the caller's units |
| A rendering adapter | A resource ID or generated result, its representation and required capabilities | Local dimensions, material and lighting intent, and a reason when it cannot draw |
| Navigator | World selection, clock, camera, trusted resource roots and engine negotiation | User choices and the last usable view when a request fails |
| Ray | Supported rendering and simulation forms, local geometry, dynamics, acceleration structures, light transport and display | Independent scene playback and the ability to trace nearby geometry at local precision |

Register the engine capabilities required by adapters before installing those adapters. Keep graph evaluation usable without a renderer. The current host registers Ray on its behalf using the forms it advertises. The engine still owns the meaning of each form.
A kind declares its stable name, allowed parents and properties.
One parent owns the placement of an instance.
Other relationships, such as the liquid supporting a boat or a lamp illuminating a building, are references and must never silently reparent either instance.
Reject ambiguous registrations, cycles and invalid coordinate sets.
Removing an optional provider leaves independent facts and assets usable.
Report a missing dependency to consumers that actually require it.

## How a module offers an entity

1. Register the kind, allowed parents, candidate count, stable ID prefix, eligibility rule, properties and any rendering adapter. Authored instances may instead be named explicitly.
2. When asked for the children of a parent, evaluate inexpensive necessary conditions first. Draw only the uncertain part, keyed to the candidate and property. Supply a reason for an absent candidate. Missing input is distinct from physical impossibility.
3. Share causes through named graph properties. A young system may have several simultaneous candidates such as a dust cloud and forming planets. Competing candidates need an explicit shared constraint and stable tie breaking. Registration order must never pick the winner.
4. Expose local properties independently of drawing. A material or atmosphere provider can serve any compatible surface. A renderer may ask for a cheap representation first. A kept system retains its population across changes to generation rules.

A thin ringworld around a red dwarf illustrates the intended division of work.
A hypothetical habitat module would decide eligibility and occurrence, then define a rotating frame, a finite width and coordinates along, across and inward from the strip.
Centering would be an explicit model assumption.
The module would supply the local surface, motion and illumination constraints. Material, atmosphere, liquid and life providers could reuse those conditions.
A surface normal, effective gravity and the direction toward a light are separate quantities. None implies a spherical host.
A habitable zone alone cannot establish that plants or liquid water exist.
No ringworld generator, frequency or stability model is part of this prototype.

## Locations, time and scale

- A durable identity is scoped to a world revision and an entry ID. Two instances can share one asset.
- Each placement names its parent and gives a transform in that parent's frame. Geographic positions use north and east degrees and metres above a specified reference surface. Cartesian positions use metres in the named frame. A provider owns conversion between its frames.
- Use one simulation time in seconds from the world's epoch. Evaluate every link at that instant. Compare frames through their nearest common ancestor in double precision. Subtract nearby coordinates before converting a render packet to floats.
- A query names a target, a property, a frame, a point, a time and a footprint. Zero radius requests a point. An area result must define its statistic, weighting and actual support. A point sample cannot silently stand in for an average.
- A result carries a value and unit or a reason it is unavailable. A provider may ask another provider at the same point. Keep those results local to that request. Longer lived caches must distinguish world and provider revisions, target, frame, position, time and support.
- Schedule regional work outside the per-ray path. Prepare bounded local data and update it when its causes change. Avoid walking the graph per pixel or expanding an entire system to inspect a nearby object.

A buoyancy provider might sample surface height and velocity at several positions on a hull.
Reflections might need the mean slope and covariance over the projected area of a pixel on the same surface.
Both must agree on the liquid, frame and clock. The covariance alone cannot determine the motion of the hull.

## Observer travel and time

Navigator owns observer motion. Neither a flight nor a teleport advances the simulation clock. A moving observer can sample a different emission time from the same entity at the same observation time. Formation has a start and can span billions of years. An object may have ended before a local visit even though a distant observer can see its past. Preserve unknown dates. An observed colour or unresolved point of light alone cannot determine the source's physical identity.

The optional space module uses a flat three-torus. Each axis repeats after 2^90 metres. Crossing a seam preserves orientation, local offsets and time. Normalize before assigning spatial keys. The wrapped image of a galaxy must retain its ID. Use the nearest periodic image for local displacements. A light path requires its own travel history and may cross a seam more than once.

The proposed large-scale generator would sample a periodic density field for clusters, walls, filaments and voids. Coarse and detailed views must agree across seams and on return visits. Hardware budgets can change the detail used to estimate incoming light. They must preserve addresses, event times and the total contribution from unresolved populations. The atlas currently provides address arithmetic and a supplied lookback interval. It does not generate those fields or calculate cosmological light paths.

## Rendering boundary

A module may provide an authored resource, a deterministic generator, or a physical property with no picture.
An adapter resolves a renderable into engine forms such as analytic primitives, tessellated patches, triangle meshes, splats, materials and lights.
It declares the forms it requires.
The graph may name a resource. Only the host chooses files, executables and trusted modules.

For composition, an adapter will also need local bounds, a transform, a validity interval, a requested scale and a rule for selecting a distant representation.
A camera, infinite floor, global sky or simulation settings authored for standalone playback require an explicit policy before composition.
An approaching moon must keep its apparent position, angular size, sun direction and identity as its representation changes.
A caller must be able to distinguish an unavailable representation from an empty region.

## Compatibility checks

1. Run the local scene graph without domain modules, then register Ray and confirm that engine forms add no astronomical kinds. Ask for a child in its parent's frame and in a sibling's frame. Change the time. Local offsets stay fixed while a distant body moves.
2. Load the original scene in Ray alone. Resolve the same resource by graph ID and compare the local view, including reflected and refracted geometry.
3. Remove a provider, change the footprint or request an unsupported form. Inspect the reason and confirm independent queries still work.
4. Before enabling composition, compare local hit precision, memory and frame time against the same standalone scene. Include a scene without any planet and a view at the transition between body representations.

## Alternatives and costs

Embedding planetary logic in the ray tracer would force geometry-only clients to understand a world model.
Flattening scenes into system coordinates would couple small objects to orbital coordinate precision.
Putting every mesh vertex or wave sample in the graph would make camera movement a graph update.
Keeping instances, samples and local render data separate costs a translation step and requires explicit versioning across repositories.
