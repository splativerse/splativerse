---
id: 01.011.R
domain: world
mode: reference
related:
  - "[[ADR-105]]"
  - "[[ADR-106]]"
  - "[[ADR-108]]"
  - "[[ADR-109]]"
aliases: []
---

# Independent modules and verification

**M7 delivery plan · 30 December 2026.** Start by showing which modules
a session can actually use. The first release should answer a concrete
question without opening Ray. If a flower is missing, did a provider fail
to load or did the ground exclude the plant? A recorded viewer census
can then show whether the display budget left it out.

[Integration roadmap](integration-roadmap.md) · [M7 field tests](milestone-7.md#five-review-points) · [Optional providers #33](https://github.com/splativerse/splativerse/issues/33) · [Diagnostics #17](https://github.com/splativerse/splativerse/issues/17)

## Delivery order

The steps below are proposed. Start with the existing providers in place. The [field tests](milestone-7.md) describe
the outcomes we want on a planet. These steps describe how to ship them.
Each step ends with an integration review against the last working build.

| Step | Work | Evidence needed to advance |
| --- | --- | --- |
| 1 · Inventory and checks | Add read-only discovery to the application. Use the existing local, atlas and region profiles. Start with a scene, a living region and a profile without Life. | Resolve an authored asset headlessly. Show the provider, revision and evidence for each claim. Detect an intentionally broken claim. Explain a missing input and a measured zero differently. |
| 2 · Lifecycle and replay | Select trusted local packages, validate changes and record the resolved profile for a session. | Disable a provider in a copy of the profile, inspect dependants and restore it. Reject an incompatible update without changing the working session. Reopen a pinned world and reproduce its observations. |
| 3 · Establish the control | Reconcile the Life and Bodies population branches, regional queries and the application checks. Review Navigator command chaining separately. | A clean build can trace a flower, an opening, a chip and an empty region across eviction. Compare the saved worker manifest and the optional habitat profile. Confirm the same scene works with no generator. |
| 4 · First Rust providers | Port a Lithos fragment family and a Plantae tuft and flower. Let Botanist place them on the same surveyed ground. Use the existing substrate and material observations first. | Demonstrate the [shared patch](#one-patch-three-independent-providers), compare each provider with its reference, then substitute or remove each independently. Publish coverage gaps per study. |
| 5 · Extend the world | Complete the remaining generator families. Extend the same contract to Orbis, Materials, Atmos, Hydros and Sonus. Connect formation and inventory to Astra, Cosmos and Nebulae as evidence becomes available. | Repeat on contrasting sites, including exposed rock, frozen ground, vacuum and a non-water medium. Explain missing formation inputs. Verify the moving weather and audible signal at the requested epoch. |
| 6 · Review and retire | Compare ordinary flights, actual page budgets and clean restores. Remove superseded paths individually. | Each removal passes the [retirement test](#when-code-can-leave). A new checkout reproduces the supported routes with the old path absent. |

A verified step can ship independently. Keep experimental changes to
habitat, appearance, placement budgets and Ray defaults separately selectable
so a failed comparison can be attributed to a single change.

## What exists today

From the integration workspace the following commands expose existing
contracts. In a sibling checkout layout run the graph commands from the
application checkout and use the installed Ray executable.

```sh
./splat graph --profile local --schema
./splat graph --profile atlas --schema
./splat graph --profile region --schema
../ray/build/ray --forms
```

The regional review exported 47 extensions, 106 observation providers and
225 properties. These are rows in one selected schema. An extension may
appear in several profiles. A successful export establishes registration.
It says nothing about a particular site's suitability or the pixels on screen.

[Structures](https://github.com/splativerse/structures/tree/8c476d9)
already provides a Rust adapter for one geographic group of local meshes,
lamps and clearings. The existing scene node names an asset and its parent.
Bodies resolves the anchor. The trusted manifest supplies local resources,
yaw and scale. [Ray](https://github.com/splativerse/ray/commit/6f5abefc)
accepts the placement. The adapter can export its augmented graph separately.
Keep simultaneous groups, persistent catalogue edits and per-instance picks
open under [#15](https://github.com/splativerse/splativerse/issues/15).

## Responsibilities and registration

Follow [ADR-105](../architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md).
A module has an independently selectable identity, contract, tests and
release revision. A repository can supply several modules. Start with a
Rust library and a small executable adapter for a new generator. Split
repositories when ownership or release schedules warrant it. Existing
C++ providers can implement the same contract. A stable dynamic library
ABI and live unloading are separate decisions.

```mermaid
flowchart LR
  Host[Splativerse profile and trusted packages] --> Resolver[Latentverse registrations]
  Providers[Independent providers] -->|offers and requirements| Resolver
  Resolver -->|selected observations| Query[Headless query and explanation]
  Resolver -->|resolved inputs| Generator[Provider generation]
  Generator -->|local representations| Adapter[Scene or audio adapter]
  Engine[Ray forms and limits] --> Adapter
  Adapter -->|supported inputs| Ray[Ray]
  Navigator[Navigator and CLI] --> Host
```

- **Splativerse** discovers trusted packages, selects providers and owns
  lifecycle changes, saved selections and verification records. Navigator
  displays the same results as the CLI.
- **Latentverse** validates registrations and resolves typed relationships,
  units, requirements and provenance. Keep the schema small. A bounded
  region query can regenerate individual identities without retaining all
  possible instances in the graph.
- **Providers** declare supported observations, targets, coordinate frames,
  units, sampling limits, required and optional inputs, generator revisions,
  representation choices and bounded verification cases. Each result can
  explain its source, seed lineage and omissions. A capability may have
  several implementations. Resolve ambiguity in the selected profile.
- **Ray** advertises supported forms, handles representation cost and renders
  local geometry, materials, optical media and light. The audio path consumes
  resolved listener inputs. Neither path infers a biome from a module name.

Keep the installation record small. It identifies a trusted entry point,
package revision and supported contract versions. Discover the actual
vocabulary from executable registrations. Worlds and profiles carry logical
IDs. Only the host maps IDs to programs. Record a resolved selection beside
the world, including provider and generator revisions, configuration,
resource digests and seed scheme. Keep existing IDs and random streams
stable through a rename or port.

## Proposed CLI

**Design only.** Implement the first two rows before adding writes.
Use the same application service for headless operation and session queries.

| Command under `splat module` | Result |
| --- | --- |
| `list`, `info ID`, `capabilities ID`, `dependencies ID`, `graph` | Selected profile, providers, declared outputs, missing inputs, dependencies and reasons for selection. |
| `check ID`, `test ID`, `verify --all`, `doctor` | Check registration and compatibility, run one module's fixtures, exercise the selected profile, or diagnose missing and conflicting requirements. |
| `explain ID --at ADDRESS` | Trace one bounded request from the selected world through decisions, omissions, fallback and observed delivery. Include time, footprint and resolution where relevant. |
| `install PATH`, `enable ID`, `disable ID`, `update ID`, `reload ID`, `remove ID` | Manage a trusted local installation or profile selection. Show the affected consumers and saved revisions with `--dry-run`. |

Default to one line per module. Use `-v` for evidence and refusal reasons,
`-vv` for individual decisions, and versioned `--json` for automation.
Offer `--profile` without modifying the current session. Bound probes by
time and output size. A failed requested check must be detectable through
the exit status. Unavailable optional inputs remain visible in reports.

Track four independent facts for each capability.

| Fact | Evidence |
| --- | --- |
| Advertised | The selected executable declares the capability and revision. |
| Available | Requirements and the particular requested representation can be satisfied in this profile. |
| Verified | A named probe ran successfully against these revisions, configuration and inputs. Show failed, untested, skipped and stale checks explicitly. |
| Active | A session actually invoked the provider for this request. Report generated, admitted and presented counts separately when observed. |

For example, a verified provider may return zero plants on a sterile coast.
With Life disabled, the same question has no selected provider. If a worker
returns 100 tufts and the viewer admits 60, the report should identify the
40 omissions and the relevant budget. If no presentation evidence exists,
leave presentation unknown. A valid fallback verifies only the path exercised.

### Lifecycle rules

1. Inspect a local candidate and its origin before enabling it. Reject
   unsupported contracts, cycles, missing required inputs and unresolved
   competing providers. A trusted probe can run without a live viewer.
2. Stage and verify a proposed selection separately. Publish it atomically
   for a new session or at a controlled reload boundary. On failure keep
   the previous selection and report the cause. Initially allow restart
   when a provider cannot be replaced safely in a running session.
3. Disabling changes selection. Removing retires an installation. Preserve
   pinned revisions needed by existing worlds and report what prevents
   removal. Never silently substitute an implementation on restore.
4. Key verification results by the resolved inputs, provider, contract,
   fixture and relevant backend revisions. Invalidate affected results when
   those change. Distinguish a missing GPU from a failed geometry test.

## Generator ownership

Names below describe target responsibilities. Bind them to existing
registrations where that preserves an identity. The [Studies](https://github.com/splativerse/studies)
programs supply experiments and reference cases. Production rules and
assumptions belong in versioned providers.

| Module | Owns | Starting point or control |
| --- | --- | --- |
| Cosmos | Periodic large-scale structure, voids, walls, filaments, clusters and galaxies | Bodies atlas and T³ seam queries |
| Nebulae | Diffuse matter, dust distribution and stellar nursery environments | Seeded column and obscuration cases |
| Astra | Stellar populations, spectra, evolution and radiation | Bodies stars and companion controls |
| Orbis | Planetary inventory, regional geology, landforms and environmental constraints | Bodies system, landform, drainage and exposure |
| Atmos | Gas columns, pressure layers, fronts, clouds and precipitation | Weather and column providers, vacuum and deep gas |
| Hydros | Liquid and ice properties, phases, shoreline and wave conditions | Liquid and ice providers, water and methane cases |
| Lithos | Fracture, wear, source-scaled debris, deposits and stone footprints | Bodies Lithos and mineral regions |
| Materials | Surface response and mixtures of exposed material at a footprint | Substrate, regolith, soil and material studies |
| Plantae | Growth, branching, organs, morphology and decomposable representations | Life generation, growth and plant geometry |
| Botanist | Establishment, competition, shade, clonal patches and communities | Life placement, regional admission and the prairie pilot |
| Sonus | Environmental sound sources, propagation and listener observations | Sonus and acoustics studies, existing wind and contact controls |
| Structures | Local authored assets and optional construction generators | Scene adapter and survey marker |
| Events | Time-dependent occurrences and their consequences | Epoch and replay controls, future generators |

The observable universe is the widest query scale. A local request can
start at any resolved frame. Trace formation evidence where available
without forcing a galaxy simulation to inspect a rock. Use local conditions
within each body. A single planet label cannot select all of its habitats.

## Porting a study

1. Pin a study revision. Inventory every generative input, range, interaction,
   default, random stream and output family, including controls the graph
   cannot supply yet. Track each as matched, intentionally changed with a
   reason, or open. Separate browser controls from generation.
2. Capture small reproducible fixtures before translation. Include a
   characteristic case, a boundary, and a contrasting or missing-input
   case. Rotate deeper checks. Preserve the original study independently.
3. Port the rules to a Rust library with explicit inputs and owned outputs.
   Verify IDs, choices and replay exactly where promised. Set numeric and
   distribution tolerances per observable before comparing morphology,
   coverage, motion and visual output. Document deliberate changes to
   random streams under a new revision. Every parameter needs an accounted
   outcome before claiming parity.
4. Register the provider and run the same query through the ordinary host.
   Compare complete page cost including transfers, peak memory, time to first
   useful result, median and p95, and CPU and GPU work separately. Check
   invalid input and cancellation. A kernel benchmark cannot predict the
   session budget.
5. Consider WebAssembly for the study UI after native parity. Keep browser
   rendering independent. Review reference and redistribution rights before
   shipping assets, data or weights.

### First parity records

Pin both the [earlier study control](https://github.com/splativerse/studies/tree/6e16e25)
and the [expanded study set](https://github.com/splativerse/studies/tree/aa54ea8).
A change in the reference between comparisons must be explicit. Begin with
one passing case and one challenging case per family. Keep a coverage table
of parameter, reference revision, probe, expected result, tolerance and status.

| Family | Compare first | Preserve through later port stages |
| --- | --- | --- |
| Lithos | Fresh fracture and transported clast at the same source scale | Bedding and joint directions, rounding, size distribution, burial, footprint, exposed material and fine cover |
| Plantae | A single shoot and a flower rising through tall grass | Branching and sweep axes, roots, leaf and petal geometry, pigmentation, maturity, wind response and decomposition across distance |
| Botanist | A clear patch and the same patch beneath a canopy | Parent and clump IDs, exclusion by substrate and stones, protected bases, shade tolerance and a reproducible order for increasing density |
| Atmos | A cold front and a pressure-limited gas deck | Spatial extent, activation at saturation, layer phase, shadow position and repeatability over time |

For example, record one flower's parameters, parent ID, height, stem tip
and visible coverage at each camera hold. A passing silhouette comparison
cannot cover a missing growth control. A matching plant count cannot cover
a change in which roots survived.

## One patch, three independent providers

Start with one square metre of exposed ground and its surrounding contacts
on 5158/p3. Record the same frame, epoch, survey footprint and terrain
revision for all queries.

1. Lithos supplies stone positions, sizes, burial and occupied areas.
   Saturated ground can reject fine candidates before allocating geometry.
2. Plantae supplies growth envelopes for a tuft and a flower. Botanist uses
   those observations, moisture and free ground to place related clumps.
   Protect bases across layers, allow suitable understory in shade and
   preserve established IDs as density rises.
3. Inspect the same patch without Life, without minerals and on a sterile
   or frozen control. Change request order across a page seam. Trace one
   accepted shoot and one refusal to their inputs. Confirm that optional
   omissions cannot be mistaken for measured empty ground.
4. Account for each contribution once across geometry, grouped splats and
   surface material. Compare the patch to a full enumeration, then widen
   to neighbouring pages, a rolling prairie and a forest opening. Fly out,
   evict, return and restart. Keep the first material and budget changes
   independent of the generation comparison.

## When code can leave

Keep a retirement record with the old entry point, its consumers, replacement,
last compatible revision, test evidence and recovery route. Retire one
production path per review. Preserve independent experiments, reference
assets, saved data and unmerged work.

| Candidate | Action and proof |
| --- | --- |
| Hardcoded provider choices in `runtime/profiles.py` and launcher wiring | Extract trusted resolution into the host registry. Remove duplicated selection only after local, atlas, region and omitted-provider profiles agree, including rejection of untrusted paths. |
| Repeated placement and geometry rules across Life, Bodies and study adapters | Assign one production owner per decision. Keep C++ as a comparison until Rust passes the same manifests, seam cases, identity checks and cost review. Retain a reader or explicit migration for old saves. |
| Prairie-only build wiring, shape overrides and private environment switches | Replace with a selected, revisioned community provider. Require the ordinary launcher to reproduce the site and replay archived manifests. Keep the experimental control. |
| Fixed renderer assumptions about repeated meshes and trial LOD switches | Compare per-asset eligibility with cheap exact geometry. Keep light ownership, occlusion and the attached-scene return route stable before removing a heuristic. |
| Temporary tracing, duplicate launch scripts and generated outputs | Separate diagnostics from runtime, check callers and prove clean regeneration. Archive unique recordings and keep unmerged trees intact. |

Do not discard working C++ systems by language or age. Keep the existing
graph runtime, observer controls, Vulkan renderer, frame math and fast terrain
sampling unless a measured replacement warrants changing them. Defer live
terrain diffusion, moving runoff over terrain, a general curved primitive,
camera focus and Animalia. Human-scale motion can advance while the seeded
geological snapshot stays fixed.
