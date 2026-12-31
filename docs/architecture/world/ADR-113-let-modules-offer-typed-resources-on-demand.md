---
contract: adr/v1
kind: decision
verb: add
capability: rendering
basis:
  - precedent: ADR-101
  - precedent: ADR-105
  - precedent: ADR-106
  - precedent: ADR-108
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: A headless query lists a procedural material and its physical inputs without creating textures.'
  - 'see: Two consumers request different resources from the same pinned observation and report what they used.'
  - 'see: A compatible new provider works without edits to the graph engine, launcher, Navigator or Ray.'
status: proposed
date: 2026-12-31
deciders:
  - Splativerse maintainers
related: [ADR-101, ADR-105, ADR-106, ADR-108, ADR-109, ADR-110]
---

# ADR-113: Let modules offer typed resources on demand

## Summary

A module can offer several ways to use one observation. A tree can supply
a mesh, a Gaussian hierarchy, a procedural bark texture and a collision
shape. A ground survey can supply an entire material field directly.
Each consumer selects a compatible form within its budget. The original
observation remains queryable with every renderer closed.

## Context

[ADR-108](ADR-108-resolve-surface-populations-before-choosing-render-detail.md)
separates establishment from drawing. A similar boundary is needed for
shared materials, volume data and nonvisual outputs. A shader digest tells
us which program was packaged. It cannot tell a consumer what the bytes
mean, when to request them, or whether a frame used the result.

Today a Rust package groups optional Studies kernels. A surface worker can
report their registration while delivering existing meshes to Ray.
Standalone dispatch checks compare buffers. The decision below describes
the contract needed to connect those paths.

## Decision

Use a versioned resource offer tied to a provider and its observation.
Keep discovery headless. Resolve physical inputs lazily in Latentverse,
then negotiate representation and execution outside world generation.

```mermaid
flowchart LR
  Host[Splativerse] -->|trusted selection| Graph[Latentverse]
  Module[Independent module] -->|facts, rules and offers| Graph
  Client[Navigator, CLI or Python] -->|inspect| Graph
  Graph -->|pinned observation and compatible offers| Worker[Scene or service adapter]
  Consumer[Ray, physics, sound or another provider] -->|form, quality and budget| Worker
  Module -->|recipe, asset or executable| Worker
  Worker -->|bounded resource or work description| Consumer
  Consumer -->|selection and use report| Worker
```

- **Splativerse** resolves logical IDs to trusted installed code and assets.
  Save the selected versions. A scene cannot supply an arbitrary program
  path. Navigator, the CLI and Python inspect the same observations.
- **Latentverse** validates dependencies, units and provenance. It retains
  identities, observations and offers. GPU handles and cache residency
  belong to the executing host. A facts-only provider needs no GPU.
- **Modules** own the domain rules, stable identities, material origins and
  implementations. Prefer Rust for new providers. A module may supply
  data, an authored asset, a CPU recipe, a GPU program or several equivalent
  implementations. Providers can consume each other's declared outputs
  through explicit dependencies. Reject cycles during resolution.
- **Adapters** bind inputs and translate frames, negotiate supported forms
  and report what was delivered. Looks remains the surface adapter while
  domain-specific generation moves to its owners.
- **Consumers** own scheduling and residency. Ray selects detail separately
  for the camera, reflection and shadow passes. It manages device memory,
  dispatch, barriers, lifetime, lighting and presentation. A physics or
  audio consumer can request its own output without opening Ray.

### What crosses the boundary

| Record | Minimum information |
| --- | --- |
| Observation | Stable entity or population key, seed lineage, provider and rule revisions, resolved dependencies, physical frame, footprint, units and epoch where applicable |
| Offer | Output meaning and version, layout, supported extents and accuracy, implementation identity and digest, required features, resource bounds and compatible alternatives |
| Request | Observation reference, requested form, sampling domain and resolution, quality target, memory and work limits |
| Result | Actual form and extent, source revisions, resource reference or execution description, measured size, omissions, fallback or failure reason |

The first implementation should reuse existing graph declarations and
scene forms. Consumers match versioned semantics, never a species or
module name. A GPU implementation also declares buffer and image layouts,
access modes, dispatch limits and scratch requirements. Validate these
before scheduling. Keep reusable results on device when possible.

### Materials and other resources

Any module can supply physically based rendering (PBR) textures as an
authored set, a procedural function sampled directly, or a recipe baked
into bounded tiles. Declare the common coordinate frame, physical scale,
orientation, filtering and valid footprint. Specify colour space, normal
basis and handedness, height units and channel packing. Identify optional
channels and defaults. Derive matching colour, normals, roughness, height
and occlusion from the same realization. A material may also supply
metalness, emission, transmission or other supported properties.

Materia can resolve interaction rules such as wetting while preserving
the source and locked finishes. A collision service can query friction
without baking maps. A sound provider can consume an absorption spectrum.
Other offers include instances, optical pieces, Gaussian fields, occupancy,
extinction, velocity, signed or unsigned scalar measurements and audio
buffers. Each form needs a consumer that understands its physical meaning.

### Preserve the observation

Request aggregate coverage directly when the provider supports it. Avoid
expanding every intermediate leaf. Carry represented area, material mix
and uncertainty across scales. A coarse estimate cannot establish the
identity of an individual. When representations overlap, account for
coverage and shadowing once. A visual gap cannot erase an established root.

Key cached results by the observation and relevant input revisions,
implementation, form, sampling domain and quality. Eviction, a different
lens or a smaller budget may change the chosen representation. They must
preserve generation decisions. Cancel obsolete requests, discard late
results and release resources after their final use. Report unsupported,
unavailable, empty, deferred and failed results separately. Use a compatible
fallback only when declared and record why it was chosen.

### Replace one decision at a time

Give each domain decision one authoritative implementation in a selected
profile. Several representations may consume it. A comparison build may
run a second implementation for measurement, with no effect on the world.
Record the incumbent, its callers and the condition for removing the
comparison switch when introducing its replacement.

At promotion, move supported callers and remove superseded runtime branches,
selectors and build wiring together. Keep a pinned revision and a replay
fixture for historical comparison. When a supported reader needs an older
format, translate at the boundary where possible. Keep a distinct fallback
only for a named capability gap, with a test that exercises it and a report
that identifies the selected path.

## Consequences

A new module using existing forms should require only installation and
selection. A genuinely new form requires agreement with its consumers.
The cost is versioning, validation and diagnostics across that boundary.
Keep registration, selection, execution, consumption and visible effect
separately observable. Retain headless and partial builds.

A central switch over provider names would require host changes for each
new module. A universal raw shader interface would leave layouts, physical
meaning and safe resource limits implicit. A fixed mesh pipeline would
force distant fields and nonvisual consumers through unnecessary geometry.

## Acceptance

Follow the [delivery plan](../../reference/module-delivery.md#m73-resource-delivery).
Check an aligned procedural material under two lights, read its physical
source headlessly, and repeat across eviction and a missing capability.
Then substitute a provider using the same forms. Demonstrate that the
graph engine, launcher, Navigator and Ray binaries remain unchanged.
