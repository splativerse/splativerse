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
The [baseline](#what-works-today) uses existing tools. Review the
[shared ground results](#shared-ground-results) before the meadow flight.
These checks feed [M7](milestone-7.md) and the [module verification plan](module-delivery.md).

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

- The [first milestone](#measured-result) recovers rejected soil
  candidates on demand. The [second](#shared-ground-results) replaces
  trunk mesh measurements in new mixed resources with a Life declaration.
  Both preserve bounded replay.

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

#### Shared ground results

**Milestone 2 is ready for review.** [Run the paired test](../../tests/stand_field/README.md#does-a-wider-visual-trunk-displace-a-stone)
with [Life 20ecca5](https://github.com/splativerse/life/commit/20ecca5)
and [Bodies cd09dd4](https://github.com/splativerse/bodies/commit/cd09dd4).
On 17305/p2, the nearest chip to flower `growth-1-6472101788535306738`
was `fragment-1-7011203388959755619`, 1.671 nominal metres away.
Both centres lie on page `[1,46637,3005]` at epoch zero. The disk counts
measure occupancy by centre. Fragment exclusion separately checks radii.

Doubling just the visual flare at the base of each woody trunk changed
which chips survived. No surviving record moved. Each row covers nine
complete pages. The last two columns count losses against the stock mesh.

| Host | Plants | Minerals | Legacy losses | Revised losses |
| --- | ---: | ---: | ---: | ---: |
| 17305/p2 | 164,718 | 4,355 | 56 | 0 |
| 5158/p3 | 111,055 | 4,313 | 102 | 0 |

New mixed manifests advertise `basalContactRevision: 1`. Life reserves
4 cm around a tuft or shoot and 1.42 times the growth scenario's stem
radius for a woody plant, using its resolved height. Bodies applies
that disk to all established plants before display limits. The worker
still verifies palette height. Missing revision selects the archived
mesh rule, which needs the corresponding historical prototypes.
Unknown revisions fail. The contact revision changes the mixed
resource identity. Plant IDs and seed width stay unchanged.

Reversing the page order and restarting with the wider mesh returned
identical revised replies. Stock legacy replay matched the earlier
worker. The original 27-page survey including sterile 9354/p6 also
matched byte for byte. Sixteen Life tests, 29 Bodies checks with Life,
two without and the provider comparison passed.

**Limits.** A mineral still reserves the larger of its sampled and
quantized widths. A change to that quantization needs a separate
replay check. Stem reservations cover the owner page. Cross-page stem
clearance and individual rejected fragment explanations remain open.
A deliberately oversized visible trunk could overlap a valid stone.

#### What subdivision costs

On 17305/p2, the 2.5 m disk held 10 roots, 20 shoots, two flowers
and two stones. Expanding to 16 m crossed onto a second page and
found 283 roots, 450 shoots, 21 flowers and 25 stones. Flowers count
within roots. The larger disk contained all the smaller disk's records.

The plant trace allows 256 decisions per request. One owner considered
973 and the other four. One quadrant of the larger disk on the main
page still needed 296. We split the main page into eight half-open clips and
the neighbouring sliver into two. All 977 decisions were recovered,
including 244 fine-soil failures. Each of the 733 established IDs
matched the mixed census. Clipping the mixed records separately
recovered every supplied centre exactly once.

| Radius and requests | Result | Median ms | Reply bytes | Peak worker KiB |
| --- | --- | ---: | ---: | ---: |
| 2.5 m, one page | Mixed facts | 44.05 | 1,337,174 | 53,312 |
| 2.5 m, one page | Plant trace only | 32.47 | 16,868 | 48,316 |
| 2.5 m, four clips | Plant traces only | 135.52 | 17,766 | 48,580 |
| 16 m, two pages | Mixed facts | 89.50 | 2,730,138 | 56,684 |
| 16 m, two pages | Plant trace only, truncated | 72.48 | 105,611 | 49,712 |
| 16 m, ten clips | Complete plant traces only | 349.96 | 429,286 | 48,852 |
| 16 m, ten clips | Mixed facts and complete traces | 447.67 | 13,912,366 | 55,832 |

Ten warm queries per mode after two warmups on a Ryzen 9 9950X3D.
Time includes pipe transfer and excludes terrain, startup and Python
decoding. Each clip recomputes a full owner and halo. Request mixed
facts once per owner and subdivide only when a trace needs more room.
A compact trace omits minerals. A partial trace cannot establish absence.

#### Stone size follow-up

The measurements above used fixed 12 cm chips. [Bodies 68791cc](https://github.com/splativerse/bodies/commit/68791cc)
adds `chipSizeRevision: 1` for new mineral and ice resources. Equivalent
diameter is the square root of major times minor axis. The size draw
varies it continuously from 12 to 24 cm independently of shape. Smaller
pieces are more frequent. This is an illustrative distribution. The
bank and intact-span constraints on larger blocks are unchanged.

At the same 17305/p2 flower the two chips measured 22.3 and 16.7 cm.
The 16 m disk still held all 733 plants, with 24 fragments. Over nine
pages each on 5158/p3, 17305/p2 and 9354/p6, the worker supplied
10,139 chips and 259 blocks. Every plant and block record matched
the fixed-size control. Both small open patches stayed empty.
Measured block diameters ranged from 0.658 to 1.552 m in this sample.
The [paired check](../../tests/stand_field/README.md#does-a-wider-visual-trunk-displace-a-stone)
keeps the original mesh experiment reproducible.

#### Fracture variety review

[Bodies b0dd13d](https://github.com/splativerse/bodies/commit/b0dd13d)
changes the fracture planes in Lithos. The graph still resolves which
stones belong at a site. The adapter chooses a mesh by body and prototype
tag, fits its exposed height and burial, and keeps it inside the reserved
disk. Broad slabs, leaning faces and broken shoulders can share the same
nominal dimensions. They are illustrative shapes. The exposed form does
not establish the age or transport history of the material.

[Repeat the palette comparison](../../tests/stand_field/README.md#compare-the-fracture-palettes)
against 68791cc. Across six bodies, the number of projected pairs with
at least 90% overlap fell from 1,649 to 241 out of 2,448. Each pair is
compared along three axes after normalizing the projected dimensions.
The 96 prototypes still have 320 triangles each. Total fragment OBJ
size went from 991,765 to 991,788 bytes.

| System and body | Projections | Close before | Close after | Median overlap before and after |
| --- | ---: | ---: | ---: | --- |
| Kept 190/p12 | 198 | 152 | 11 | 0.916 → 0.823 |
| Kept 190/p5 | 828 | 520 | 61 | 0.909 → 0.823 |
| 10/p13 | 828 | 588 | 103 | 0.914 → 0.846 |
| 5158/p3 | 198 | 135 | 12 | 0.913 → 0.816 |
| 17305/p2 | 198 | 122 | 34 | 0.908 → 0.870 |
| 9354/p6 | 198 | 132 | 20 | 0.914 → 0.834 |

The two workers returned identical replies over 38 pages with reversed
request order. This included nine terrain pages per plate host and one
controlled flat page each for dry rock and frozen water. Of 294,080
records, 16,931 were chips and 1,376 were blocks. Equivalent diameters
ranged from 12 to 24 cm for chips and 0.658 to 1.564 m for blocks.
The most frequent 190/p12 block mesh still accounted for 56 of 523
blocks. The same tag repeats at different sizes and spins. Each plate
palette has 12 mineral slots. Uniform dry and frozen surfaces have 24.

For the four launcher checks, start with the biosphere profile selected.
Use `go BODY LAT LON`, wait for Ray and use `ray goto` with the local
address prefix, the same coordinates, height 0 and the heading and pitch
below. Append `surface` to the command. Use fixed exposure 2 for the ice
and planted views. Read the scatter ID and placement digest separately
in `whereami`. The resource ID changed at every landing. The accepted
counts and digests matched, with no surface worker failures.

| System and body | Latitude, longitude | Heading, pitch | Accepted | Scene prototypes | Digest prefix |
| --- | --- | --- | ---: | ---: | --- |
| Kept 190/p5 | −7.3377269, −28.3366886 | 85.36, −30.49 | 1,157 | 24 | `6d5c6ef7` |
| Kept 190/p12 | 26.3638710, −47.3892361 | 248, −18 | 549 | 12 | `49367d16` |
| 10/p13 | 0, 0 | 265, −30 | 1,532 | 24 | `67586ddb` |
| 17305/p2 | 39.2835605, −70.9526185 | 29, −46 | 6,944 | 60 | `ff8d14b0` |

Let the planted view settle. Early submissions varied despite the same
digest. After an extra seven seconds both runs submitted 950,136.
On a Radeon RX 7900 XTX at 800 × 600 the last 60 positive GPU frame
samples per landing had medians within 0.03 ms of the corresponding
control. This small stationary check cannot predict flight performance
at desktop resolution. Six alternating timed exports per build per
host gave median changes below 1.3 ms including process startup.
These checks leave the operator build and the meadow flight for review.

#### One position can have several memberships

[Run the scale checks](../../tests/stand_field/README.md#check-placement-and-inventory-at-larger-scales).
In the [Cosmos study](https://github.com/splativerse/studies/blob/7a3b1f6/cosmos/src/web.js)
seed 17305 and structure 0.5 give 24 sites, 483 wall triangles, 131
unique edges and 55 interior nodes. At one shared edge's midpoint
`(0.709848, 0.565094, −0.110973)`, three sites were equally near
(0.588495) and the fourth was farther (0.592181). The same point lies
on a filament and three walls. This is a geometric test in the study's
normalized box before bending and scatter. It assigns no galaxy to it.

The authored atlas places `spiral` once under
`world → arc → cluster → group`. Its separate `home` example has
parent `binary` and orbital centre `centre`. Reuse the single parent,
typed references, frame, epoch and identity. Overlapping membership
would need a separate provider, region identities and a bounded spatial
query. The atlas currently has no such wall or filament relation.
[Stellar populations #28](https://github.com/splativerse/splativerse/issues/28)
still needs a real regional identity and overlap test.

#### Where the material history stops

For system 17305, `p2.rock` is the remainder after `p2.ice` (0.0000807862)
and `p2.iron` (0.389068), giving 0.610851 of the solid part. Iron reads
only ice and draws the iron share of the remainder independently
(die 0.857307). Ice draws 0.394318 with `cold = 0` at 1.08157 au inside
the 3.01461 au frost line. Following the orbital and luminosity inputs
reaches the independent stellar mass draw.

A separate trace from `p2.mass` and `star.solids` reaches the same
`star.metals` draw (0.270070, −0.122451 dex) with no upstream reads.
The disk holds 35,180.9 Earth masses and the estimated solids total
398.059 Earth masses. The graph exposes no birth enrichment parent,
nor a transfer from this stock to the planet's iron share. Reuse
the declared reads, units, source and draw. Leave that missing history
unknown. The atlas example and generated system are independent.

Five repeated runs after one warmup gave medians of 2.92 ms for
the study network and overlap check, 1.69 ms for two atlas queries
and 17.54 ms for 15 distinct system observations. The latter two
include a fresh CLI process per observation. These costs describe
the diagnostic, with no persistent expansion of the graph.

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
before changing defaults or retiring the reference path.

### Woodland review

The ordinary 5158/p3 route reproduces a flowering opening in woodland.
It does **not** demonstrate the metre-high prairie. The atlas entries
Meadow blooms and Prairie grass use stature 0.55 and 1.1 m respectively.
Native [Plantae](https://github.com/splativerse/life/tree/20ecca5/plantae)
assigns a terminal flower to some established primary tufts. Secondary
shoots stay tufts. Across the nine supplied pages, 1,775 flowering herbs
had median height 0.281 m. Both those herbs and the 105,824 ordinary
tufts reached at most 0.821 m. The atlas controls describe examples,
independent of this world's establishment and supported height.

Repeat the [stand survey](#repeatable-baseline) first. Use the same
Bodies build for the headless predictions and launcher. The three
sample centres were fixed before visiting. This short transect crosses
a page boundary and deliberately favours a large canopy contrast.

```sh
export BLOCK_FIELD_OUTPUT="$survey/a"
python3 -B tests/stand_field/edge.py ../bodies/build/bin
./splat journey revisit --seed 5158 --landing 22.7011208 -151.4149915 \
  --gap 22.7011581123 -151.4146900177 2.5 --output "$survey/flight"
python3 -B tests/stand_field/compare.py "$survey/a/stand.json" "$survey/flight"
python3 -B tests/stand_field/arrival.py "$survey/flight"
python3 -B -m runtime.region_metrics "$survey/flight/orbit.jsonl" "$survey/flight"/revisit-*.jsonl
```

| Sample | Latitude | Longitude | Supplied canopy ≥8 m | Supplied flowers | Nearest accepted group representatives checked |
| --- | ---: | ---: | ---: | ---: | ---: |
| Opening | 22.7023773 | −151.4161062 | 6 | 9 | 12 |
| Edge | 22.7024106 | −151.4162779 | 10 | 11 | 12 |
| Wood | 22.7024439 | −151.4164495 | 19 | 3 | 11 |

Counts use overlapping 16 nominal metre disks. Visit the positions
in order, rise 50 m above the edge and return to the opening. Each
nearest accepted representative matched its supplied ID, parent where
present, page, location and traits. The opening recovered
`shoot-1-17612976264250858124`. To check saved survey reports use
`edge.py BIN --reports DIR` with `open.json`, `edge.json`, `wood.json`
and `return.json` containing the terrain stream and nearby groups.

On the flower route, `growth-1-3516140522879324627` appeared as splats
20 m above walking height and a mesh at 6 m and contact. The flower
page accepted 6,944 of 11,605 placements. The gap page accepted 6,944
of 14,468. Its nearest accepted centre was 2.883 nominal metres away
versus 2.720 supplied. Both cleared the 2.5 m disk. The Radeon runs
recovered the same identities after eviction and restart. Worker
omissions, limited pages and reported failures stayed zero in the
sampled records. Acceptance and visual coverage are separate checks.

The edge flight showed tree shadows, litter, isolated tufts and large
smooth intervals under the canopy. In frames 97 and 141 of the fixed
opening view, blade positions changed slightly as wind time advanced.
The clips leave open how much motion comes from each plant layer and
whether shadows remain continuous at distance. They show no dense
seed-head layer. The next plant decision is how to carry tall and
short cohorts through Life's support and occupancy budgets while
preserving genuine gaps.

#### Costs and delivery

The application at 196652b used Ray 88e6061b and Life 20ecca5. Only
the Bodies executable `looks` changed between 68791cc and b0dd13d.
The 800 × 600 Radeon RX 7900 XTX films included movement and holds.
Each run reached 320 resident pages and 24 pending. Both reported
small detail 120 ms before arrival in the recorded approach.

| Bodies | Paired samples | Frame handoff median / p95 (ms) | GPU median / p95 (ms) | Peak Ray RSS / resident VRAM (GiB) |
| --- | ---: | ---: | ---: | ---: |
| Previous | 1,164 | 10.33 / 17.95 | 4.21 / 7.40 | 3.67 / 4.90 |
| Candidate | 1,187 | 10.41 / 17.99 | 4.19 / 7.45 | 4.32 / 4.90 |

Single-page worker medians were 130.25 and 130.58 ms across five
processes after warmup, including launch, resource loading, transfer
and JSON decoding. The candidate peak RSS was 0.65 GiB higher in the
sampled orbit session. One run each cannot establish a persistent
increase. These observations leave desktop resolution costs open.

#### NVIDIA restart finding

On a GeForce RTX 4060 Ti the live footprint query exceeded its two-second
limit during rendering. Both diagnostic replays used the portable build
of the same Ray revision under headless Sway with lower renderer CPU
priority. They reused two exact `wind_fetch` responses computed on that
host for the contact surveys. Placement, the terrain renderer and camera
selection still ran live. These runs cannot validate live survey latency.

| Bodies | Paired samples | Frame handoff median / p95 (ms) | GPU median / p95 (ms) | Peak Ray RSS (GiB) |
| --- | ---: | ---: | ---: | ---: |
| Previous | 785 | 18.85 / 33.87 | 2.39 / 7.64 | 5.19 |
| Candidate | 775 | 19.15 / 35.46 | 2.45 / 7.55 | 5.42 |

Both 800 × 600 runs **failed** the first walking view readiness check.
At frames 83 and 81 respectively the restored page already had the
expected digest, accepted count and flower ID. Both `renderResident`
and `smallResident` were false. By frames 182 and 177 both flags
were true and the mesh was present. The later screenshot cannot
establish what the first presented frame showed. VRAM readings were
unavailable. Track this timing issue with [arrival #36](https://github.com/splativerse/splativerse/issues/36)
and retain the live probe timeout as a separate failure.
