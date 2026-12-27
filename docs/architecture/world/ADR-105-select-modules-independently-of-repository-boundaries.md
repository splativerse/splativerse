---
contract: adr/v1
kind: decision
verb: constrain
capability: entities
basis:
  - precedent: ADR-101
  - precedent: ADR-104
  - operator: aaronsb
    level: directed
    said: dont forget that one repo might have more than one module in it
    via: Splativerse architecture discussion, 2026-12-26
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: Two profiles use different modules from the same checkout and export different schemas.'
  - 'see: A failed generator registration leaves an authored instance inspectable.'
status: accepted
date: 2026-12-26
deciders:
  - Aaron Bockelie
related: [ADR-101, ADR-104]
---

# ADR-105: Select modules independently of repository boundaries

## Summary

A repository is a development and distribution boundary. A module is an independently selectable unit of capability. A profile chooses the modules for a session. Several modules can share a repository, build or executable without inheriting each other's requirements.

This costs explicit declarations and tests for partial configurations. The packaging choice is **reversible**. Changing public module IDs becomes expensive once profiles and saved realities depend on them.

**Probe.** Can a world use an authored instance while omitting the generator for its kind? Can an independent client inspect it without a renderer?

**Inversion.** One plugin per repository couples unrelated features. One repository per capability makes related changes harder to coordinate. Let developers group source by ownership and users select behaviour by capability.

## Context

A building can be placed by an author or generated because a settlement has builders and suitable ground. Only the second operation needs evidence about the builders. Treating every dependency of the generator as a prerequisite for opening the building would also burden a geometry viewer.

## Decision

1. Give each module a stable ID and revision. Declare the capabilities it provides and requires, its schema contributions and any resources it uses. Preserve those IDs across source moves. A repository revision identifies the code used to build a module.
2. Let the application resolve a profile to a specific set of trusted providers. Report missing, conflicting or cyclic requirements with the dependency path. Loading a checkout never implicitly enables all its modules.
3. Validate each contribution before publishing it. Graph requirements include node kinds, edges, properties with units and engine forms. A failed registration leaves prior contributions intact. A profile missing a required module must report failure. Independently usable profiles remain available.
4. Separate the ability to describe an instance, generate candidates, sample facts and present a view whenever these operations have different prerequisites. A missing generator cannot establish that a region is empty. A missing renderer cannot invalidate a graph fact.
5. Expose the resolved module IDs, revisions, requirements and origins for inspection. Derive the graph vocabulary from executable registrations. A profile selects providers and a world describes instances. Neither duplicates the schema.

The same selection rule applies to session clients. A UI module consumes the session interface. It needs no graph extension merely to draw a menu. Ray can advertise rendering and simulation forms independently of the modules that produce scene descriptions.

## Consequences

A change to a generator can be reviewed alongside related geometry while leaving a viewer usable on its own. Profiles need reproducible provider choices. Check the smallest useful profile and one omitted requirement alongside the complete showcase. Keep shared utilities private unless another module needs a published contract.

Static registration is sufficient to demonstrate selection. Dynamic library loading, live unloading and a stable binary interface remain separate decisions.

## Alternatives considered

- A single plugin per repository makes the broadest dependency set apply to every use case.
- Splitting every module into a separate repository forces source layout and release coordination to follow runtime composition.

## References

- [ADR-101](ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md) assigns graph, spatial and rendering responsibilities.
- [ADR-104](ADR-104-make-the-user-interface-a-replaceable-module.md) defines the session boundary.
- The [integration roadmap](../../reference/integration-roadmap.md) maps the principle to repositories and example profiles.
