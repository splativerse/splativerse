---
id: 01.011.R
domain: world
mode: reference
related:
  - "[[ADR-113]]"
  - "[[ADR-105]]"
  - "[[ADR-106]]"
  - "[[ADR-108]]"
  - "[[ADR-109]]"
  - "[[ADR-112]]"
aliases: []
---

# Independent modules and verification

## M8 Deterministic environmental diversity

Run comparisons locally. Start with a contrasting pair from the relevant
Study and trace its inputs through a generated system. Inspect an ordinary
visit at multiple scales and keep the approach, motion and a settled view.
Use [meadow to moon](../tutorials/meadow-to-moon.md) for a crossing,
[gas envelopes](../../programs/README.md#inspect-a-gas-envelope) for a
different atmosphere and [debris belts](../../programs/README.md#inspect-a-debris-belt)
for small bodies. Registration alone leaves the rendered result untested.

Use sibling checkouts of the application, [Modules](https://github.com/splativerse/modules),
[Ray](https://github.com/splativerse/ray), [Navigator](https://github.com/splativerse/navigator),
Latentverse and Studies. Build Ray with its planet models and build Navigator.
From the directory containing the checkouts, select the shader-enabled
installation and an isolated profile. The build reads the Studies shader
sources. The visits run without a model server or online terrain prediction.

```sh
python3 modules/build.py --latentverse latentverse --with-life --with-patch \
  --studies studies --out modules/build/m8
export SPLATIVERSE_INSTALLATIONS="$PWD/modules/build/m8/graphs.json"
export SPLATIVERSE_SETTINGS="$(mktemp -d)"
cd splativerse
./splat module verify --all
./splat module verify --all --profile region
./splat module verify --all --profile ../modules/shaders/profile.json
./splat journey exploration
```

### River regression controls

Use these two sterile cases to detect changes in water transport, mineral
delivery and replay. They establish no visual quality threshold. Both
worlds resolve as sterile when queried with Life. An ordinary visit can
omit Life and still receive the mineral field.

```sh
./splat 9354 --terminal --no-session
```

At the prompt, set the clock in seconds and approach the first headwater.

```text
clock set 43200
at p6
go p6 5.15337630674064 -162.890625 orbit
```

For the second visit start `./splat 1505 --terminal --no-session` with
fresh settings and use the same clock, `at p13` and
`go p13 -5.510965472874154 -70.078125 orbit`. Compare both locations
at 43,200 s, advance to 54,000 s, then rewind and return after restart.
These addresses select a view. The providers derive the course and flow.

| M8 observation | 9354/p6 | 1505/p13 |
| --- | ---: | ---: |
| Rain-bearing cells out of 221,184 | 62,342 | 123,051 |
| Six-hour headwater rain (kg/m²) | 0.519 | 0.115 |
| Initial headwater discharge (m³/s) | 29.43 | 6.08 |
| Supported current intervals | 749 | 892 |

The second planet has more rain-bearing cells but less rain at this head.
For a causal comparison, hold the ground fixed and change the weather
forcing separately. Check the dry bed, submerged bed and missing water
support independently. After a restart compare the signed ground, wet
finish and placement identities at the same epoch.

The detailed river survey covers a selected main stem of up to six links.
Event stores start empty. The two flights still show triangulated shorelines,
smooth fragments and cloud-obscured terrain. Neither sustained 60 fps
throughout. Keep these limits visible when comparing later providers.

## M7.8 Runtime terrain diffusion

A cold arrival can use procedural ground immediately. A warm arrival
should use the same signed heights after a process restart with **zero
inference**. Planet owns survey identity and ground. The application
schedules work. Ray consumes a complete revision and chooses how much
detail to display. Studies remains a stand-alone reference.

The [online pilot](#online-terrain-checks) uses `--online-terrain STUDIES`
and optionally `--terrain-gpu PYTHON`. A worker prepares a six-face Q8
field and up to four incident 1024 × 1024 surveys at 90 m spacing.
After a coordinate visit, a high flight hold can adopt a complete group
through a camera-preserving scene change. The pilot defers changes while
moving or below 100 km. The previous revision stays active while the
producer runs. The single-field recipe remains the boundary control.

### Runtime verification

Use `tool terrain-status` after an approach. It reports the last survey
selection separately from completed work. `cached` means the packed
survey passed validation. `published` may reuse raw fields. Consult
the worker log to count actual model runs.

Warm selection passed on the fir, dry wash and coast controls. On the fir approach a swapped index and a truncated survey
both fell back to global terrain. Repacking recovered the original digest.
Damaging the raw prediction as well required one local GPU prediction.
Fresh processes reused all three surveys after a round trip. The queue
tests cover competing sessions, a superseded destination and retry after
a failure.

[Storage controls](../../programs/README.md#manage-terrain-storage)
passed a live pruning and restore trial. With a 12 MiB test budget,
a 115.8 MiB cache fell to 9.5 MiB. At restart with a 10 MiB limit the
fir checkpoint restored the same terrain and camera. The neighbour
was deferred. This covers disk admission and eviction. Continue to
measure transient RAM and VRAM during travel separately.

In the paired test, the separate Q8 beds differed by up to 97.115 m
at the fir boundary, 52.093 m at the wash and 117.197 m at the coast.
The same pair loaded in either direction reproduced every sample at
0, 15 and 90 m footprints. The 401 centre samples per route had no
disputed water classifications. A synthetic shore checks that case.
The ordinary launcher restored the fir pair under a 12 MiB quota,
retaining 17.5 MiB of pinned surveys. Still test changes of neighbours,
rotated edges, corners and downstream routing before closing gate 1.

### Configuration ownership

Review environment variables when promoting an experiment. Document
the type, allowed range, default, owner, precedence and point of effect
for each user-facing setting. Exercise a saved value, an override, a
reset and an invalid value through the CLI.

| Scope | Examples | Decision |
| --- | --- | --- |
| Shared storage | Terrain limit, free reserve and cleanup percentage | `cache config` and `cache set` apply per cache root. Explicit process overrides win. |
| Observer profile | Tile memory, first terrain wait and wavelets | Navigator `set` supplies validated values to the next Ray process. Unset preferences inherit launch defaults. |
| Provider policy | `SPLATIVERSE_MINERAL_SIDE`, `SPLATIVERSE_MINERAL_FINISH`, `SPLATIVERSE_SURFACE_PROFILE`, `SPLATIVERSE_UNDERGROWTH` | Candidates for typed provider properties. Check advertised choices, graph identity and replay before promoting. |
| Comparison and tracing | `RAY_CROWN_BLEND`, `SPLATIVERSE_ICE_CACHE_TRACE` | Distinguish repeatable quality options from per-run diagnostics. |
| Installation and session | Worker executables, shader paths, control sockets, lease and request directories | Keep installation selection with the launcher. Recreate session handles every run. |

### Release gates

**Goal.** Fly across prediction boundaries from orbit to ground and back
without re-entering a site. Each visible surface and its dependents must
agree on one terrain revision. Return after restart with the same terrain
and zero inference for a fully cached route.

**Passed controls.** Keep [recovery and disk limits](#runtime-verification)
in regression coverage. Retest corrupt and misdirected entries, interrupted
work, simultaneous terminals, rapid A → B → A travel, saved pins and a
quota smaller than three regions. Preserve CPU and GPU isolation, one
cold producer per cache, explicit retry on a new visit after failure and
visible deferral when pins exhaust the budget.

Complete these priorities in order. Start collecting memory measurements
with the first pair of fields. Record the tested revisions, commands,
observations and remaining failures for each item.

1. **Join adjacent predictions.** Start with two real cached Q8 fields.
   Compare the same body positions from both sides before and after
   joining. Define overlap and ownership in body coordinates independently
   of arrival order. Repeat with reversed requests, eviction and restart,
   multiple footprints, rotated cube edges and corners. Require identical
   signed heights and wet masks at shared samples. Check slope and outlet
   continuity against a single continuous reference. Preserve flat deposits
   and the 0/20/100% protected fan controls.
2. **Bound RAM and VRAM.** Measure resident surveys, overlap buffers,
   transient inference and Ray allocations separately during generation
   and travel. Compare one region with adjacent regions and repeat under
   constrained budgets. Set limits from the measurements. Show that
   speculative work backs off before displacing active data, memory
   stabilizes across repeated crossings, and a refused job leaves usable
   terrain and an observable reason.
3. **Route water on the joined surface.** Implement the
   [watershed checks](#watersheds-and-moving-water) below. Trace from
   a supplied brook through a confluence to a lake or sea, including
   a rotated seam. Follow the same catchment upstream from its outlet.
   Compare the wet case with a dry wash on unchanged terrain.
4. **Verify every terrain consumer.** Resolve drainage, Geologist layers,
   Hydros contact, Atmos boundary inputs and Botanist/Lithos placement
   from the agreed revision. Compare the same sites from both pages and
   trace the revision through the graph, worker and Ray. Check the same
   Plantae IDs on return and no detail placement in submerged controls.
   Keep sign-preserving detail separate from regional changes that can
   redirect drainage.

   Include Navigator in the comparison. Compose `find` and
   [nearby graph searches](https://github.com/splativerse/navigator/blob/main/line/neighborhood-search.md)
   with system selection. Keep host budgets and report incomplete
   catalogue coverage. Scanning must never start terrain inference or
   render every result. On selection, draw the focused body first,
   then fill in the system thumbnails asynchronously. Compare coasts
   and relief with Planet at the same footprint, including a cached
   global guide. Label approximations. Changing selection must leave
   Ray, its terrain queue and checkpoint pins alone. Check rapid A → B
   → A browsing, return to the saved search and first thumbnail latency.
5. **Adopt complete revisions during flight.** Prioritize observer demand over
   speculation, coalesce repeated requests and cancel obsolete work.
   Use the broad field during approach. Keep inference and disk waits
   off the frame path. Prepare complete provider and renderer resources
   before swapping revisions together. Defer unsafe changes underfoot.
   Reverse the flight, seek, change bodies and interrupt the producer.
   Require no missing tiles, camera jumps or mixed revisions. Demonstrate
   a live upgrade without another travel command and retain the previous
   surface when a replacement fails.
6. **Replay and decide on rollout.** Replay 704/p2 fir (30, −68), dry wash
   (35.75657858, −68.01558495), 9354/p6 sterile coast (−5.6371012,
   67.4764364) and a pinned wet watershed from orbit to eye height and back. Compare procedural,
   cold CPU, cold GPU and warm runs at matched exposure and resolution.
   Record time to first frame and each field, cache bytes, peak RAM/VRAM,
   inference starts and frame p95/p99 against the warm control. Throttle
   prefetch when it misses the frame budget. Review motion and pauses
   before making online generation the default or retiring the pilot.
   Preserve explicit profiles for reference and offline replay. Publish
   the comparison and a recommendation. Keep online terrain opt-in while
   any release check remains unresolved.

### High flight handoff

During a coordinate visit Navigator waits for a steady flight camera at
least 100 km above the reference radius. A 10 km surface displacement
requests a fresh footprint at the next hold. The provider prepares the
scene off the session thread. Navigator checks the survey bindings and
samples the camera again before sending Ray the new scene and restore
token together. The first rendered receipt releases the hold. Travel,
low holds and saved checkpoints defer the change.

At 210 km, three cached switches from fir to wash, back and out again
kept XYZ, lens and epoch. Direction changed by at most 2.8e-16. Each
scene serial had one height source and returning to the same footprint
restored that source. The host took 4.95, 4.81 and 5.30 s from requesting
the camera to acknowledging the replacement. This includes renderer
setup. Each visit uploaded about 640 MB of meshes and rebuilt 1.5 million
Gaussians. Reuse of those resources requires checking the actual assets
and dependencies. Equal counts alone cannot establish identity.

Keep automatic changes restricted to high holds. The [replay tools](../../programs/README.md#tool-registration-and-composition)
report the hold separately because idle resets hide it from active frame
percentiles. Desktop presentation timing was unavailable on the test
build. These checks establish continuity of the camera and revision.
They leave uninterrupted rendering during a replacement unverified.

### Terrain flight results

**Keep online terrain opt-in.** The camera returned within 8 mm on all
20 flights. We measured 31,522 active frame intervals. No sampled
flight mixed terrain revisions. Fully cached returns started zero
predictions. A warm renderer replacement took 4.81–5.30 s. The
water test still needs explicitly selected banks.
Keep procedural visits, pinned surveys and the high hold restriction.

Run the [flight controls](../../programs/README.md#manage-terrain-storage)
with Modules `9c77c0e`, Navigator `d1913d2`, Splativerse `82248a6`
and Ray `e522b784`. Early dry controls used Ray `1e620952`, before
the current arrival fix. Use 960 × 600, epoch 18000 s and eye
adaptation at zero stops. Wait for the requested survey in orbit,
descend to the surface and return to 5,000 km.
The table reports seconds from launch to Ray's first frame
handoff and to the settled orbital sample. That sample includes polling,
renderer adoption and a settling delay. Each pair gives p95 / p99 in
milliseconds over the active descent and ascent, including settling
before the screenshots. Idle resets and the orbital wait are separate.

| Site | Source | First frame (s) | Orbit (s) | Active p95 / p99 (ms) | GPU p95 (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| Fir | Procedural | 4.71 | 6.96 | 17.11 / 20.38 | 6.38 |
| Fir | CPU first | 4.96 | 314.27 | 9.42 / 15.73 | 5.31 |
| Fir | CPU return | 4.89 | 12.21 | 17.37 / 21.61 | 6.33 |
| Fir | GPU first | 4.81 | 58.21 | 17.35 / 30.27 | 8.85 |
| Fir | GPU return | 4.79 | 12.21 | 17.30 / 27.14 | 6.82 |
| Wash | Procedural | 4.73 | 6.96 | 17.30 / 26.84 | 9.15 |
| Wash | CPU first | 4.95 | 494.34 | 9.91 / 16.32 | 5.80 |
| Wash | CPU return | 4.99 | 12.21 | 17.25 / 23.29 | 9.87 |
| Wash | GPU first | 5.47 | 78.72 | 17.68 / 25.86 | 9.94 |
| Wash | GPU return | 5.01 | 12.46 | 17.26 / 26.98 | 10.10 |
| Coast | Procedural | 2.44 | 4.71 | 17.03 / 17.62 | 5.13 |
| Coast | CPU first | 2.51 | 304.03 | 8.77 / 13.98 | 4.69 |
| Coast | CPU return | 2.56 | 9.95 | 17.23 / 19.30 | 5.35 |
| Coast | GPU first | 2.51 | 51.96 | 17.16 / 18.09 | 5.37 |
| Coast | GPU return | 2.63 | 9.95 | 17.24 / 18.63 | 5.41 |
| Brook | Procedural | 4.76 | 7.21 | 17.80 / 26.23 | 10.66 |
| Brook | CPU prepared | 6.20 | 8.46 | 17.96 / 29.62 | 9.91 |
| Brook | CPU return | 6.16 | 8.46 | 17.91 / 30.20 | 9.65 |
| Brook | GPU prepared | 6.20 | 8.46 | 17.83 / 32.85 | 9.43 |
| Brook | GPU return | 6.23 | 8.46 | 18.05 / 30.77 | 9.44 |

The first CPU visits to fir, wash and coast used a 120 Hz desktop.
The rest used an isolated 60 Hz output on the same
Ryzen 9 9950X3D and Radeon RX 7900 XTX.
Compare CPU frame intervals only within a display mode. Some early
GPU preparation overlapped a renderer build. These are individual
observations. Frame tails exceed 16.67 ms even on cached visits with
no speculative inference. Keep generation serial and demand first.
The active legs here cannot establish how much frame time an adaptive
prefetch limit would recover.

The following seconds come from the producer log, in publication order.
Fir includes the global guide. Wash and brook reuse it. Coast has its
own guide. Each regional entry covers a separate prediction.

| Site | CPU fields (s) | GPU fields (s) |
| --- | --- | --- |
| Fir | 58.84, 123.20, 122.70 | 13.57, 17.09, 18.10 |
| Wash | 117.17, 122.74, 120.18, 124.44 | 19.36, 18.61, 17.34, 16.09 |
| Coast | 59.85, 118.42, 117.43 | 11.81, 16.59, 16.34 |
| Brook | 123.71, 127.21, 114.40, 112.64, 119.44 | 18.35, 17.85, 16.85, 17.35, 17.61 |

Each main cache held 15 surveys, including two global guides.
Survey files and raw float fields used 176,953,512 bytes per backend.
The producer started 15 GPU and 16 CPU jobs including one cancelled
CPU request. A separate clean GPU coast pair supplied the coast timings
above, with three starts followed by none on restart. CPU and GPU use
separate identities. Each returned its own exact terrain digest.
Sampling every 250 ms gave peaks of 5,539 MiB process tree RSS,
5,084 MiB Ray resident VRAM and 3,584 MiB producer resident VRAM.
These are independent maxima. RSS can count shared mappings twice
and sampling can miss brief allocations.

For the brook, prepare five charts across two approaches to the
rotated seam before loading the signed profile. This took 597.40 s on
CPU or 88.01 s on GPU in total producer time. Both flight timings
exclude that preparation. The procedural control visits the coordinates
without a channel override. The watershed supplies runoff. The test
selects reach 75840, sets width to 1.35 m and requests a 5 m bank cut.
All four signed flights reported 886 current spans with motion and the
same revision as their terrain throughout. At the crossing the previous
arrival was 9 cm underwater. Ray now clears the moving surface by
1.99 m. The channel is straight and subpixel from orbit. Automatic
bank selection and continuous confinement remain open.

Fir retains strong shadows but shows repeated trunks. The wash includes
exposed ground and patches of low vegetation. The sterile coast was
dark at the shared epoch. A separate daylight pass at epoch zero, 2 m
above sea level, showed the headland and repetitive wave patterns.
Review those captures separately from timing. The camera samples and
Ray handoffs cannot certify uninterrupted desktop presentation.

### Watersheds and moving water

Use Planet Lab’s [basin map](https://github.com/splativerse/studies/blob/e282acb/planet/src/basins.js),
[post-erosion network](https://github.com/splativerse/studies/blob/e282acb/planet/src/rivers.js)
and [surface tests](https://github.com/splativerse/studies/blob/e282acb/planet/test/surface.test.js)
as independent controls. Planet already routes contributing area for
erosion. Keep that geological history intact. Derive surface drainage
from the final signed ground after regional edits and protected fans.

- **Planet** owns the receiver network, divides, contributing area, basin
  floors, spill elevations and outlets. Reuse the existing flood traversal.
  Resolve flats deterministically and connect local refinements to the
  body network. Preserve upstream contributions across unloaded regions.
  Check for cycles, duplicate catchment area and false sinks at page edges.
  Trace stable basin and reach IDs through refinement, eviction and return.
- **Atmos and Hydros** supply climate inputs and water balance. Start with
  [weighted flow accumulation](https://grass.osgeo.org/grass-stable/manuals/r.watershed.html).
  Integrate rain and available melt over cell area and time. Use existing
  runoff where available and account for infiltration, evaporation and
  storage once. Report missing inputs and distinguish relative study rates
  from calibrated discharge. Only excess above a lake’s spill level flows
  onward. Test dry, closed and overflowing depressions, a sea outlet and a
  planet without sea. Balance inputs against losses, storage change and
  outflow within a documented numerical tolerance at every confluence and
  across the catchment. A change of weather must reuse the terrain cache.
- **Graph and Ray** share the resulting reach, direction, width, water
  level, depth, phase and discharge. Inspect a seeded watershed by ID
  and record its address, epoch, upstream area, fluxes and terminal outlet.
  Check matching depths and IDs at both sides of a seam. Follow visible
  downstream motion in brooks, streams and rivers into standing water.
  Verify contact, banks and masks at eye height and continuity from orbit.
  Include frozen and dry controls. Sterile terrain may still carry water.
  Measure routing, updates, memory and rendering costs independently.

## M7.7 Planet Lab field loop

Make a measurable difference in the landscape follow from a change in
the world. Revisit the same body, direction, footprint and time in
[Planet Lab](https://github.com/splativerse/studies/tree/e282acb/planet),
the Rust providers, the worker and Ray. Record the input recipe, source
revisions and output identities alongside each comparison. When a result
differs, isolate the first stage at which it changes. Keep Studies runnable
on its own and keep generation dependencies out of the viewer.

### First acceptance cases

| Site | Vary one input | Evidence required |
| --- | --- | --- |
| 9354/p6, sterile basin near −3°, 70° | Geologic relief, a wind-cut deposit, fixed Q8 region | Compare equal height above ground, deposit and exposure, sky line, dry materials and absence of recruitment with the biosphere loaded. |
| 9354/p6, coast near −5.7°, 67.5° | 0%, 20%, 100% shelf on the same raw raster | Compare signed heights to Studies, count mouths and sign changes, inspect protected paths and hold a common camera over the shore. |
| Rain shadow, land 35, weather 1729, tick 71, site 163 | Super uplift 0% and 94%, then change local detail alone | Check wind, humidity, lift, parcel type and time reversal. Preserve the regional weather response when only the detail changes. |
| 704/p2 fir stand and a warm control | Substrate, litter and canopy openings | Trace exposure, recruitment, organ material and lifecycle through the near and far representations. |
| 5158/p3 skyline and a barren control | Distance, angle and low sun | Record the crest, colour, projected coverage and shadow through the same moving and held views. |

### Delivery gates

1. **Planet and Geologist.** Bind the Q8 guide and one fixed 90 m
   region to a body recipe. Check axes, metres, shared cube vertices,
   stale assets, crop sensitivity and regional overlap. Cache predictions
   independently of the shelf slider. Next, give adjacent regions shared
   ownership and test the same boundary after eviction and restart.
   Use the [Geologist vector survey](https://github.com/splativerse/studies/blob/e282acb/planet/src/geologic-map.js)
   as the feature reference. Match the regional contours and stable
   point and path IDs alongside continuous local samples. Distinguish
   sediment fill, the deep-basin mask and hydrological floodplains.
   Trace the coast against the final signed terrain.
   Compare geological layers, drainage, exposures, basalt and impacts
   against Geologist individually before offering each capability.
2. **Atmos and Hydros.** Keep broad orographic ascent, inflow and
   humidity distinct from local relief. Check both sides of the ridge,
   air and water currents, cloud bases and ice through seek and replay.
   Sample the final signed land mask for local shore, fetch and placement.
   Verify changes to regional forcing separately. Track outlets leaving
   the predicted footprint as incomplete. Measure whether narrow paths
   survive resampling before declaring them navigable.
3. **Lithos.** Follow Geologist's exposed strata, loose depth, grade and
   erosion into rock and surface recipes. At the mesa measure a cap,
   a steep source, the foot and a quiet floor. Use friction, cohesion,
   gravity and available depth for transfer. Check conservation across
   a page edge. A fan weight alone proves no sediment transport.
4. **Botanist and Plantae.** Compare dry, wet, sheltered and open plots
   with the same material and weather inputs. Explain each recruitment
   decision, including gaps, mixed niches, litter and competition.
   Trace an accepted identity through growth, snag, fallen log and ground
   cover. Compare geometry, cutouts, material response and projected
   area with independently generated Studies fixtures.
5. **Ray.** Reuse those sites to compare procedural, baked PBR and
   hybrid offers at matched exposure. Measure spatial contrast, coverage,
   brightness steps, motion shimmer, CPU and GPU cost and residency
   through ground detail, mixed geometry and splats, aggregates and far
   materials. Run the sterile case with canopy shading both enabled and
   disabled. Keep biome selection and generation in providers. Retire
   superseded paths once the controls pass through the normal launcher.

Record a reference match, a graph observation, an accepted resource and a
visible result separately. A new shader or registration alone closes
none of the downstream checks. Each trial should produce a small replay
or a reproducible mismatch for the next pass.

### Online terrain checks

- [x] Queue a six-face guide, the destination and one neighbouring
  prediction from a body survey. Keep inference outside the frame
  loop and pin each scene to a complete field. Check damaged cache
  entries and A → B → A after restarting the consumer.
- [x] Compare CPU and ROCm Q8 predictions and their water masks.
  Keep separate caches because floating-point differences at sea
  level can move a coast. Compare frame intervals while the worker
  and Ray share the GPU.
- [x] Apply geology-dependent fine relief to prepared fields. Compare
  the signed mask against unmodified Planet Lab predictions on 9354/p6
  and 704/p2. The filled basin stayed fixed. The fir region gained
  0.273 m RMS of relief. Neither changed wet cells at the sampled centres.
- [ ] Give adjacent fields shared ownership of a continuous height,
  substrate and drainage surface. Test cross-face flight, backtracking
  and restart before replacing a survey in flight. Budget speculative
  work against busy frames. An active scene still uses one immutable survey.
- [x] Bound shared persistent storage and check pruning under a live
  observer, restoration, low disk space and isolated damage recovery.

## M7.6 Studies capabilities through modules

**Goal.** At a given place and time, explain why a particular plant, rock
or patch of bare ground is there. Follow its identity through the graph,
the requested representation and the consumer. Use the same test for
each applicable [Studies capability](https://github.com/splativerse/modules/blob/main/shaders/STUDIES.md).

Studies and Splativerse inform each other. Keep each study runnable with
its own tools and fixtures. When a field test reveals a flaw in a study,
reduce it to a seed, inputs and expected result that reproduce there.
Fix the reference or shader there, retest it independently, then compare
the rebuilt module against the revised fixture. Keep adapter, placement
and renderer fixes with their owners. A normal installation runs without
a Studies checkout. No study needs the application to run its tests.

Under [proposed ADR-113](../architecture/world/ADR-113-let-modules-offer-typed-resources-on-demand.md)
the Rust module registers requirements, deterministic observations and
versioned offers. Include identity, frame, units, footprint, time and
revision. A headless query can describe a resource without creating it.
The worker requests a bounded representation. The host resolves trusted
installed programs, validates layouts and owns device execution. Ray
chooses detail, visibility, lighting and transitions. Audio and other
consumers can request their own representations of the same observation.

PBR describes how a material responds to light. A module can evaluate it
procedurally, supply baked maps or combine both. Compare detail in motion,
response under two lights, generation and sampling costs, memory and cache
reuse before choosing per material. Keep a cheaper fallback identifiable.

### Registration and delivery checks

- [x] Compare the 14 catalogue entries at [Studies e282acb](https://github.com/splativerse/studies/tree/e282acb)
  with the 12 CLI and Vulkan entries and the 11 installed compute owners.
  The pack shares 18 distinct shader stages. Keep exclusions explicit.
- [x] Check an empty selection, every owner alone, all 55 pairs in both
  orders and the full pack. Compare exact forms, targets and hashes.
  Reject duplicate, unknown, partly invalid and conflicting selections
  without publishing a partial schema.
- [x] Verify the four bundled profiles, the shader profile and seven ground
  profiles alone and alongside the pack. Ground profiles require a terrain
  probe with footprint support.
  Without it, report the missing `bodies.shore-fragment-area` in m².
  A missing input must never turn into a zero stone count.
- [x] Run one standalone Vulkan fixture per packaged owner. Validate the
  exported programs against the reference buffers or growth counts.
- [ ] For each live consumer record the offer, request, dispatch or CPU
  evaluation, returned resource and actual use. Show skipped work,
  budget cuts, failed inputs and fallback separately. Check removal and
  substitution. Retire duplicate generators once the replacement passes.

Use `splat module capabilities plantae.compute --profile PROFILE --json`
with the shader installation. The exact offer contains its output and
stage forms. Use `dependencies` for extension requirements. A successful
registration can still have an untested observation and unknown activity.
The standalone runner exercises the pack outside Ray. Existing native
paths, including [M7.5 weather](#m75-planet-driven-weather), have their
own evidence of use.

| Catalogue entry | Standalone output or scope | Next evidence of use |
| --- | --- | --- |
| Planet | Upper transfer and veil | Relate coupled weather and ground samples at the same tick |
| Geologist | Part of Planet Lab, no separate kernel | Trace relief and substrate across tile boundaries into Lithos |
| Lithos | Surface moments | Local clasts, weathering and mineral response on the surveyed surface |
| Botanist | Ground claims | Climate eligibility, competition, understory and rejection reasons |
| Plantae | Growth primitives, poses and vertices | Living and dead forms, fallen material and surface response |
| Atmos | Extinction per metre | Compare the same parcel before lighting and in a lit view |
| Hydros | Height, foam and ice | Trace one shelf and a freezing boundary in motion |
| Orbis | Gaussian and light records | Connect body history to the selected planet |
| Astra | Same layout | Compare stellar spectrum and actual illumination |
| Nebulae | Same layout | Preserve separate extinction and embedded lights |
| Cosmos | Same layout | Trace a group from atlas address to projected field |
| Sonus | Stereo at 24 kHz | Check the active listener and captured signal |
| Animalia | Studies acoustics fixture only | Define a biological source and consumer before adding a selector |
| Small | Study UI and measurements only | Identify a useful ring or small-body export and test its consumer |

### First field case

Use system 704, p2, 30° N 68° W, tick 0, `community-v3`. The control
page contained 224 firs among 256 accepted trees and five coconut palms.
At 279.04 K mean liquid-season temperature, the broad crown category
alone allowed palms. Four ground samples under closed canopy reported
zero grass. The worker proposed only stones. Check these observations
before changing any density budget. Counts describe the control only.

1. **Planet and Geologist** supply the settled height, water depth,
   drainage, climate and substrate for the same body revision and area.
   Compare the [tile weights](https://github.com/splativerse/studies/blob/e282acb/planet/TILES.md)
   at shared parent, child and rotated edges. Linear RGBA8 holds volcanic
   rock, basement, sediment and ice, summing to 255. Preserve the ice
   channel through upload. Keep the [filled basin and eroded margin](#what-shapes-the-ground)
   controls so refinement preserves flats and resolves rough slopes.
2. **Lithos** takes those weights, exposure, slope and wetness to propose
   local rock, fractures, weathering, loose fragments and occupied area.
   Report where evidence is insufficient. A reference granite finish
   alone cannot establish local lithology. Keep large relief with Planet
   and apply each displacement once.
3. **Botanist** filters lineages by climate and rooting conditions before
   choosing forms. Resolve canopy, stones, grass, shrubs, litter and
   authored clearings against the same area. Compare the cold stand to
   a warm site and a canopy gap. Explain rejected claims and genuinely
   bare ground. Life supplies occurrence evidence only.
4. **Plantae** supplies geometry, organ anchors and material recipes by
   lineage and stage. Compare Coastal conifers, Fir, seed 1729 in Studies
   at age 50 and forced standing snag and fallen trunk at 100. Keep
   normalized development distinct from simulation time. Trace shed
   leaves, branches, logs and fruit to their parent and ground contact.
   Keep the seed 42 prairie stand as a separate shared-instance control.
5. **Materia and the consumer** resolve interactions such as wetting
   from the source materials. Compare bark, foliage, rock and litter at
   ground level, overhead and at grazing angles. Check coverage and
   lighting through geometry, Gaussians and distant materials. Revisit
   after eviction and rewind. Require stable IDs and decisions, bounded
   work and a trace from admitted records to actual drawing. A texture
   can depict litter while a queryable log needs its own identity.

#### First field results

Modules `1b73959` carries the dry substrate from the pinned Planet
survey into Lithos. The four bytes agreed with the independent Studies
sampler at 1,631 unfiltered sites without water overlays. Only admitted
clasts block roots. In the 2 m fir stand survey the same 254 stone trial
IDs yielded 15 admissions, down from 16. No understory plants were
proposed, so raising the drawing budget cannot fill this gap.

Modules `f79bc43` uses a smooth temperature limit for the current warm
spreading palette. The same 256 root positions and turns produced 224
firs, 17 oaks and 15 other broadleaf trees. Both the ground and ridge
views loaded the updated page in Ray.

Modules `00c6907` adds forest floor claims to community profiles. In the
same 2 m radius the worker accepted 4 ferns, 2 shrubs, 14 litter clusters
and 2 small branches. All 254 stone decisions and 256 regional canopy
IDs stayed fixed. Five Ray views reported zero stream failures. Looking
down at heading 330°, pitch −29°, Ray submitted meshes for 5 ferns,
3 shrubs, 27 litter clusters and 2 branches. The frame covers a different
area than the disk. Submission alone cannot establish pixel visibility.

Botanist uses moisture, canopy fraction and estimated local shade to
vary establishment without a diversity quota. Plantae supplies shared
meshes and a living parent's foliage and normalized development. Stones
take priority over deposits. Only admitted deposits can prevent rooting.
For example, a fir sheltered a fern site and shed needles in the next
plot. Their centres were 9.36 cm apart inside a combined 13 cm contact
radius. Look for `surface_deposit`, `blocked_by` and `blocked_by_parent`
in the ground decisions. The `looks-ground-window` test covers overlapping
pages, rejected recruits, a synthetic gap, a clearing and legacy replay.

This first pass evaluates CPU geometry in the near detail window. The
fern test checks the seeded frond layout against Studies `Pinnate fern`
at seed 1729. Field meshes simplify the leaflets. Shelter currently uses
the nearest accepted tree within the plot's habitat cell. Test adjacent
cell crowns, a warm control and individual lineage suitability next.
Development is fixed per living tree. Snags, whole logs, seasonal litter,
decay, dated ice, material response and distant coverage remain open.

## M7.5 Planet-driven weather

**Goal.** Change a planet’s geography, air, liquid, rotation, seed or epoch
and have all consumers observe the same resulting weather. A new world
should require data alone within the supported physical range.

M7.4 established an end-to-end control using Studies `e282acb`, Mixed coast
side B, land seed 12, weather seed 1729 and ticks 64 → 65 → 64. Keep those
values and independent exports in the tests. No runtime dependency on
Studies, reference files or a named planet is acceptable for weather.

| Owner | Responsibility |
|---|---|
| Planet | Resolve physical inputs and signed geography once. Distinguish ocean, land, ice, vacuum and unsupported media. |
| Atmos | Generate bounded, time-addressable circulation, thermodynamics, cloud forms, phase, optical depth and upper layers. |
| Hydros | Resolve water state, moisture supply, currents, wave energy and swell history from geography and wind. |
| Graph and worker | Bind typed observations to a body, epoch, units, stable identity and provider revisions. Reuse a snapshot for probes and exports. |
| Ray | Validate inputs, select representations and detail, scale and instance unlit shapes, and compute lighting, visibility, shadows and reflections. |

The [proposed resource contract](../architecture/world/ADR-113-let-modules-offer-typed-resources-on-demand.md)
applies to every provider. Use the [study port checks](#porting-a-study) for
new resources and the [retirement checks](#when-code-can-leave) before
deleting the previous producer.

### Weather acceptance checklist

Use this as the shared checklist. For each completed item record the
provider and renderer revisions, reproduction command, observations and
remaining limits. Keep generated frames and timings outside Git.

```mermaid
flowchart LR
    Planet -->|physical inputs| Atmos
    Planet -->|terrain and water mask| Hydros
    Atmos -->|wind history| Hydros
    Hydros -->|moisture and ice| Columns[Atmos cloud columns]
    Atmos --> Columns
    Columns -->|unlit offer| Graph[Graph and worker]
    Hydros -->|sea state| Graph
    Graph --> Inspector
    Graph --> Ray
```

- [x] Establish the Mixed coast reference. Modules `1a3784a` and Ray
  `d54c81dd` passed the timed control with two external wind snapshots.
  Ray `60ab8c35` passed 38 flight checks including replay. These checks
  cover one water world and leave provider independence open.

- [x] Separate domain implementations behind shared field types. Replace
   compiled wind digests and fixed time windows with seeded generation.
   Test the control against independent wind, column, wave and terrain
   observations. Compare a second radius, seed and climate, epoch boundaries,
   a distant seek and a cold return. A weather change must leave terrain IDs intact.
- [x] Carry the selection through the ordinary inspector and scene worker.
   Reject incompatible or missing inputs explicitly. Trace the hash consumed
   by Ray and replay the four seam crossings. Measure cold and steady costs.
- [x] Deliver the unlit lower column and an independently transported
   upper layer through the [typed resource contract](../architecture/world/ADR-113-let-modules-offer-typed-resources-on-demand.md).
   Compare shallow and convective columns with Studies. Verify the
   worker digest, optical moments, materials and layer visibility in Ray.
- [x] Compare both layers with a lower-only control under two sun
   directions. Check the reflected scene, shoreline shadows and
   projected coverage across four levels of detail.
- [x] [Check thin lower layers and cirrus coverage](#thin-cloud-checkpoint)
   against the provider's projected area. Compare the same scene with
   only the suspected lower samples removed. Check levels 7 through 10.
- [x] [Trace both cloud levels and shadow uploads](#cloud-motion-checkpoint)
   during ascent, a sea pan and a shoreline crossing.
- [x] [Separate reflected light and direct transmission](#cloud-shadow-transition)
   at the level 8 to 9 handoff. Repeat with identical lighting and wave
   phase, checking both cached maps and fresh ones.
- [x] Reduce jumps when a moving observer replaces the whole cloud map.
   Check the raw frames on both [oblique climbs](#cloud-shadow-transition).
- [x] [Resolve two generated liquid water coasts](#generated-body-checkpoint)
   through the graph and scene worker. Verify the terrain radius, weather
   digest and replay in Ray. Report dry ground, frozen seas, vacuum,
   methane, an unknown climate and an envelope without ground in the inspector.
- [x] [Verify regional ice at a shoreline](#regional-ice-checkpoint) separately from an entirely
   frozen sea. Compare moisture supply and rendered coverage on both sides.
   Keep unsupported condensates explicit.
- [x] [Follow regional wave energy](#regional-wave-checkpoint) across a
   cell edge, rebase and return. Match the provider's climate seed in
   the inspector, snapshot and camera log. Preserve older snapshots.
- [x] [Isolate the streaks](#cloud-motion-checkpoint) over 704/p2 at 50 km. Repeat with each cloud
   layer disabled separately and compare the underlying surface under
   fixed illumination before changing the water model.
- [x] [Verify automatic selection](#generated-body-checkpoint) on two
   ordinary generated worlds. Repeat with the installation manifest alone.
- [x] Test partial builds. Modules `2f49cd0` passed seven focused tests
   with native Patch, six without it and eleven with placement enabled.
- [x] [Bind regional placement to signed terrain](#regional-placement-checkpoint)
   on both generated coasts. Reject mismatched geography and replay
   the original page after movement and a long seek.
- [x] [Move close-up ground windows and explicit stand profiles](#physical-ground-windows) to physical
   radii. Verify root contact and density across cube seams.
- [x] [Separate cloud cover from the water survey](#clear-skies-and-unsupported-media).
   Verify zero cover, an unsupported medium, vacuum and cold replay
   through the launcher. Preserve atmospheric gas and sea phase.
- [x] [Supply standalone cloud fields](#independent-cloud-fields) without
   coupling them to water. Compare eight skies at their archived camera
   positions and repeat the coupled flight.
- [x] [Move four storm controls to Atmos](#sparse-storm-cells). Verify positions,
   angular spacing, materials, transfer to distant splats and reload.
- [x] Separate the [standalone skies and generated templates](#standalone-skies-and-generated-templates).
   Check the valley, the plate world, the partial adapter and the coupled replay.
- [x] [Retire local weather synthesis](#one-weather-renderer). Keep named
   weather, scalar cover and archived grids usable through the same
   projection and lighting path as provider fields.

### Generated body checkpoint

Modules `2f49cd0` and Ray `62f94991` passed 17 checks through the
application launcher on a fresh native Patch installation. The launcher
resolves `bodyTools.heightProvider` relative to the trusted installation
manifest. An explicit `SPLATIVERSE_HEIGHT_PROVIDER` takes precedence.
An empty value disables automatic selection.

From the application checkout with sibling Modules and Latentverse
checkouts, select the matching Ray executable and scenes through `RAY`
and `SCENES`. Ray needs `height-source-v1`, `height-source-radius-v1`,
`weather-grid-v2` and `weather-sea-ice-v1`. Use fresh settings for each run.

```sh
python3 ../modules/build.py --latentverse ../latentverse --with-patch
export SPLATIVERSE_INSTALLATIONS="$PWD/../modules/build/bare-patch/graphs.json"
unset SPLATIVERSE_PLANET_PROFILE SPLATIVERSE_PLANET_RELIEF SPLATIVERSE_HEIGHT_PROVIDER
SPLATIVERSE_SETTINGS="$(mktemp -d)" ./splat 704 --no-session --browse
```

Looks selects local surveys on partial liquid water worlds with native
Patch. See the [placement requirements](#regional-placement-checkpoint)
for builds with regional populations. A declared zero cloud cover stays clear. Inspect
`weatherFallback` and scene notices for missing renderer capabilities or
an unavailable automatic observation. To reproduce the original opt-in
check with placement suppressed,
set `SPLATIVERSE_PLANET_PROFILE='{"body":"p2","forcing":"body"}'` before
launch. An unavailable explicitly selected survey fails the request.

In the session run `clock set 0; at p2; go p2 7.7 45`. Once loaded,
use `whereami` to check `terrain.referenceRadiusM`, `heightSource`
and `weatherGrid`. Set `clock set 10800010800`, wait for the new scene
and use `clock set 0` to return. Repeat with seed 17305.

| Seed | Radius in metres | Sea coverage | Weather tick sequence |
| --- | ---: | ---: | --- |
| 704 | 3,902,524 | 66% | 0 → 1,000,001 → 0 |
| 17305 | 5,865,722 | 34% | 0 → 1,000,001 → 0 |

The automatic and explicitly selected surveys produced byte-identical
initial weather grids for each seed. Both sessions matched the worker
weather digest and recovered the
original terrain and weather after seeking. Ray rejected each survey
with its radius changed by one metre. The `looks-body-weather` test
in Modules checks the inspector, worker and unavailable inputs without
a display. Six checks passed with native Patch enabled and six with
it disabled. Ray passed 15 cloud and scene tests.

Atmos derives circulation from rotation, tilt and size using a bounded
approximation. Humidity starts at 80%. Ray uses Earth-like scattering.
The body profile selects a settled liquid water coast and leaves other
media outside this model. The physical checks above do not establish
visual continuity between cloud levels. At 50 km above 7.7° N, 45° E
on 17305/p2, a rectangular group of small clouds remained visible after
a 14-second hold. The [thin cloud comparison](#thin-cloud-checkpoint)
traces those spots to the rendering of faint lower samples.

The Mixed coast control passed all 39 checks. At 800 × 600 the first
flight and replay had median GPU times of 5.48 and 5.64 ms and 95th
percentiles of 12.63 and 12.59 ms. Three GPU timestamps were missing
from the first flight. The four surface selections and weather digest
returned after eviction.

### Clear skies and unsupported media

Modules `4c207aa` and Ray `452d6b76` passed 14 checks in eight fresh
sessions. Use the installation in the [generated body checkpoint](#generated-body-checkpoint)
and run these commands on system 704.

```text
clock set 0
at p2
go p2 22.5 84.375
whereami
```

In a fresh session insert `state p2.cloud 0` before `at p2`. Repeat the
original commands in a third session. Inspect `terrain.cloudSource`
and `terrain.cloudsActive`. All three views used `weather-grid` and
the same terrain digest. Only the middle view disabled both cloud
layers and produced empty `bankTilesByLevel` and `sheetTilesByLevel`.
The original weather digest returned on replay. The local significant
wave height was 0.247 m throughout. At 50 km, heading 90° and pitch
−42°, median GPU time was 7.78, 1.96 and 7.68 ms respectively at
800 × 600. These are whole frames during a hold.

The graph forwards zero cloud cover as `forcing.clear`. The weather
revision gains `/clear-v1`. The provider removes both optical layers
and the inset while retaining wind, wave energy and ice. Ray checks
all cells before skipping cloud work. A clear observer cell alone
cannot disable a distant bank.

| System and body | Reason the coupled model declined | Ray cloud source |
| --- | --- | --- |
| 704/p4 | Solid sea | clear |
| 685713/p2 | Methane condensate | clear |
| 6675/p2 | No active atmosphere | vacuum |
| 6675/p1 | Dry surface | clear |
| 1/p3 | Climate outside the pressure model | clear |

For an automatic request with compatible providers, `weatherFallback`
explains each omission. A clear preview can retain gas. The ice surface
on 704/p4 remains frozen. Its estimated cloud fraction of 0.00000468652
previously became 0.05 in the scalar preview. The native route now
reports that fraction and omits the unsupported field. Explicit requests
for unavailable surveys still fail. Earlier renderers can still use the scalar
preview. See [partial installations](#standalone-skies-and-generated-templates).

### Regional placement checkpoint

Modules `264b489` and Ray `6c106df0` passed the two generated coasts and
the 39 Mixed coast checks. The control at 800 × 600 measured 5.59 ms
median GPU time on the first pass and 4.99 ms on replay. The first pass
lacked its last three GPU timestamps. The original region journey passed
33 checks with automatic height selection disabled.

From the Modules checkout, use a Ray advertising
`planet height-source-stream-v1` and build the regional worker.

```sh
python3 build.py --latentverse ../latentverse --with-life --with-patch
export SPLATIVERSE_INSTALLATIONS="$PWD/build/live-patch/graphs.json"
unset SPLATIVERSE_PLANET_PROFILE SPLATIVERSE_PLANET_RELIEF SPLATIVERSE_HEIGHT_PROVIDER
unset SPLATIVERSE_SURFACE_PROFILE SPLATIVERSE_REGION_WORKER
SPLATIVERSE_SETTINGS="$(mktemp -d)" ../splativerse/splat 17305 --no-session --browse --with biosphere
```

Run `clock set 0; at p2; go p2 7.7 45`. Copy the terrain address up to
`@` from `whereami`. Use that prefix with `ray goto` at latitude 7.7°
and longitudes 45°, 45.012°, then 45° at the surface. Repeat on 704/p2
at 25.3125° N and 92.8125° E, moving 0.012° east and back. At the first
pose advance to 10,800,010,800 seconds and rewind to zero.

Planet supplies one signed height snapshot. Ray samples it and passes the
digest and physical radius to the worker on local pages and canopy surveys.
Compare `terrain.surfaceStream` after the renderer reports `renderResident`.
The first world crossed from cube face 4 to 0 and back. The two original
pages recovered 1,199 and 2,531 accepted records respectively. Both restored
the original page digest, first ID and weather hash after rewind. Check
`looks-body-weather` for missing or stale terrain IDs and radius mismatch.

The regional population covers trees, smaller plants and minerals.

### Physical ground windows

Modules `f5aeca5` and Ray `12b704f7` support named ground profiles on
the same signed survey. Repeat the regional placement commands above
with `SPLATIVERSE_SURFACE_PROFILE=community-v3` exported before launch.
Check for `height-source-detail-v1` and `scatter-detail-v1` in Ray's
planet capabilities. Older renderers keep the previous terrain for
named profiles and report `weatherFallback`.

The worker keeps the page chart fixed. It scales the number of proposal
plots with the planet radius, resolves contacts and exclusions in metres
and converts the selected centres back to page coordinates. The fine grid
has at most 32 plots per habitat cell axis. A positive wet fraction suppresses
extra dry detail for that cell. Where one neighbouring cell cannot cover
the 1.25 m competition distance, check `standFallback` for regional placement.

At clock zero, check `terrain.surfaceStream.detail.populationProvider`
for `botanist.population`. Compare the home tile, nearest ID, detail bounds,
accepted count and digest after returning. The same 2 m disk observed
from faces 4 and 0 returned identical decisions in `looks-body-weather`.
This test also changes grade, rejects a wrong radius, checks wet cells
and maps the emitted records back to their proposals.

| Body | Plots per cell axis | Initial detail supplied | East | GPU median at first hold |
| --- | ---: | ---: | ---: | ---: |
| 17305/p2 | 15 | 1,026 | 1,980 | 10.68 ms |
| 704/p2 | 10 | 28 | 28 | 3.73 ms |

The first site crosses a cube seam with half a window on the observer's
page. The second site has a closed canopy. Counts describe supplied
detail on that page before Ray's selection. Timings cover the last 60
frames of each hold at 800 × 600. For ten nearest grass and stone
contacts, reconstructing the signed terrain triangle at the recorded
coordinates agreed with Ray within 0.023 mm.

### What shapes the ground

Planet evaluates a body-fixed direction for each requested vertex.
The provider combines plate relief, erosion, hills, uplift, basins and
gorge cuts. Ray uses the signed result directly and connects samples
with triangles. Shared vertices use the same height at every level.

Generated plate worlds use `reliefModel: "geologic-v1"` with
`detailPct` zero. Planet samples the continuous layers behind the
Studies Geologist contours. Inspect `observation.landforms` for uplift,
mountain building, subsidence, basin fill, margin change, loose material
and depth below the drainage spill. The derived sediment, ridge and
smooth floor weights are estimates. The provider has no salt classifier.

Eight seeded bands from 480 m to about 1.9 m blend rounded relief with
folded crests. Settled interiors at full smooth floor weight receive no
added displacement. Exposed cuts can regain detail. The height change
tapers near the coast, preserves the sign of each sample and leaves the
broad weather boundary intact. The terrain ID includes the model.

The regression in Modules `48299d2` checks 257 points across the same
filled basin at six sampling footprints from zero to 1 km. Each height
must match the broad survey exactly. A change to the classifier cannot
silently move the check to a different basin.

For a regression check on 704/p2, sample 4,096 m east to west at one-metre
intervals. Measure the RMS difference between the actual midpoint and
the mean of each pair of endpoints 16 m apart.

| Site | Centre | Earlier model | Geologic model |
| --- | --- | ---: | ---: |
| Plain, nine parallels spaced 0.015° apart | 25.3125° N, 92.8125° E | 3.9 mm | 12.3 cm |
| Filled basin | 81.7147776° N, 168.1599456° E | 3.6 mm | 0.003 mm |
| Eroded margin | 78.1869541° N, 28.8431833° E | 1.6 mm | 30.0 cm |

#### Earlier offers and sampled relief

Saved offers without `reliefModel` retain the earlier elevation-scaled
noise at zero detail. The Mixed coast control sets `detailPct`
to 80. It uses a cached elevation sample as a source of local variation.
Planet interpolates that sample bilinearly in three projections, with
seeded rotations, offsets and warping at pitches of 870, 90, 11 and
1.4 metres. These displacements change geometry. The survey identity
includes the relief digest.

To check the difference with Modules `2f49cd0`, sample the signed height
interface at one-metre intervals along the parallel through 25.3125° N,
92.8125° E on 704/p2. Cover 2,048 metres east and west. Compare each
midpoint with the average of its two endpoints, then reverse the query
order and verify identical heights. For the second pass retain the
same body and land seed, select 80% detail with the Mixed coast relief
sample and recompute the survey identity.

| Endpoint spacing | Earlier generated RMS difference | With optional relief |
| --- | ---: | ---: |
| 64 m | 0.0160 m | 0.8111 m |
| 16 m | 0.0036 m | 0.2134 m |
| 4 m | 0.0006 m | 0.0507 m |

This measures the terrain between coarse samples at one site. It does
not measure screen error, and the two recipes can move the shoreline.
Keep the optional relief outside the generated default until geography,
placement, water and weather can share its identity.

### Regional ice checkpoint

Modules `63f4a2e` and Ray `62f94991` verified the generated body profile
on both seeds above. Atmos integrates the available air temperature
history over at most 24 hours. Hydros uses a two-degree band around
freezing to estimate fractional ice and reduce moisture supply.
The explicit Studies control keeps its prescribed thermal bands.

In the 704/p2 session, return to clock zero, leave the survey anchored
at 7.7° N, 45° E and run `ray exposure fixed 0`. Copy the portion of
the current address before `@` as `GROUND`. For each row use
`ray goto GROUND@LAT,LON,50000,90,-75` and inspect `whereami` after
the move. Check that `terrain.weatherGrid.sha256` stays fixed. Compare
`terrain.seaSurface` with the inspector's water observation at the same
coordinates. Ice is a fraction of the wet area.

| Site | LAT | LON | Ice | Moisture supply |
| --- | ---: | ---: | ---: | ---: |
| Open water | 22.5 | 84.375 | 0% | 0.36309 |
| Partial ice | 28.125 | 84.375 | 54.16% | 0.16644 |
| Solid ice | 33.75 | 84.375 | 100% | 0 |
| Coast | 25.3125 | 90 | 55.73% | 0.16075 |
| Land | 25.3125 | 92.8125 | No water | Unavailable |

For the image control, anchor at the partial site and look down from
800 m at heading 90°, pitch −72°, epoch zero. On diagnostic copies
replace the entire `seaIce` array with zero or the wet area respectively
and recompute the weather digest. Keep the light and wave phase fixed.
The partial view fell between the two controls. Mean absolute red-channel
differences were 58.30 and 27.02 out of 255, versus 0.00068 on repeat.
The fully frozen 704/p4 reported `fullSea` and `frozenSea` without a
liquid grid. Regional ice changes shading and moisture. Individual
floes and collision remain outside this check. The subsequent
[wave check](#regional-wave-checkpoint) moves beyond the survey anchor.

All 17 generated-world checks, 39 Mixed coast checks and 22 focused Ray
tests passed. At 800 × 600, median GPU times were 6.22 and 6.18 ms,
with 95th percentiles of 11.90 and 11.89 ms. The first run lacked three
trailing GPU timings. Vulkan flagged possible reuse of two presentation
semaphores during the first diagnostic launch. The high views still show
streaks. Neither observation has an established cause.

### Regional wave checkpoint

Ray `f945fbc9` replaces the fixed survey spectrum with a mix of the
four Hydros samples around the observer. Ray caches their wave modes,
mixes energy by wet area and preserves phase when the local origin moves.
It combines nearby frequencies within the 48-mode limit, retaining both
height and slope variance. The whole visible sea still shares one local
spectrum per frame. A distant shore can therefore inherit the observer's
waves. See the [moving reflection measurements](#cloud-shadow-transition).

Modules `229a161` sends the climate seed with the grid. Ray `f4deb3c2`
uses it for the cloud banks, sheets and wind waves. A time change keeps
the random sequence while Atmos and Hydros update the field. Archived
snapshots without a seed retain the previous scene and station defaults.

Repeat the [generated body route](#generated-body-checkpoint) and the
[ice sites](#regional-ice-checkpoint), then return to open water. Compare
`terrain.weatherGrid.seed` to `planet.conditions.patch.seed` at each
tick. The anchor's significant height remains in `terrain.weatherGrid`.
Over water, compare `terrain.seaSurface.significantHeightM` and four
times `terrain.heightRmsM` with the local Hydros observation. Below
half wet coverage the packet tapers toward zero and the local estimate
is absent.

On 704/p2, seed 121251697 gave 0.24674 m on open water, 0.20610 m
on partial ice and zero on solid ice. The open-water reading repeated
exactly after leaving and returning. On 17305/p2 the seed was 1260755857.
Both seeds stayed fixed through the jump to tick 1,000,001.
The native, placement and partial builds passed 7, 11 and 6 checks
respectively. All 23 focused Ray tests passed.

On the Mixed coast flight, repeat the four cube crossings, advance
from tick 64 to 65, return to 64, evict the scene and replay. Seed
1729 passed all 39 checks. Across 890 frames and 886 on replay, the
maximum significant height error against an independent interpolation
of the supplied field was below 0.000001 m. The old fixed anchor missed
by up to 0.0117 m on this route. This checks energy transfer only.
At 800 × 600 median GPU time was 6.06 and 6.19 ms, with 95th percentiles
of 12.23 and 12.25 ms. Three trailing GPU timestamps were missing on
the first pass.

### Thin cloud checkpoint

With Modules `15501ed`, use seed 17305 and body p2 as above. Start at
tick 0 and 7.7° N, 45° E, height 50 km, heading 90°, pitch −42°.
Use fixed exposure at zero stops. Capture two identical runs, then
zero just the seven lower fields in the 97 × 97 inset at zero-based
columns 56–61 and rows 46–51. Update the weather hash on the diagnostic
copy only. Keep the upper layer, wave data, geography and lighting fixed.

The bright spots and dark dots disappeared when those 36 samples were
removed. The central sample had 18% area at optical depth 0.0675, enough
to obscure 1.17% of the ground. Ray `234783ad` shares transmission
between translucent sheets and individual banks. The patch now produces
a faint veil. The uniform test measured 1.22% projected coverage across
levels 7–10. Both generated worlds passed all six checks each. The
Mixed coast flight passed 39 checks with median GPU times of 6.22 ms
and 5.73 ms on replay at 800 × 600. Three timestamps were missing from
the first flight. These timings precede the cirrus change below.

Ray `7dfd4cf4` scales the cirrus overlap correction with optical depth.
In the same uniform ice test described below, projected coverage at
levels 7–10 became 16.00%, 16.00%, 16.30% and 16.31%. The change across
levels 8 and 9 fell from 1.70 to 0.30 percentage points. Run the
[focused Ray checks](#cloud-layer-checkpoint) to reproduce both tests.
All 15 passed. Camera reports now include
`terrain.sheetTilesByLevel`. This counts selected tiles
including empty ones. It cannot establish image continuity on its own.

For a stepped comparison, pin the Mixed coast tick 64 snapshot, add
`(epoch 0)` to its standalone scene and use `exposure fixed 0`. Repeat
the same pass twice, then omit only the upper fraction as described
below. At 7.7058157° N, 45.08° E, heading 270°, pitch −76°, the count of
level 8 tiles dropped from 16 at 110 km to zero at 115 km. All 45
captures matched the requested camera, wave phase and primary light.
At the 55° shore view the mean absolute red channel difference over
the lower half was 0.28 out of 255 between duplicates and 3.49 with
upper coverage removed. At 1,500 m and 44.994° E the corresponding
values were 0.05 and 3.10. These differences include indirect light.
A continuous flight still needs to separate reflection, cloud shadows
and changes in the lower deck during the ascent.

### Cloud layer checkpoint

Modules `7539dae` supplies the `weather-grid-v2` resource. Ray
`b117db4a` accepts that resource and retains an archived v1 reader.
See `planet/README.md` in Modules for the provider comparison and
`docs/scene-format.md` in Ray for the renderer layout.

Atmos supplies the lower fractional area, optical depth, vertical
centroid, free rise and outflow spread. The provider tests compare
spread with the Studies recipe at every cloudy site on both surfaces
at ticks 64, 65 and 64 again. Studies supplies the upper wind and veil
strength. Atmos estimates the ice layer's altitude, thickness and
optical depth. Those three estimates have no Studies reference yet.

Ray selects the Gaussian models and draws the upper field as streaks
and sheets. With an upper fraction of 0.4 and optical depth of 0.5,
projected coverage was 18.00%, 18.00%, 16.30% and 16.31% at levels
7 through 10. The target was 15.74%. The largest change was 1.70
percentage points. Run the focused tests in Ray with

```sh
cmake --build build --parallel 4 --target ray scenecheck weather_test high_clouds_test
ctest --test-dir build --output-on-failure -R '^(weather|high_clouds|cloud_shade|cloud_between|cloud_near|scene-cloud-receiver|scene-weather-.*)$'
```

For the lighting comparison, keep the signed grid, anchor and clock
fixed. Make a second snapshot with only upper coverage (slot 3) zeroed
and update its SHA-256 in the scene. Compare the original sun with
world direction (0.53, 0.52, 0.67). At the shore use heading 55° and
look 14° up, then 12° down from 45 m. Repeat at 1,500 m
and above at 35 km using the flight addresses. The upper streaks
disappeared in the lower-only control. Lighting changed in the water
and on the shore. Moving waves and changes in indirect light limit
what these captures establish about reflection alone.

The integrated run passed all 39 checks at 800 × 600. The first frame
took 863 ms wall time and 61.26 ms GPU time. Three GPU samples were
missing from the first flight. The 3,457,712-byte tick 64 snapshot and
all four held addresses returned after a seek and scene eviction.

| Run | Median GPU | 95th percentile GPU | Shore hold median GPU |
| --- | ---: | ---: | ---: |
| Earlier single layer | 5.07 ms | 12.12 ms | 14.01 ms |
| Two layers | 5.62 ms | 12.61 ms | 14.85 ms |
| Two layers after eviction | 5.90 ms | 12.69 ms | 14.63 ms |

### Cloud motion checkpoint

Ray `295ca502` adds `terrain.bankTilesByLevel` and
`terrain.cloudShadowFrames` alongside `terrain.sheetTilesByLevel`.
Record selection and upload times separately from weather identity.

On the Mixed coast control, hold epoch, exposure and wave phase at zero.
At 7.7058157° N, 45.08° E ascend from 99 to 126 km at heading 270°
and pitch −76°. Repeat at 45 m above 45.00001° E with a pan from 50°
to 60° and pitch −12°. Fly east from 44.990° to 44.998° E with both
endpoints at 1,500 m, heading 90° and pitch −60°. Include a lead-in and
hold. Repeat the full sky, then compare lower only, upper only and clear.

In 15 captures at 480 × 360, neither shadow map updated during motion.
The first ascent lost its last eight level 8 sheet tiles at 112.43 km.
The largest frame-to-frame change in mean red from 109 to 116 km was
0.74 on a scale of 255. The duplicate sea pan differed by 0.07 on
average in the lower water region. These means can hide local flicker
and combine reflected light with changes in illumination. Qt framebuffer
capture also emitted two known Vulkan memory diagnostics. The
[follow-up](#cloud-shadow-transition) measures the signals separately.

For 704/p2 at 50 km, repeat the regional ice views with the same layer
controls. Removing lower banks cleared the long dark streaks under low
sun. Removing upper sheets cleared thin wisps. At the partial ice site,
the dark streak direction was 98° from horizontal against a projected
solar direction of 94°. The shadows became rounder at higher sun.
Shadow extent and intensity still need independent checks.

### Cloud shadow transition

Ray `1e9cec30` transfers optical depth from four fine streak tiles to
their resident sheet over the last eighth of the split range. All four
use the same parent distance. The camera draws one level. This changes
the shadow maps and leaves the Atmos field and cloud selection intact.

For the Mixed coast ascent above, stop at 111, 111.6, 111.9, 112.1,
112.3, 112.5, 112.7, 113 and 113.6 km. Repeat in reverse. After each
jump, wait for a new global map and at least four more frames. Track
fixed ocean patches across all poses. In a diagnostic copy of the sea
pass, isolate reflected cloud light, direct sun transmission and
reflected sky occlusion before camera haze and glint. Check a clear sky
at 112.1 and 112.7 km for full transmission and zero cloud contribution.

At 112.1 to 112.3 km the last four level 8 tiles retired. Across 293
matched patches, the largest change in mean direct transmission fell
from 5.25 percentage points on Ray `452d6b76` to 0.28. Reflected sky
occlusion fell from a 2.07 point change to 0.18. The short moving
ascent reused its shadow map. These figures describe rebuilt maps at
held poses.

To force replacements in motion, climb from 86 to 138 km at the same
latitude, heading and pitch. Fly from 45.06° E to 45.10° E, then repeat
the climb in the opposite direction. Save raw frames alongside the
camera log. Two passes each way caught 16 global uploads. The largest
local changes at upload reached 8.8 percentage points for direct sun
and 22.9 for reflected sky occlusion. Investigate the moving map extent,
its filtered cells and the fallback beyond them separately. Use the raw
frames for this check. On a shoreline pass a decoded H.264 patch jumped
87 levels out of 255 while the encoder input changed by 0.14.

With the production renderer and Modules `4c207aa`, all 39 launcher
checks passed. Median GPU times at 800 × 600 were 4.63 and 4.64 ms
for the flight and replay. The 95th percentiles were 8.17 and 8.39 ms.
Three initial GPU samples were unavailable.

#### Moving map replacement

Ray `07a39db8` measures the local fade from current eye height and
distance. The texture boundary still guards reads. Rough reflections
sample the entire column of the outer shadow map before using the
global mean. Both changes reuse the current frame's data.

Repeat the two climbs above twice each. Track 12 × 12 pixel water
patches through six raw frames around each upload. With Modules
`3e21d2b` the control on Ray `0e584ca7` caught 17 uploads and the
new renderer caught 16. Neither run repeated any samples.

| Largest patch change in percentage points | Control | Camera fade alone | With outer map |
| --- | ---: | ---: | ---: |
| Reflected sky coverage | 21.68 | 9.41 | 3.09 |
| Direct transmission | 7.88 | 4.27 | 5.98 |

For each upload, average the absolute change over visible patches.
The median of those averages for reflected coverage fell from 2.74
points to 0.11, similar to ordinary frames. The fade alone gave 3.19.
Direct light still needs work. The worst westbound patch rose from
3.40 to 4.08 points. Uploads occurred at different heights.

At the settled 112.1 to 112.3 km transition, the worst changes in 293
matched patches were 0.40 points for transmission and 0.21 for coverage.
Both clear holds showed full transmission and no reflected cloud signal
in over 56,000 open water pixels each. Only count pixels whose entire
7 × 7 neighbourhood is inside the frame and over water.

All 39 Mixed coast delivery checks passed. Flight and replay each
crossed four seams and used byte-identical weather. At 800 × 600
the GPU medians were 4.60 and 4.71 ms, with 95th percentiles of
8.25 and 8.35 ms. Three initial GPU samples were unavailable.
Earlier runs reached 5.54 ms median, so compare costs under matched
load before attributing a speed change to the shader.

### Before removing the standalone generator

At Ray `b117db4a`, 12 committed scene files explicitly name weather,
cover or a suspended substance. Start with the nine `weather-*` cases,
`cloud-receiver`, `storm-front` and `mirror-ring`. Also trace inherited
defaults and generated scenes. This count only includes explicit forms.
The archived grid reader and standalone scene synthesis are separate
compatibility concerns.

Ray `452d6b76` rendered all 12 explicit scenes and the inherited
`continents` case with `terrain.cloudSource` set to `local`. To repeat
the baseline, set epoch zero before including each scene. Keep its
camera at 480 × 360. Use fixed zero exposure for landscapes and the
authored zero stops for the two solid scenes. Capture after four
seconds and again one second later. Confirm the address stays fixed
and clouds stay active. The mean absolute RGB difference between
holds ranged from 0.054 to 1.27 on a scale of 255. Animation can
continue during the hold. Both `cloud-receiver` and `mirror-ring`
reported Vulkan semaphore reuse (`VUID-vkQueueSubmit-pSignalSemaphores-00067`).
These pairs establish the baseline for a future provider replay.

For each consumer record its replacement, a passing replay or scene
check, and the obsolete code removed. A bare Ray checkout must still
open direct scenes without a graph host. A selected provider whose
resource is unavailable must report the missing input.

### Independent cloud fields

Modules `2ae67cf` shares the Atmos column solver and optical layout
between the Planet survey and the standalone exporter. Ray `9c479f88`
loads a digest-checked `cloud-field-v1` snapshot directly. See
[the format](https://github.com/splativerse/ray/blob/9c479f88/docs/scene-format.md#clouds-without-a-water-survey)
and [the exporter](https://github.com/splativerse/modules/blob/2ae67cf/atmos/README.md).
From Ray, try the fair sky with

```sh
./build/ray --view --scene scenes/planet/weather-fair.scene
```

Fair, overcast, warm front, wisps, dust, smoke, mirror ring and cloud
receiver now use four authored soundings. The viewer needs only the
scene and its assets. Each example supplies one column for the planet.
The reader also accepts 128 × 65 columns. A snapshot fixes the weather
at its tick. Use the coupled provider for evolution and regional detail.
Smoke and dust retain the authored aerosol override.

Repeat the 13 baseline poses above. Check `terrain.cloudSource` is
`cloud-field` for those eight scenes. Confirm `terrain.cloudField`
matches the file digest, seed, tick and both optical depths, and that
there is no `weatherGrid`. All 13 kept their camera addresses. Direct
sunlight crossed the new fair bank with the original contrast thresholds.
Presentation semaphore reuse was reported on both solid scenes and on
the warm front and dust captures.

Mixed coast kept the previous coupled file byte for byte. All 39 checks
passed again with four seam crossings per clip. At 800 × 600 the flight and replay had median GPU costs of
5.52 and 5.72 ms and 95th percentiles of 10.99 and 10.88 ms. The previous
control was faster. Recheck under matched load before attributing the
difference. Three first-flight GPU samples were missing.

### Sparse storm cells

Modules `fd62ba0` solves a prescribed convective sounding, then places
cells along a great circle using the body radius, seed and band salt.
Ray `832cba28` accepts the cells in `cloud-field-v2` and rejects a
mismatched radius. See [the atmospheric inputs](https://github.com/splativerse/modules/blob/fd62ba0/atmos/README.md#localized-convection)
and [the row layout](https://github.com/splativerse/ray/blob/832cba28/docs/scene-format.md#localized-storm-cells).

`storm-front`, `weather-thunderstorm` and `weather-storm-line` share
11 linked cells. `weather-storm` uses eight isolated cells. This
completes the 12 explicit standalone examples. For a direct check
from Ray, run

```sh
./build/ray --view --scene scenes/planet/storm-front.scene
ctest --test-dir build -R '^(distant|high_clouds|scene-weather-.*|scene-storm-front)$' --output-on-failure
```

Inspect `terrain.cloudField.stormCount`, the digest and camera address
before and after reload. All four poses retained these values and
advanced the scene serial. The largest mean absolute RGB change was
0.545 on a scale of 255. The ground view also passed with
`RAY_RETAIN_DEVICE=0`. The depth test found zero incorrect culls over
120 measured tropical frames. The high cloud test follows an isolated
cell at levels 7, 10 and 12, checking the optical weight through the
transition to two Gaussians. The exporter reproduced all six snapshots.

These snapshots prescribe the band courses and launch elevations.
The coupled survey includes convection in its lower columns. Keep
the two contributions separate until the provider can allocate
condensate between them.

### Standalone skies and generated templates

Ray `44d34851` splits the resources. Upgrade Looks to Modules
`3e21d2b` or later first. It reads `planet/continents.inc` and still accepts earlier installations
with only the original `continents.scene`. The new standalone scene adds a
fair Atmos sounding to the same plate template. The 21 valley examples
that previously inherited weather use `fair-world.inc`. Keep `world.inc`
neutral for custom skies.

When Ray advertises both `planet cloud-field-v1` and `cover-zero`, Looks
reports any positive climate fraction in `said` and supplies a clear
preview if the provider is missing. A supported native survey
still supplies the coupled grid. With older capabilities the adapter
retains the scalar preview. An explicit unavailable survey still fails.

Check the `continents` and `forest` cameras on reload. Both should report
`terrain.cloudSource` as `cloud-field`, with the same digest, address and a
new scene serial. A uniform sounding can move with scene wind. Geographic
grids and storm bands keep their supplied positions.

For the light shaft comparison, keep the camera at 4,873 m above the sea.
The ordinary fair deck lies below the observer, where its bright tops
obscure shadows in the haze. Use the elevated Atmos sounding with a
5,482 m base and fix exposure at zero stops for both surfaces.
The matte view measured 4.14 levels along the sun rays and 2.47 residual.
The open sea added 12.37 levels in the lower third while the sky changed
by less than 0.01 on average, on a scale of 255.

The forest kept its 0.99 px splat width as the wind brought new clouds
into view. For the crystal occlusion check, the new camera looks through
the edge of a bank with the light behind the camera. Removing the crystals
changed 139 pixels above the eight-level threshold. The largest block
difference between the glass passes was one level.

The Mixed coast check passed all 39 assertions with the same weather
bytes as before. Median GPU times at 800 × 600 were 4.57 and 4.65 ms
on the flight and replay. Three first-flight samples were missing.

### One weather renderer

Ray `0e584ca7` removed the second weather generator. Planet, Atmos
and Hydros own the world state. Ray projects a supplied field, selects
detail and computes light. Archived grids still load. Standalone
[scene names and cover](https://github.com/splativerse/ray/blob/0e584ca7/docs/scene-format.md#clouds-without-a-water-survey)
select bundled Atmos snapshots. These are examples. To change seed,
location or time, request a new field from the providers. No request
leaves authored geometry alone. Explicit zero cover also suppresses
cloud samples in a Gaussian file.

The bank and storm representations share one table of 24 shapes.
At 120 sites spanning 26 km each, levels 6 through 9 hid 26.7%, 27.7%,
26.2% and 26.9% of the sky. The largest regional difference from
individual banks fell from 12.3 to 3.4 percentage points. All 16,243
sampled deck positions cleared the ground. Five crowded storm banks
still hid less sky than five unconstrained banks, 69.2% versus 83.1%.

To repeat the CPU checks from a built Ray checkout, run

```sh
ctest --test-dir build -j4 -R '^(weather|kinds|high_clouds|reference|same_tiles_.*|scene-.*|ground_split|cloud_.*|distant)$' --output-on-failure
```

All 101 checks passed. The standalone reload control verified fresh
frames with device retention enabled and disabled. The known Qt
presentation semaphore diagnostic remains open.

Modules `3e21d2b` and Ray `0e584ca7` passed 39 Mixed coast checks
through the launcher. The 3,457,724 weather bytes matched after
eviction and replay. With the build idle, GPU medians at 800 × 600
were 5.43 and 5.54 ms. The 95th percentiles were 10.76 and 11.16 ms.
Three trailing GPU samples were missing on the first flight. Investigate
the 19% increase in median time versus the previous control. It was
already visible before the projected coverage correction.

### Native weather checkpoint

Modules `397bdbf` separates Atmos, Hydros and their spherical grid.
Planet composes both through one graph observation. This earlier
control supplies climate settings explicitly. The generated body
checkpoint above exercises automatic selection for liquid water.

Use the Modules checkout's `planet/README.md` to generate the independent
controls at Studies `e282acb`. With those directories set, run

```sh
cargo test --release --locked -p planet -p atmos -- --include-ignored --nocapture
python3 bodies/sample/planet_test.py build/bare-patch/bodies/bin/sample "$PLANET_REFERENCE"
```

The two Mixed coast wind grids matched all nine channels. A 4,200 km
world with seed 311 matched wind and history at ticks 0, 23, 24, 31, 32
and 1,000,001. The graph test changes the climate seed on a second body,
checks that terrain identity survives, and returns after a cold seek.

Ray `60ab8c35` passed 38 checks on the 800 × 600 Mixed coast flight.
Hold the clock at zero, cross longitude 45° at latitude 7.7058157°,
descend from 500 km to 45 m, and return. Advance 10,800 s, seek back,
then replay after scene eviction. Compare the weather digest and four
held addresses. The first frame used 816 ms CPU wall time and 59.32 ms
GPU time. Flight and replay medians were 5.07 and 5.03 ms GPU respectively.

Seed 42 Plantae remains an independent follow-on. The existing resource
and provider substitution checks still apply.

## M7.3 Resource delivery

**Goal.** Follow one physical observation from a selected Rust module to
a reusable procedural material in Ray and a headless consumer. Establish
where the output came from, what it cost and which consumer used it.
[ADR-113](../architecture/world/ADR-113-let-modules-offer-typed-resources-on-demand.md)
proposes the ownership and resource contract. This work extends step 4
of the [delivery order](#delivery-order).

**M7.2 baseline.** At Studies `f75310d` the audit covered 14 catalogue
entries. Eleven optional compute providers ran through a standalone
Vulkan runner. The live woodland and prairie workers listed those eleven
registrations and five active detail generators. The woodland window
had no shrub proposals. All 506 admitted flowers shared stands. Track
missing proposals separately from resource delivery.

### First proof

Start with one Lithos surface and its dry roughness. Use a measured
moisture input or state the test value explicitly. Offer an aligned
procedural PBR tile set from the owning module. Let Materia apply wetting
where permitted. Keep the physical roughness query available without a
texture bake. One CPU implementation and an existing Ray form are enough
to prove this boundary. A GPU path has its own execution check below.

| Stage | Deliverable | Check before advancing |
| --- | --- | --- |
| 1 · Discover | Publish a provider-owned, versioned material offer with its dependencies, scale, channel conventions, cost bounds and supported forms. Inspect it through the selected graph. | With Ray closed, distinguish absent, unsupported, measured zero and missing moisture. Trace dry and effective roughness to the same source. Verify an unrelated provider still works when this one is disabled. |
| 2 · Produce | Resolve a bounded tile on demand. Use one seed and physical frame for base colour, normal, roughness, height and occlusion. Record the actual channels and sizes. | Repeat a sample after eviction. Check alignment at a shared edge and two resolutions. Compare physical roughness with the declared texture response before filtering. Keep a locked finish unchanged. |
| 3 · Consume | Deliver through the normal Looks and Ray path under an opt-in profile. Record the selected form, generation, binding and use. | Hold the camera and compare two lighting directions with the current material control. Capture a grazing approach and return. Verify stable placement keys, reported fallback with the offer disabled, bounded memory and frame cost. |

Stages 1–3 are the first goal. Use a mineral control without Life and
one mixed patch. Reuse the [continuous surface review](milestone-7.md#continuous-surface-materials-and-object-to-material-decomposition).
Preserve the previous profile and report unsupported channels honestly.
An exported texture, a registration record or a successful dispatch alone
cannot close stage 3.

### What the first proof replaces

Trace the active caller before changing a rule. The following boundaries
come from Modules `a67ba32`. Preserve the existing default during the
opt-in comparison. Decide on promotion, revision or removal at its review.

| Current path | Decision for M7.3 | Evidence at review |
| --- | --- | --- |
| `patch/src/lib.rs` supplies dry roughness 0.94 for the original non-ice sample | Keep that value in the pinned control. A selected mineral source supplies its own roughness. Reuse Materia's wetting rule for both the query and maps. | Change the source once and trace both results. A missing source must not silently pick up the pilot constant. |
| `bodies/looks/main.cpp` calls `attachPatch` with streaming off | Keep the fixed coast test as a control. Deliver the new resource through the normal streaming route in `bodies/looks/stream.cpp`. | Trace the resource from the worker receipt to a Ray binding. With streaming on and the old patch switch off, the same observation must reach Ray. |
| Optional material selection and fallback | Record which current surface contribution the offer covers. Replace that contribution once. Preserve independent layers and the supported no-provider case. | Disable the offer and verify the original control. Enable it and prove the covered contribution is not evaluated or applied twice. Report the selected source and fallback reason. |

When the new route becomes the default, remove the trial selector and
any duplicated rule in the same change. If the trial is rejected, remove
its production hooks and keep the comparison outside the runtime. If a
specific caller still needs the previous path, record that caller and its
remaining migration test in the [retirement record](#when-code-can-leave).

### Follow-on goals

1. **Module-owned GPU work.** Move one kernel and its input packer behind
   its provider's offer. Have Ray validate the declared layouts and bounds,
   schedule it and reuse the result on device. Compare a Plantae stand
   against a pinned reference and exercise a device without that feature.
   Keep the shared shader pack as a comparison until the replacement passes.
2. **Multiple views of one population.** Request detailed geometry,
   aggregate Gaussians and material coverage independently for primary,
   reflected and shadow views. Check that a distant request skips leaf
   expansion. Track shrubs, litter and windfalls from proposal through
   consumption at the two M7.2 sites and an authored clearing.
3. **Shared fields and other consumers.** Resolve a Planet Lab weather
   observation and pass an unlit parcel to Atmos. Compare integrated
   extinction and a relit view. Exercise a physics or sound consumer of
   the same material properties without a renderer.
4. **Independent installation.** Add a second provider using the existing
   forms, such as a crystal deposit with a procedural finish and collision
   shape. Swap it through a profile with unchanged engine binaries. Test a
   rejected version and restore the original selection before
   [retiring duplicated paths](#when-code-can-leave).

## M7.1 · Independent modules and material foundations

**Goal.** Bring first-party generators into one modules repository. Give
each provider a versioned Latentverse contract and a way to inspect, verify
and select it through the CLI. Prefer Rust for new generators. From a clean
build, generate a world, explain a flower, a stone and a gap without opening
Ray, then compare the graph with what Ray actually presents. Disable a
provider and restore the pinned selection to reproduce the observations.

**Any module can supply a material.** A leaf can carry a generated vein
pattern and an authored building can bring its own glass. [Materia](#materia-and-material-origins)
is the proposed graph provider that resolves how those materials interact
with their surroundings. The same observation should explain a wet leaf
to an inspector, supply its optical response to Ray and inform a sound
provider about a raindrop striking it.

[Integration roadmap](integration-roadmap.md) · [M7 field tests](milestone-7.md#five-review-points) · [Optional providers #33](https://github.com/splativerse/splativerse/issues/33) · [Diagnostics #17](https://github.com/splativerse/splativerse/issues/17)

### Choosing a test world

M7.1 can change the generated universe. Choose sites by the conditions
needed for the question. The current seeds, system and body names, landing
coordinates, profile names and checkout layout are replaceable examples.
Keep old runs as evidence. A new generator need not put the same prairie
on 5158/p3 or even produce that planet.

Use a bounded graph search to find suitable cases. Record the selection
criteria and the chosen seed, body, frame, footprint, epoch, provider
revisions and configuration. Reuse that record for a matched comparison.
If a revision changes the site, report the change and select a new case
for the field test. Keep the original record for replay with its own build.

### What should stay stable

Establish a reproducible baseline when M7.1 passes. Pin the seed scheme,
provider revisions, inputs and resources together. After that, aim to
limit changes to observations that depend on the revised input.

| Change | Check |
| --- | --- |
| Renderer, display budget or texture resolution | The same stars, terrain samples and plant IDs resolve before and after the change. Presentation may differ. |
| Add an unrelated provider or reorder registrations | Existing decisions retain their identities and random draws. Key random streams by stable entity and decision IDs. |
| Change a physical material rule | Trace the affected observations, such as flotation or substrate suitability. Verify an unrelated observation remains stable. |
| Revise formation, terrain or the seed scheme | Version the change, identify downstream effects and record a new baseline. Report unavailable revisions when opening an older world. |

Check a few representative paths through the graph. A failed replay with
identical pinned inputs is a regression. A deliberate change across generator
versions needs an explanation and a comparison of the affected paths.

## Delivery order

Steps 1 and 2 are available on application `main`. Steps 3a
and 3b have a [consolidated build for comparison](#migration-and-build-recovery).
Step 4 has a [headless pilot](#inspect-the-rust-pilot).
The [field tests](milestone-7.md) describe
the outcomes we want on a planet. These steps describe how to ship them.
Each step ends with an integration review against the last working build.

| Step | Work | Evidence needed to advance |
| --- | --- | --- |
| 1 · Inventory and checks | Add read-only discovery to the application. Start with an authored scene, a catalogue, a living region and a selection without Life. | Resolve an authored asset headlessly. Show the provider, revision and evidence for each claim. Detect an intentionally broken claim. Explain a missing input and a measured zero differently. |
| 2 · Lifecycle and replay | Select trusted local packages, validate changes and record the resolved profile for a session. Resolve programs and assets independently of the source checkout. | Disable a provider in a copy of the profile, inspect dependants and restore it. Reject an incompatible update without changing the working session. Reopen a pinned world and reproduce its observations. |
| 3a · Establish the control | Reconcile the Life and Bodies population branches, regional queries and the application checks. Review Navigator command chaining separately. | A clean build can trace a flower, an opening, a chip and an empty region across eviction. Compare the saved worker manifest and the optional habitat profile. Confirm the same scene works with no generator. |
| 3b · Consolidate providers | Move the reviewed providers into [one modules repository](#one-modules-repository). Coordinate build, host and contract changes on migration branches. | Restore a clean build from the new layout, compare the step 3a observations and verify that partial profiles still work. |
| 4 · First Rust providers | Port Lithos, Plantae and Botanist samples alongside a first Materia resolver. Use existing substrate and moisture observations and an authored Structures asset. | Compare the [shared patch](#one-patch-four-independent-providers) with enrichment on and off. Run the [ice boulder check](#ice-boulder-check) headlessly. Substitute each provider independently and publish parity gaps. |
| 5 · Extend the world | Complete the remaining generator families. Connect Orbis, Atmos, Hydros and Sonus to the same material queries. Trace inventory to Astra, Cosmos and Nebulae as evidence becomes available. | Repeat on exposed rock, frozen ground, vacuum and a non-water medium. Explain missing formation inputs. Verify moving weather, local buoyancy and audible response independently at the requested epoch. |
| 6 · Verify removals | Audit the removals made during each migration. Compare ordinary flights, actual page budgets and clean restores. | A new checkout reproduces the supported routes with the old paths absent. Explain every remaining compatibility branch by its consumer. |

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

The regional review exported 44 extensions, 103 observation providers and
225 properties without the CPU terrain probe. Setting `SPLATIVERSE_TERRAIN_PROBE`
to the built `wind_fetch` executable raised those counts to 47, 106 and
225 respectively. These are rows in one selected schema. An extension may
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

The [survey marker](https://github.com/splativerse/structures/blob/8c476d9/examples/marker/marker.inc)
uses its mesh's own materials. Ray already supports [named materials, inheritance
and patterns](https://github.com/splativerse/ray/blob/6f5abefc/docs/materials.md)
and a [local terrain grid](https://github.com/splativerse/ray/blob/6f5abefc/docs/scene-format.md#local-material-on-a-solid-surface)
with two overlapping cover fractions, fines and organic mat. Preserve both
paths as controls. Neither establishes support for arbitrary material layers.

## One modules repository

[splativerse/modules](https://github.com/splativerse/modules) brings
Bodies, Life, Structures and the Events design together on public `main`.
One change can update a
producer, its consumers and their shared fixtures. A user can still choose
Structures alone or inspect a sterile world without installing Life.

Keep five other repositories independent.

| Repository | Responsibility |
| --- | --- |
| `latentverse` | Define the versioned graph and registration contract, validation rules and conformance examples. |
| `splativerse` | Resolve trusted installations, profiles and saved selections. Run the CLI and integration checks. |
| `navigator` | Present the world, controls and module status through the application. |
| `ray` | Advertise rendering and simulation forms. Consume resolved scene resources. |
| `studies` | Preserve independent experiments, controls and reference implementations for comparison. |

Use a Cargo workspace for Rust providers. Give each independently selectable
module its own crate, tests and manifest. Keep shared code small and
limited to bindings, adapters and test utilities where possible. A crate
that needs another provider's observations declares that requirement
through Latentverse. For example, Botanist can consume a stone footprint
without linking to Lithos internals. Run the same conformance checks
against a substitute provider built outside the workspace.

| Current source | First destination in `modules` | Preserve during the move |
| --- | --- | --- |
| Structures | `structures/` with the existing Rust `scene-attach` adapter | Standalone authored assets, geographic attachments, lights and material libraries |
| Bodies | `bodies/` with the C++ atlas, system, sampler, providers and Looks adapter | Graph IDs, selected extensions, sampling frames, terrain and region results |
| Life | `life/` with the existing C++ generation and placement controls | Standalone habitat queries, plant identities and optional integration with Bodies |
| Events | `events/` with its design notes | Keep implementation status explicit. Notes confer no executable capability. |

Add the first Rust ports under `lithos/`, `plantae/`, `botanist/` and
`materia/`. Keep CMake targets available while each port earns parity.
The source move and a change to a generator's behaviour need separate
comparisons. Each installed module records its own ID, revision, supported
contract versions and artifact digest alongside the shared source commit.
Profiles select capabilities independently of workspace membership.

### Migration and build recovery

The [consolidated build](../../programs/README.md#try-the-consolidated-build)
preserves each source history and licence under its previous repository
name. Bodies and Life still use CMake. Structures is the first Cargo
workspace member. Events contributes design notes. Use separate build
directories for comparisons. Omit `--with-life` to generate
`build/bare/graphs.json` and select landscape and regional ice alone.

The clean checkout check used an explicit Latentverse path and an empty
parts directory for graph queries. Disabling the biosphere removed 16
registrations. Restoring it reproduced the 31,629-byte regional sample
exactly. The authored scene and atlas also worked independently. To return
to the original providers, unset `SPLATIVERSE_INSTALLATIONS` and reopen
the profile pinned to that build. Keep both sets of binaries available.
Downstream CI, viewer comparisons and source retirement still need review.

Use the following checks when repeating the migration.

1. Record source revisions, open branches, licences, saved selections
   and baseline results. Preserve Git history and map each old path to
   its destination. Retain unmerged work and independent experiments.
2. Replace checkout-relative assumptions in the host, including
   `runtime/profiles.py` lookups for `bodies/build/bin` and atlas resources.
   Resolve them from trusted installation records. Document replacements
   for any retired selectors such as `bodies.atlas` and `bodies.sample`.
3. Move Structures first to exercise the Rust workspace, then bring Bodies
   and Life across together with their build dependencies. Update launchers,
   CI, fixtures and clean-build instructions. Track each broken target,
   the affected consumer and the check that restores it.
4. Build from fresh checkouts without the old sibling directories. Compare
   scene, catalogue and region schemas by identity and units, replay a pinned
   world, run with Life absent and reopen an authored asset. Reject an
   incompatible provider without disturbing other valid registrations.
   Verify rollback to the recorded build. Keep the old repositories
   available until a separate [retirement review](#when-code-can-leave).

## Responsibilities and registration

Follow [ADR-105](../architecture/world/ADR-105-select-modules-independently-of-repository-boundaries.md).
A module has an independently selectable identity, contract, tests and
release revision. Start with a Rust library and a small executable adapter
for a new generator. Existing C++ providers can implement the same contract.
A stable dynamic library ABI and live unloading are separate decisions.

```mermaid
flowchart LR
  Host[Splativerse profile and trusted packages] --> Resolver[Latentverse registrations]
  Providers[Independent providers] -->|offers and requirements| Resolver
  Resolver -->|selected observations| Query[Headless query and explanation]
  Resolver -->|origins, conditions and rules| Materia[Optional Materia provider]
  Materia -->|effective properties and reasons| Query
  Materia -->|contact and medium properties| Sound[Sonus]
  Resolver -->|resolved inputs| Generator[Provider generation]
  Generator -->|local representations| Adapter[Scene adapter]
  Materia -->|resolved material| Adapter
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
- **Materia** evaluates registered interaction rules on demand. Providers
  retain their original definitions. A consumer may request the source,
  the enriched result or both.
- **Ray** advertises supported forms, handles representation cost, simulates
  local motion and renders geometry, materials, optical media and light.
  The audio path consumes resolved listener inputs. Neither path infers
  a biome from a module name.

Keep the installation record small. It identifies a trusted entry point,
package revision and supported contract versions. Discover the actual
vocabulary from executable registrations. Worlds and profiles carry logical
IDs. Only the host maps IDs to programs. Record a resolved selection beside
the world, including provider and generator revisions, configuration,
resource digests and seed scheme. Preserve identities and random streams
through source moves. Version intentional changes to generation separately.

<a id="proposed-cli"></a>

## Module CLI

**Proposed first integration.** Use the [session scripting contract](../architecture/world/ADR-112-share-one-session-scripting-contract.md)
to move useful routes and tools into the application. Keep the profile
choice outside the route. Run [prairie](../../programs/prairie.splat) on
5158 with the biosphere selected, then use [wind-study](../../programs/wind-study.splat)
on the kept 190 coast to check command and tool composition.

**Startup reporting.** Navigator reports the requested profile, selected
generator parts, system load, tool registration and the first scene Ray
acknowledges. Graph and sampler counts arrive on existing schema requests.
Use `--startup-report verbose` to see individual schema entries and
`--startup-report quiet` for silence. The report starts no additional
workers. JSON and unattended runs default to quiet. Reporting individual
worker activation, skipped dependencies and the request that used each
provider remains open. A registered capability can stay unused.

**Available for review.** The [read-only commands](../../programs/README.md#check-selected-modules)
inspect the current graph selection and run bounded headless checks.
[Isolated profiles](../../programs/README.md#try-a-profile-change) support
staged selector changes with one previous selection for rollback.
The schema distinguishes profile selectors, extensions and observation
providers. Unknown attribution stays explicit. Session integration,
package installation and the remaining diagnostics below are planned.

| Command under `splat module` | Result |
| --- | --- |
| `list`, `info ID`, `capabilities ID`, `dependencies ID` | Selected graph, providers, declared outputs and exported requirements. |
| `check ID`, `test ID`, `verify --all` | Check registration, run a supported fixture or exercise the selected profile. |
| Planned · `graph`, `doctor`, `explain ID --at ADDRESS` | Trace one bounded request through selection, conflicts, omissions, fallback and observed delivery. Include time, footprint and resolution where relevant. |
| `pin --output FILE`, `enable ID`, `disable ID`, `update ID`, `rollback` | Create a managed profile, change selectors, accept a new trusted graph build or restore the prior selection. Preview with `--dry-run -v`. |
| Planned · `install PATH`, `reload ID`, `remove ID` | Manage packages and report consumers and saved revisions that depend on them. |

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
With the plant provider disabled, report the missing selection. If a worker
returns 100 tufts and the viewer admits 60, the report should identify the
40 omissions and the relevant budget. If no presentation evidence exists,
leave presentation unknown. A valid fallback verifies only the path exercised.

For materials, distinguish supplying a recipe, resolving an interaction,
producing a map and consuming it. The proposed command
`splat module explain materia --at ADDRESS` should show the source IDs, applicable and rejected rules,
effective properties with units, and any unsupported channels or fallback.
A headless check can verify buoyancy without asserting that a body moved.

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

Each module can register a source, environmental inputs, interaction rules
or a consumer of material properties. A source can be as simple as a constant.
Only request textures where they convey spatial detail.

| Module | Owns | Example contribution or use |
| --- | --- | --- |
| Cosmos | Periodic web, voids, walls, filaments, clusters and galaxies | Birth environment and constraints on elemental abundance |
| Nebulae | Diffuse matter, dust and stellar nurseries | Grain mixtures, spatial density and scattering |
| Astra | Stellar populations, evolution and radiation | Emission spectra, disk inventory and irradiance at a site |
| Orbis | Planetary inventory, geology, terrain and local conditions | Bedrock strata, regolith, exposure and gravity |
| Atmos | Gas columns, layers, fronts, clouds and precipitation | Pressure, temperature, suspended particles and deposition |
| Hydros | Liquids, ice, phases, shorelines and waves | Liquid composition, density, films and foam |
| Lithos | Fracture, wear, debris, deposits and stone footprints | Mineral fabric, fresh breaks, pore space and grain beds |
| Plantae | Growth, branching, organs and decomposable forms | Bark, leaf veins, cuticles, petals and litter recipes |
| Botanist | Establishment, competition, shade and communities | Distribution of litter, thatch and exposed substrate |
| Structures | Authored scenes and optional construction generators | Named glass, metal, paint, procedural patterns and imported maps |
| Events | Time-dependent occurrences and consequences | A dated deposit, scorch mark or break exposing a lower layer |
| Sonus | Sound sources, propagation and listening conditions | Contact response, absorption and the audible effect of a wet surface |
| Materia | Composition, compatibility and effective properties at a footprint | Resolve coverage, layer order, wetting and buoyancy with an explanation |

The observable universe is the widest query scale. A local request can
start at any resolved frame. Trace formation evidence where available
without forcing a galaxy simulation to inspect a rock. Use local conditions
within each body. A single planet label cannot select all of its habitats.

## Materia and material origins

**Proposed contract.** Materia replaces the working name *Materials* in this
plan. Keep the [Materials study](https://github.com/splativerse/studies/tree/aa54ea8/materials)
as a reference for deriving aligned maps from specimens and ground surveys.
Preserve registered IDs and saved references when changing display names.

### What a provider supplies

- **Origin.** Record the owning module, stable material ID, revision, seed
  lineage or asset digest and the local frame. Allow constant properties,
  measured data, authored image sets, imported libraries, procedural recipes
  and combinations of these. Resolve assets through the trusted host.
- **Properties.** Declare units, applicable conditions and available evidence
  for each value. Density, porosity, friction, thermal response and acoustic
  absorption can be queried without generating an image. A colour map alone
  supplies no evidence about mass.
- **Appearance.** Offer supported physically based rendering (PBR) channels
  such as base colour, roughness, metalness, normal, height and occlusion.
  Record colour space, channel conventions, coordinates, physical scale and
  orientation so the maps stay aligned. Preserve explicit optical properties
  such as refraction, dispersion, transmission and emission.
- **Interactions.** Any provider can register a rule with required
  observations, validity ranges, affected properties and a revision.
  Match rules by properties such as porosity and liquid phase so a new
  material can participate without editing Materia. A source can allow
  specific environmental changes or lock its authored finish. Keep the
  original definition available in either case.

Structures can supply Ray's diffuse, metal and glass definitions, inherited
patterns or a mesh's own library even in a profile with no world generators.
For example, keep a locked glass lens unchanged while allowing dust on its
metal frame. Test the same asset standalone and attached to a planet.

### Resolving a request

1. Resolve the object or surface, footprint, frame and epoch. Gather the
   selected sources and local conditions. Use exposed substrate as an input
   to placement, then resolve the cover added by accepted occupants. Avoid
   feeding the resulting litter back into the same placement decision.
2. Distinguish adjacent patches, stacked layers and changes to a property.
   A stone can displace soil at the surface, lichen can cover part of the
   stone and rain can wet both. Preserve what lies beneath. Combine competing
   area fractions only within the same layer.
3. Apply declared dependencies and precedence. Report ambiguous exclusive
   rules or cycles independent of registration order. Record skipped rules
   and missing evidence. A missing moisture observation cannot prove dryness.
   If Materia is disabled, expose the original sources and mark enrichment
   unavailable. A required unresolved interaction must remain visible.
4. Return effective properties and their provenance. An adapter requests
   only the representations a consumer supports. Keep recipes and resource
   references in the graph. Generate tiles or maps on demand and allow
   eviction. Key cached maps by source and rule revisions, relevant input
   values, frame, footprint and sampling resolution. Reproduce the same
   observation from pinned inputs after restart.

### Ice boulder check

Use two controlled liquid states, each at appropriate temperature and
pressure. Lithos supplies a compact water-ice boulder with known mass and
displacement at full immersion. Given local conditions from Atmos, Hydros
supplies the fluid state and density. Orbis supplies local gravity. Start
with pinned inputs and repeat with live providers when the corresponding
observations are available.

For a freely floating body in still liquid under nonzero gravity, compare
mass with the mass of liquid displaced at full immersion. Ignore surface
tension and air buoyancy in this check. The maximum buoyant force is
`fluid density × displaced volume × gravity`. For a rigid sealed body the
ratio of bulk density to fluid density gives the fraction submerged at
equilibrium when that ratio is below one.

| Input | Expected headless result |
| --- | --- |
| Compact water ice in fresh water near freezing | Floats with most of its volume immersed |
| Compact water ice in liquid methane | Sinks when released without support |
| Equal bulk and fluid density | Neutral buoyancy when submerged |
| Unknown fluid density or unknown flooding of open pores | Report the missing evidence and withhold an unsupported prediction |

Use effective displaced volume for sealed cavities and flooded pores.
Check a hollow Structures vessel with the same rule. A heavy hull material
alone cannot predict whether the vessel floats. Predict bottom support only
when depth, terrain and contact evidence justify it. A generated world can
start in a supported state without simulating the preceding fall.

Ray's [existing buoyancy path](https://github.com/splativerse/ray/blob/6f5abefc/src/apps/ray/fall.cpp#L404-L428)
uses mass, submerged hull volume and fluid density. Compare the direction
of initial acceleration from rest at full immersion and the settled waterline
of the floating case using the same hull and inputs. Leave drag, torque,
contacts and time integration to Ray. Keep this dynamic check separate from
the graph prediction.

## Porting a study

First check whether the ordinary product already supplies the capability.
Compare behaviour even when commit IDs differ. Split the useful pieces by
owner. A route becomes an installed program, analysis a registered tool,
world rules a provider and reusable rendering work a Ray change. Apply
the steps below to generator work. Keep a useful comparison as a test.
Once a clean main build passes without the experimental path, switch the
callers and retire duplicate wiring. Record the replacement and the last
reproducible comparison. Keep independent work and original evidence.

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
| Materia | Dry and wet stone, a locked authored finish and an ice boulder in two liquids | Source identity, layer coverage, aligned maps, interaction evidence and independent physical predictions |
| Atmos | A cold front and a pressure-limited gas deck | Spatial extent, activation at saturation, layer phase, shadow position and repeatability over time |

For example, record one flower's parameters, parent ID, height, stem tip
and visible coverage at each camera hold. A passing silhouette comparison
cannot cover a missing growth control. A matching plant count cannot cover
a change in which roots survived.

<a id="one-patch-three-independent-providers"></a>

## One patch, four independent providers

### Inspect the Rust pilot

From the application checkout, use the [sibling checkouts](../../programs/README.md#try-the-consolidated-build)
and the Ray CPU terrain probe. Each generator has its own
Rust crate and tests. A private adapter links the four into the sampler.
The profile selects which observations to register. Both the build option
and the selectors are opt-in.

```sh
(
  cd ../modules
  python3 build.py --latentverse ../latentverse --with-life --with-patch
  cargo build --release --locked -p scene-attach --target-dir target
  python3 patch/review.py --splat ../splativerse/splat --terrain ../ray/build/wind_fetch
)
```

Append `--json` to the last command to read the full sample. An isolated
profile pins the marker world, disables Materia and verifies exact replay
after rollback. The sample centre is four metres east of the survey marker
on 5158/p3. The observations describe a one-metre square with a 0.5 m
survey radius. Inspect the input resolutions before interpreting the
fine detail. The soil model estimates seasonal moisture across a region.

| Observation | First result and interpretation |
| --- | --- |
| `lithos.fragments` | One 17.4 mm stone. The same 24 decisions were recovered in a build without Life. |
| `plantae.flower-height` | A 0.449 m flower and a 0.325 m grass tuft were possible under these conditions. The wet study control reached 1.385 m and 0.993 m respectively. |
| `botanist.established` | One flower and one tuft passed. Flower `5587872293754469063` drew 0.098 against an establishment probability of 0.116 and cleared the reserved bases. |
| `materia.ground-roughness` | The non-ice ground recipe changed from 0.94 to 0.9134. Removing it left every other observation unchanged. |

The Rust tests include a separate locked-finish check for the marker's
ochre and chalk and a compact ice sphere in two prescribed liquid states.
It floats 91.7% submerged in the water fixture and sinks in the methane
fixture. The pilot uses a reference granite and two meadow forms. It
does not establish species or rock identity for this planet. Neighbour
ownership, canopy shade, material layers, glass and metal, live fluid
inputs and streamed viewer comparisons are still open.

### Trace the pilot into Ray

Use the same modules checkout and the preparation commands above.
From the modules directory, export the verified sample into a fresh
directory and inspect its named objects.

```sh
review=$(mktemp -d)
python3 patch/review.py --splat ../splativerse/splat --terrain ../ray/build/wind_fetch --json > "$review/sample.json"
cargo run --locked -p patch --example scene -- "$review/scenes" < "$review/sample.json"
../ray/build/scenecheck "$review/scenes/patch.scene" --dump
../ray/build/ray --view --scene "$review/scenes/patch.scene"
```

The first check reproduced three admitted identities and all 29 refusals.
Candidate `12204295040070548706` drew 0.588 against probability 0.120
and received no geometry. The scene loader accepted 1,866 flower triangles,
1,152 grass triangles and 440 stone triangles. The isolated scene uses a
flat plane and illustrative static meshes. The live planet still uses its
existing surface renderer.

At 800 × 600, removing the instances changed 4,879 pixels by more than
eight levels in at least one 8-bit RGB channel. Changing only the requested
ground roughness changed ten pixels by that criterion. Repeating the same
scene changed eleven. This comparison cannot demonstrate visible wetting
on Ray's [diffuse noise finish](https://github.com/splativerse/ray/blob/6f5abefc/docs/materials.md).
Vulkan validation also reported presentation semaphore reuse in the control
scene and the patch. Keep presentation reliability and material response
as separate follow-ups.

### Full patch acceptance

Find a [test site](#choosing-a-test-world) with exposed mineral, usable
soil and flowering ground cover. Start with one square metre and its
surrounding contacts. Hold the terrain revision, placement budgets and
lighting fixed for the first comparison. Use the ordinary Structures adapter
to add a small authored object with glass and metal as a control.

1. Lithos supplies stone positions, sizes, burial and occupied areas.
   Saturated ground can reject fine candidates before allocating geometry.
2. Plantae supplies growth envelopes for a tuft and a flower. Botanist uses
   those observations, moisture and free ground to place related clumps.
   Protect bases across layers, allow suitable understory in shade and
   preserve established IDs as density rises.
3. Materia resolves exposed mineral, soil, litter and moisture. Compare
   a dry and a wet sample at the same footprint. Trace a surface change
   back to its rule and confirm the locked finish survives. Disable Materia
   and verify that source materials, object IDs and placements survive.
4. Substitute or disable each provider in a copied profile. Check missing
   dependencies, a sterile site and frozen ground. Reverse request order
   across a page seam. Explain one admitted shoot and one refusal. Compare
   with a full enumeration of the square metre.
5. Compare source materials alone, the enriched surface alone and the
   complete patch. Inspect direct and grazing light. Check alignment at a
   page edge and repeat after eviction and restart. Record unsupported
   channels, texture memory and frame costs separately from placement.

### Follow a blade to the horizon

Trace the same contribution as detail changes. A near blade can show veins
and a waxy surface. Grouped splats retain coverage, colour and directional
response. At larger footprints the unresolved share contributes to the
terrain material and eventually regional reflectance. Keep plant identity
and placement independent of the camera.

Widen the check to a rolling prairie and a forest opening. Fly out and
return at two display resolutions. Compare projected cover, shadow and
brightness on both sides of each transition. Verify that resolved objects
and their surface contribution never count the same cover or shadow twice.
Preserve truly bare ground. Use the [existing surface comparison](milestone-7.md#continuous-surface-materials-and-object-to-material-decomposition)
as the baseline before changing renderer defaults.

## When code can leave

Start the retirement record when introducing a replacement. Record the old
entry point, supported callers, new owner, last compatible revision, cutover
test and recovery route. At each promotion, switch callers and remove the
redundant implementation, switches, build targets and stale instructions.
Keep regression inputs and expected results. Run the affected route from a
clean build without the retired path. A successful comparison with both
implementations present can hide an accidental fallback.

Use a pinned build for historical reproduction. Keep a compatibility path
in production only for a supported consumer or saved format. Exercise that
case explicitly. Preserve independent experiments, reference assets, saved
data and unmerged work.

| Candidate | Action and proof |
| --- | --- |
| Hardcoded provider choices in `runtime/profiles.py` and launcher wiring | Extract trusted resolution into the host registry. Verify scene, catalogue, region and omitted-provider configurations, including rejection of untrusted paths. |
| Repeated placement and geometry rules across Life, Bodies and study adapters | Assign one production owner per decision. Compare Rust with the reference on seam cases, identity, replay and cost. Record deliberate generation changes and a recovery path for historical runs. |
| Duplicated material mixing rules and hardcoded terrain channels | Retire a path only after replaying legacy surface grids, native Ray materials and imported scenes with enrichment disabled. Verify equivalent coverage, physical inputs and cost with the replacement enabled. |
| Prairie-only build wiring, shape overrides and private environment switches | Find a prairie through the selected community provider. Revisit it through the ordinary launcher with pinned inputs. Keep the historical experiment and its manifests for comparison. |
| Fixed renderer assumptions about repeated meshes and trial LOD switches | Compare per-asset eligibility with cheap exact geometry. Keep light ownership, occlusion and the attached-scene return route stable before removing a heuristic. |
| Temporary tracing, duplicate launch scripts and generated outputs | Separate diagnostics from runtime, check callers and prove clean regeneration. Archive unique recordings and keep unmerged trees intact. |

Do not discard working C++ systems by language or age. Keep the existing
graph runtime, observer controls, Vulkan renderer, frame math and fast terrain
sampling unless a measured replacement warrants changing them. Defer a general curved primitive,
camera focus and Animalia. Human-scale motion can advance while the seeded
geological snapshot stays fixed.
