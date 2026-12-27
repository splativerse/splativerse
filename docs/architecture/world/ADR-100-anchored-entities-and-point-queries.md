---
contract: adr/v1
kind: spec
capability: entities
decided_by:
  - ADR-101
status: accepted
deciders: [splativerse]
date: 2026-12-26
related: [ADR-101]
---

# ADR-100: Anchored entities and point queries

## Purpose

Specify how a caller locates an instance and asks for a property there. The [architecture decision](ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) assigns responsibility for identity, spatial selection and rendering. The [scene reference](../../reference/scene-nodes-and-renderer-resources.md) describes the working subset. The remaining rules below are requirements for integration.

## Create and place an instance

1. Scope a durable address to a reality, generation revision and instance ID. Report an unavailable revision separately from an absent entity. Multiple instances may name the same asset. A persistent format will need a migration policy before release.
2. Register the kind, legal parents and property rules. An authored instance supplies its ID. A generator supplies a bounded candidate count, stable ID prefix and eligibility rule. Evaluate necessary conditions before drawing from the seed. Key each draw to the candidate and property. Distinguish missing input from ineligibility.
3. Let compatible candidates coexist, such as dust and forming planets. Express competition as a shared constraint with a stable tie breaker. Registration order must never choose the winner. A kept world retains its population.
4. Name one parent and a transform in its frame. Supply complete Cartesian coordinates in metres or, where supported, north and east degrees and metres above a named reference surface. The frame provider defines conversion and defaults. Reject mixed or incomplete coordinates.
5. Evaluate the placement chain at one simulation instant. Transform through the nearest common ancestor in double precision. Subtract nearby positions before converting to floats for Ray. Moving the parent preserves a child's local dimensions.

A surface provider could use distance along and across a rotating strip and height above it. Liquid, air and plant providers can use its local conditions if their requirements are met. Keep surface normal, effective gravity and light direction distinct. This example requires no spherical host or habitat generator.

## Query a property

| Input or result | Contract |
| --- | --- |
| Target and property | Name an instance and a registered property. The target can differ from the frame containing the point. |
| Point and time | Supply a frame, three local coordinates in metres and seconds from the provider's declared epoch. Convert epochs explicitly when combining providers. |
| Footprint | Zero radius asks for a point. A provider accepting an area defines the statistic, weighting and actual support. Report unsupported footprints. |
| Result | Return a value in the declared unit or a reason it is unavailable. Preserve provenance for the underlying facts. |

A provider can ask another provider at the same point. Memoize results within the request. A shared cache must also distinguish reality and provider revisions, target, property, frame, coordinates, time and footprint. Refresh bounded regional data when its inputs change.

For example, buoyancy can use surface heights and velocities sampled at several points on a hull. A reflection can use mean slope and covariance over a pixel's footprint. Both consumers must agree on the liquid, frame and time. A slope distribution alone cannot determine hull motion.

## Optional space and history

The Bodies atlas separates periodic addresses from formation history. Either extension can be omitted. Its example space repeats every 2^90 metres on each axis. Normalize addresses before assigning spatial keys. A seam crossing preserves the entity ID, orientation, local offsets and time. Use the nearest periodic image for local displacement. A light path can cross a seam several times and needs a separate history.

Moving or teleporting the observer leaves simulation time unchanged. The atlas history example uses billions of years from a chosen origin and subtracts a supplied lookback interval to obtain emission time. Record the start and duration of formation separately from the end of an object’s lifetime. Preserve unknown dates. A distant observer may see an earlier phase of an object that has since disappeared.

The atlas implements address arithmetic and coarse age queries. Deriving light travel times and generating clusters, filaments and voids remain future work. A future population model must agree across seams and return visits. Hardware budgets can change representation detail while preserving addresses, event times and the combined light of unresolved sources.

## Compose a local view

An adapter declares its required engine forms and produces a representation for the requested scale. The host resolves trusted assets and executables. For joint rendering, supply local bounds, a transform, a validity interval and a rule for switching detail. Explicitly decide how to handle standalone cameras, infinite floors, skies and simulation settings. Distinguish unavailable representations from empty regions.

Check a child's position in its parent's frame and in a sibling's frame as time changes. Remove a provider or request an unsupported footprint and check both the reason and an independent query. For a composed scene compare reflections, refraction, local hits, memory and frame time with standalone playback. During approach to a moon, preserve its identity, apparent position, angular size and direction of illumination across detail changes.
