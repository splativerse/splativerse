---
id: 01.010.R
domain: world
mode: reference
related:
  - "[[ADR-101]]"
  - "[[ADR-102]]"
  - "[[ADR-105]]"
  - "[[ADR-108]]"
aliases: []
---

# Query a world before rendering it

**Planning checkpoint after [Ray #134](https://github.com/splativerse/ray/issues/134).**
Start with a question we can check against a generated world. Why does a
flower grow here, what kept the next patch open, and can we find both
again after releasing the data? A terminal should be able to answer
before anyone visits. The later flight tests whether Ray depicts the
same answer.

Track [the three milestones in #51](https://github.com/splativerse/splativerse/issues/51)
on [the work tree](https://github.com/splativerse/splativerse/issues/10).
The [baseline](#what-works-today) uses existing tools. The
[milestones](#milestones-and-review-points) propose further work.
[Milestone 7](milestone-7.md) remains queued.

## One small schema, many possible worlds

The registered schema describes **kinds of things and rules for finding
out about them**. A resolved entry describes one particular thing. Export
the schema without generating a population. Ask for one observation
without materializing every entry between the observer and the object.

```mermaid
flowchart TD
    Modules[Selected modules] -->|declare kinds, relations, rules and units| Schema[Registered schema]
    Query[Address or bounded region, epoch and resolution] --> Request[Graph query]
    Schema --> Request
    Index[Spatial index] -->|candidate IDs| Request
    Request -->|request dependencies as needed| Providers[Domain providers]
    Providers --> Facts[Resolved observations and stable IDs]
    Facts --> Inspector[Terminal, search and Navigator]
    Facts -->|on request| Adapter[Provider geometry and physical inputs]
    Adapter --> Ray[Ray local simulation and rendering]
```

Follow [ADR-101](../architecture/world/ADR-101-keep-the-reality-graph-independent-of-spatial-indexing-and-rendering.md)
and [ADR-108](../architecture/world/ADR-108-resolve-surface-populations-before-choosing-render-detail.md).
A placement path, an explanation of a property and a search for nearby
objects traverse different relationships. A camera tile can hold several
objects, and several tiles can refer to the same object. A property can
read a neighbouring observation without changing either object's parent.

### What each module contributes

| Question | Responsibility |
| --- | --- |
| What can I ask? | The module declares its kinds, permitted relationships, properties, units, required inputs and optional capabilities. The host checks registrations. A failed optional module leaves independent queries usable. |
| What could happen here? | The domain provider owns physical exclusions, conditioned distributions, units, applicability and assumptions. Identify competing outcomes and the rule revision. A fitted probability, a design choice and a physical limit have different meanings. |
| What did happen? | Resolve a named value at a stable address or in a bounded sample. Keep stated values, draws and consequences distinct. Report missing, unknown, unsupported, inapplicable and measured zero separately. |
| Why? | On demand, follow the inputs actually read. For a draw, expose the eligibility test, conditional odds, stable decision key and result. Explain rejection where it was evaluated. Name the first unavailable input or limit. |
| What should we simulate or see? | Providers can offer geometry, aggregates, materials and physical parameters. Adapters translate them to supported forms. Ray chooses local detail and performs local simulation. A missing visual form cannot erase a fact. |

Keep specialist calculations in their modules. A formula can ask another
registered provider for a value. A live circular dependency needs a
different model, such as an earlier epoch or a provider-owned bounded
solve. Reject unresolved cycles. A moving weather front may change today's
rain while the forest reflects many seasons of moisture.

### Stable variation at bounded cost

- Preserve the current 64-bit root seed. Record the reality, rule and
  provider revisions, supplied facts, relevant time and coordinate frame.
  Give independent decisions stable names within an entity. Query order,
  camera distance, thread scheduling and a new unrelated property must
  leave existing draws alone. A changed distribution needs a revision
  and an explicit replay policy.
- Use a shared regional cause for related variation and a separate local
  draw for individual differences. For example, Life's current
  [tuft rule](https://github.com/splativerse/life/blob/a40866a/placement.cpp#L114-L123)
  ramps from zero to full establishment chance as the fine soil fraction
  rises from 0.18 to 0.50. At 0.34 the chance is 50%. Passing that
  test alone cannot guarantee a place in the population.
  Record whether the site was impossible, the draw failed, a neighbour
  claimed the space, or the search stopped early.
- Bound a search by space, epoch, resolution and work. State the requested
  and achieved coverage, candidate count, omissions and stopping reason.
  An incomplete search cannot prove absence. Query enough neighbouring
  cells to resolve competition and deduplicate by stable owner and ID.
  Reject impossible branches early. A dense boulder bed can leave no
  exposed ground for loose stones.
- At distance ask for expected cover, variability and uncertainty. Compare
  these estimates with fine censuses over the same footprint. Preserve
  real gaps. Keep expected abundance, established entities, accepted
  placements and displayed proxies separate.
- Cache expensive observations within a measured budget. Regenerate
  unchanged entities after eviction. Reserve a stable address for later
  edits, removals or attachments. A future edit would need durable state.
  Avoid storing a permanent object or a complete explanation for every
  blade, stone or droplet.

## From the observable universe to a flower

The observable universe is the outer scale of interest. The atlas example
uses a flat three-torus (T³) for periodic addresses. Wrapping is a choice
of coordinates for this reality. It says nothing about how far an observer
can see. [Navigator's optional frosting](../architecture/world/ADR-102-keep-observer-addresses-independent-of-travel.md)
belongs entirely to the root icon.

The [studies](https://github.com/splativerse/studies) supply vocabulary,
examples and techniques. The registered providers and their declared
inputs determine the answer in a particular reality. These names describe
areas of responsibility. They do not require seven new repositories or a
mandatory chain of ancestors.

| Scale and study | What a provider could contribute | Distinction to preserve |
| --- | --- | --- |
| Cosmos | Cosmic web, void interiors and walls, filaments, nodes, superclusters, galaxy clusters, groups, galaxies and stellar populations | A galaxy can lie along a filament near a void wall. Record spatial relationships without forcing a second placement parent. A density estimate alone cannot identify a star. |
| Cosmos and Astra | Birth region, formation epoch, enrichment and material inventory shared by a star and its disk, followed by radiation, wind and remnant history | Sample composition conditional on the birth environment. Galaxy age alone cannot determine metallicity. Keep current position separate from birthplace. |
| Orbis | Accretion, differentiation, volatile inventories, gravity, rotation and thermal history | These constrain local possibilities. A global label cannot prescribe one biome. Leave unavailable history unknown. |
| Lithos, Hydros and Atmos | Relief, fractures, transport, surface phases, circulation, precipitation and shelter | Distinguish long-term exposure from a passing storm. Allow ice debris, bare rock, dry basins, deep envelopes and worlds without air or a solid surface. |
| Plantae | A world pool of lineages, site suitability, competition, growth form, individual stature and secondary growth | Test a windward meadow, a sheltered grove and exposed gaps on one body. Derive descriptive biomes from observations. Keep a sterile site distinct from an unselected Life provider. |

A local scene can start with stated conditions. An explanation should
stop at those inputs. A future viewer could collapse the schema by
provider and highlight the small set of dependencies read by one query.

## What works today

Run from the application checkout with the sibling builds in the
[programming guide](../../programs/README.md). These are separate queries.
There is no continuous generated path from a cosmic filament to a flower yet.

```sh
./splat graph --profile atlas --schema
./splat graph --profile atlas --path studio
../bodies/build/bin/atlas --with space --inspect world.topology </dev/null
../bodies/build/bin/atlas --inspect spiral.age < ../bodies/atlas/example.jsonl
../bodies/build/bin/system 14 --why p1.radius
../life/build/life_probe --schema
```

- The authored atlas places the studio through a supercluster, galaxy
  cluster, group, galaxy, star cluster, system, planet, moon and gallery.
  The planet separately orbits `centre`. The space probe reports
  `flat-3-torus`. The example galaxy's 13.6 Gyr age reads emission time
  and formation history. Web and wall generation remain study examples.
- The system query gives 1.91687 Earth radii and names mass, iron, ice
  and hydrogen as inputs. [Bodies](https://github.com/splativerse/bodies/blob/383fae3/system/rules.cpp)
  draws stellar metallicity around a solar reference, uses it in disk
  solids and giant odds, and conditions ice availability on the frost
  line. An independently sampled iron fraction leaves ancestry incomplete.
- [Life](https://github.com/splativerse/life/blob/a40866a/README.md#inspect-an-established-population)
  registers an established patch and supports lookup by ID within it.
  [Native Plantae](https://github.com/splativerse/life/blob/a40866a/plantae/README.md)
  has 23 study settings and 24 controls. The revision 3 live palette
  draws on one upright flowering form. Its [selection rule](https://github.com/splativerse/life/blob/a40866a/surface.cpp)
  uses lineage and root ID for eligible ground tufts. This describes
  morphology. It does not predict flowering time or explain establishment.

- One place that drops evidence is the
  [regional sampler](https://github.com/splativerse/bodies/blob/383fae3/sample/region_population.cpp#L306-L349).
  It skips failed candidates. An established population cannot report
  which soil test a rejected candidate failed. Try replaying one bounded
  cell with the original neighbour inputs and an optional trace before
  considering any permanent records.
- [The delivery worker](https://github.com/splativerse/bodies/blob/383fae3/looks/stream.cpp#L81-L92)
  measures base width from woody prototype vertices. It reserves ground
  for stems when placing fragments, including hidden stems. Before
  changing the palette, test whether replacing a visual proxy can move
  a rock. If so, give the physical footprint to its provider and version
  any placement change.

### Repeatable baseline

Run the [stand survey](../../tests/stand_field/README.md) twice. It uses
Bodies with Life and Ray's CPU land library for terrain support. It needs
no viewer or display. It is not yet a terrain-independent graph query.

```sh
survey=$(mktemp -d)
sh tests/stand_field/run.sh "$survey/a" ../ray
sh tests/stand_field/run.sh "$survey/b" ../ray
cmp "$survey/a/stand.json" "$survey/b/stand.json"
```

On 29 December 2026 five reports matched byte for byte. Each host covered
nine pages at epoch zero. Counts below are supplied centres inside a
closed disk of radius 2.5 nominal metres. Flowers are a subset of roots.

| Host | Nearest flowering root | Roots | Shoots | Flowers | Fragments | Nearby gap |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 5158/p3 | `growth-1-3516140522879324627` | 8 | 10 | 1 | 0 | All four counts zero |
| 17305/p2 | `growth-1-6472101788535306738` | 10 | 20 | 2 | 2 | All four counts zero |

The sterile 9354/p6 has no living census and still supplies minerals.
An empty disk on a living world does not explain *why* it is empty.
The survey uses the worker's placements. Renderer acceptance is a separate check.

Source checkouts at the baseline were Splativerse `99356b7`, Latentverse
`25fa836`, Bodies `383fae3`, Life `a40866a` and Ray `88e6061b`.
Use the appropriate relative Ray path for the workspace layout.

After compiling the terrain helper, three fresh runs of
`python3 -B tests/stand_field/stand.py` took 4.017, 3.979 and 4.112 s
on a Ryzen 9 9950X3D. Each used a separate `BLOCK_FIELD_OUTPUT`
directory containing a copy of the compiled `terrain` helper. Linux
`wait4` reported 238,084–239,868 KiB peak resident memory for the
largest process per run. This includes Python and worker startup in the
elapsed time. It does not measure simultaneous total memory, the cost
of one query or frame time.

## Milestones and review points

### 1. Explain a flower and an open patch

**At evidence review.** Trace the existing 5158/p3 root above from its worker
record to the registered population, lineage, suitability, establishment
and morphology decisions. Start with one 2.5 m disk, its required
neighbours and one decision trace. Use the nine-page survey as an
independent comparison. Preserve the current palette, seeds and saves.
Check the tracing cost against a run with identical inputs and no trace.
Avoid work proportional to the number of objects outside the query.

The acceptance test uses a bounded, headless
query that returns the same root and explains one rejected candidate
or reports why no such evidence is available. Compare the adjacent gap,
17305/p2, 9354/p6, missing Life and a deliberately truncated search.
Repeat after reversing query order, splitting the disk, eviction and
restart. Publish the exact invocation, inputs, IDs, explanations, peak
memory and elapsed time with tracing off and on. Record which cells
and providers were visited. Bound the first test to
the existing nine pages per host plus their required halo. Fail the
comparison if an incomplete search reports a proven gap, a trace changes
the census, or a query requires loading the entire planet. Review before
adding traits.

#### Measured result

Use the matching [Life decisions](https://github.com/splativerse/life/commit/ba9cf3b),
[Bodies sampler](https://github.com/splativerse/bodies/commit/67cd66a)
and [client](https://github.com/splativerse/splativerse/commit/61691f8).
The [commands](../../programs/README.md#explain-a-flower-and-a-gap-without-a-window)
and [checks](../../tests/stand_field/README.md#explain-the-decisions)
use ordinary mixed terrain and the registered `life.population`.

| Disk | Owner pages | Established roots and shoots | Rejected by soil |
| --- | ---: | ---: | ---: |
| 5158/p3 flower | 2 | 18 | 5 |
| 5158/p3 gap | 1 | 0 | 10 |
| 17305/p2 flower | 1 | 30 | 7 |
| 17305/p2 gap | 1 | 0 | 11 |

The 5158 flowering root saw 0.50385 fine soil. Its establishment chance
was 1. The 0.721 m primary tuft drew 7 in 64 against a threshold of 8.
Nearby, candidate `growth-1-7839098254421862222` saw 0.18448 fine soil.
The chance fell to 0.01401. Its 0.57354 draw failed. The 17305 flower
passed at 0.72810 probability with a 0.10770 draw and a separate
flowering draw of 0 below 2. Both empty disks had actual proposals.

The original 27-page JSON report remained byte-identical. The checks
compared traced replies with untraced records, split each disk, reversed
the page order and restarted the worker. A separate weak-reference test
verified population release with the trace retained. A truncated trace,
a missing biosphere provider and a sterile host all withheld an emptiness
claim. Sixteen Life checks, 25 Bodies checks with Life and two without
Life passed. No new renderer route was required.

On the same Ryzen CPU, 40 warm two-page queries after two warmups per
mode gave these worker measurements. Each row used a fresh worker.

| Reply | Bytes | Median ms | p95 ms | Peak worker KiB |
| --- | ---: | ---: | ---: | ---: |
| Ordinary facts | 1,866,276 | 62.35 | 66.81 | 50,076 |
| Facts with trace | 1,876,911 | 62.21 | 68.76 | 49,048 |
| Trace alone | 10,685 | 48.07 | 54.67 | 47,576 |

The compact reply skips fragment and display record delivery. Full
owner pages and halos still resolve. Treat the small differences between
ordinary facts and facts with trace as inconclusive. This is a bounded
provider diagnostic. It starts after initial placement and spread, so
it cannot explain candidates those generators never emitted. It also
does not establish which plants a particular frame displayed.

### 2. Test the same rules at other scales

Use a mineral fragment beside the second flower to test shared ground
and exclusion. Compare a larger footprint with its subdivisions.
Check how a filament meeting a wall in the
[Cosmos reference](https://github.com/splativerse/studies/tree/main/cosmos) fits
the atlas's single placement path. Keep a study-only relation labelled
as such. Trace one planetary inventory back to its first independent
draw. Report which declarations transfer unchanged, which facts are
missing and the cost of each resolution. Defer a new cosmic simulation.
Coordinate with [stellar populations #28](https://github.com/splativerse/splativerse/issues/28).

### 3. See the predicted meadow in ordinary play

Compare the [Plantae atlas](https://splativerse.github.io/studies/plantae/dist/plantae.html)
with the native growth controls. Choose several compatible forms for
one world, including tall grass, seed heads, long-stemmed flowers,
short growth, litter and real gaps. Predict a patch and a contrasting
forest edge before visiting. Reserve separate sterile and icy controls.
Follow [Life #2](https://github.com/splativerse/life/issues/2) and
[Life #3](https://github.com/splativerse/life/issues/3).

Use ordinary `./splat` with no special placement mode. Match the census
to accepted IDs, omissions and visible detail. Film the approach, pause
beside a flower, rise above the heads, pull back and return through
eviction and restart. Compare cover, shadows, wind and gaps in motion.
Record actual viewport, frame-time median and p95, CPU and GPU memory,
generation time and cache limits against the unchanged build. Repeat on
AMD and NVIDIA where available. Report any loss of ground cover or
identity even when the new image looks better. Review the results
before changing defaults or starting M7.
