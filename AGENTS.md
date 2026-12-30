# Working on the application

Start with [the roadmap](docs/reference/integration-roadmap.md) and the
[programming guide](programs/README.md). Keep this checkout responsible for
the launcher, module selection, trusted resources and application programs.
One repository can supply multiple independently selected modules.

- Alternate one focused change with a [shared main review](docs/reference/milestone-6.md#shared-main-checkpoint).
  Record sibling revisions and compare with the previous control. Recheck
  affected routes after any fix. Preserve the independent final routes.
  Use `tests/provider_survey.py` with two separate Bodies builds.
  Repeat with `--probe ../ray/build/wind_fetch` for scene and body
  coordinates at two epochs. This also substitutes a test shoreline.
  Keep dry land with zero cover distinct from an inundated site.
  Compare the provider with the terminal using `tests/column_delivery.py`
  and check both orbit recordings with `./splat journey envelope`.
  Run `python3 tests/envelope_exposure.py OUTPUT` on the full recording
  on both [334/p3 and ringed 1224/p5](programs/README.md#inspect-a-gas-envelope).
  The individual holds can pass even if the clock change flashes. Keep
  omitted, unselected and sterile distinct. For the [paired landings](programs/README.md#check-a-flower-and-a-nearby-gap),
  compare the worker census to the accepted page and submitted detail
  with `tests/stand_field/compare.py`. Build `wind_fetch` beside Ray for
  the coastal survey. Check light and occlusion on film.
- Use the [M7 proposal](docs/reference/milestone-7.md) for atmosphere
  and local sound comparisons. Record actual framebuffer sizes and
  inspect moving transitions alongside settled views. Verify wind from
  the audio signal separately from silent video.
- Follow [Milestone 6](docs/reference/milestone-6.md) for new surface
  work. Use the ordinary launcher at arbitrary locations. Never add a
  journey-only generation path or a fixed demonstration region. Verify
  provider and renderer eviction independently before claiming regeneration.
- For landscape reports run `python3 tests/landscape.py` with the terrain
  probe installed. Check the geometric shadow against the primary bearing,
  retain unknown substrate evidence and verify the original sample on rewind.
  Preserve native elevations on ridge flights. For shadow comparisons
  [separate grouped crowns from ground](programs/README.md#measure-distant-shadows)
  and record whether the casting pages are still present. Use
  [the return after eviction](programs/README.md#follow-a-casting-page-after-eviction)
  to compare visible pages with the installed light map at each hold.
  Check the recorded frames around the replacement for a brightness jump.
  Compare the sheltered and open liquid sites. Pair every directional
  distance with its edge flag before interpreting it as a shore.
  Run `python3 tests/regolith.py` for the paired relief check and
  `python3 tests/uncertainty.py` for the sampler, terminal and HTML
  comparison. Both need `wind_fetch` beside Ray. Preserve zero, unknown
  and inapplicable readings when substituting a provider. Keep
  experimental support separate from live placement and replay.
- Use `./splat journey regions` and `--seed 5158` to compare two generated
  coasts. Use `--walk-regions` for two crossings on foot. Confirm the
  same accepted ID, measurements and digest after independent page
  release, renderer retirement and restart.
  For a change to landing priority, compare the [first approach](programs/README.md#when-does-the-ground-come-into-focus)
  on 8946/p3, including the second before the stop. Match the page digest
  and check the movie independently of the residency flags.
  Check an occupied point with `./splat journey revisit --seed 5158
  --landing 22.7011208 -151.4149915`. Confirm the nearest record
  through both landings and restart. To inspect a mixed stand at a region
  edge use `./splat journey revisit --walk-regions --seed 5158 --landing
  22.6955622 -151.4135693`. Compare the nearest shoot across the edge and
  the flower and block IDs in both reports. Keep the single-region HUD
  result separate from the explicit search. Check `./splat journey sterile`
  independently. Provider candidates may exceed the accepted set.
  For changes near cube corners run `./splat journey revisit --walk-regions
  --seed 17305 --landing 35.2643357 45.0000031`. Check all three regions
  and compare the third face's tuft before and after crossing.
  For restart lighting set `RAY_LOG_FRAMES=1` and run
  `python3 tests/return_light.py OUTPUT --require-wind` on this trip.
  Match the first visible submission to the saved wind phase. The restored
  observer event only echoes the checkpoint. For the original daylight
  control add `--max-change 10`. Measure other wind phases and sites first.
  Older recordings can omit `--require-wind`.
  Use `python3 -m runtime.region_metrics` to match camera logs from one
  process to its frame timings. Prefer that session's structured events
  (`orbit.jsonl`). See `tests/region_metrics.py`. Inspect the
  film and `python3 -m runtime.coast_compare --journey PATH`. Use
  `coast-cycle` for night and clock reversal and `fragments` for rock
  and frozen controls. Never supply special placement flags.

- For region retention, repeat the [rotated walk](programs/README.md#inspect-neighbours-across-a-boundary).
  Confirm two required pages and two searched on **both** sides even
  after late prefetches. A correct nearest ID alone can hide an eviction.
  For slope material changes run both forms of `tests/loose_survey.py`,
  including `--inventory`. For a nonuniform survey run
  [the finite deposit check](tests/terrain_guide/README.md#check-an-initial-mass-distribution)
  and `python3 tests/deposit_report.py`. Keep declared stock separate from projected cover.
  For guide work follow the [dual GPU comparison](tests/terrain_guide/README.md#replay-across-two-cube-faces).
  Follow with the [bank comparison](tests/terrain_guide/README.md#check-banks-and-blocks)
  on the saved GPU outputs. Keep regional proposals separate from live blocks.
  For mineral source changes run the [100-page survey](tests/block_field/README.md)
  against the woodland recording. Verify both the occupied and empty
  disk. Compare the three delivery modes and their diameter distributions.
  A matched outlet alone does not prove basin membership.
  When changing learned drainage estimates, [check exits and rims](tests/terrain_guide/README.md#check-an-exit-and-its-rim).
  Separate estimated depths from results proven by measured cells.

  Before fitting transfer rates run the [bearing and mass checks](tests/terrain_guide/README.md#turn-the-slope-before-fitting-a-solver).
  Report sensitivity to boundary placement and pass count separately.
  Use `tests/loose_survey.py --crossings` to check two closed disks.
  Compare every square against the independent survey_flux.py calculation.
  Run the [partition check](tests/terrain_guide/README.md#repeat-a-survey-in-tiles)
  before using repeated transfers as training targets. Compare individual
  cells as well as total mass. Closed tiles can pass the total alone.
  Recheck sampler substitution with tests/physical_contracts.py whenever
  a shoreline-dependent field or its support changes.

- The session dispatcher lives in Navigator. Put reusable sequences in
  programs/*.splat. Launcher utilities belong in runtime/. Trusted Python operations are
  registered in diagnostics/runner.py. Files in programs/ cannot register
  code. Run python3 tests/diagnostics.py and python3 tests/wind_fetch.py.
  For the integration check, build Ray's wind_fetch target and record
  ./splat journey --program wind-study. Compare the saved camera and
  terrain checksum, then reproduce one HTML report using Ray's fetch.py.
- For generated startup changes run `python3 tests/startup.py` and
  `./splat journey home` with the optional Life build in the programming
  guide. Inspect the first and refined frames alongside the camera and
  contact samples. A valid pose can precede resident ground tiles.
- For coastal placement use `./splat journey coast`. Inspect the turn,
  walk and stop alongside the region receipt and restored observer. Keep
  synthetic input confined to the journey's private display.
  Use `python3 -m runtime.coast_compare` to compare the two established
  sites and sterile control. For the combined check run
  `./splat journey coast-orbit` and inspect the globe cuts and landing.
- For surface clock changes run `./splat journey coast-clock` and compare
  the forward and reverse light directions, sky, finite bodies and frame
  numbers. Keep the original camera and placement through pause and restart.
  Use `RAY_LOG_FRAMES=1` and `python3 -m runtime.clock_metrics PATH`
  to compare renderer timings. Keep presentation measurements separate.
  Use `./splat journey coast-input` for mouse and key response, and
  `./splat journey frame-step` for paused attachment changes and restart.
  Compare the observer in the selected frame, including orientation.
  Use `./splat journey flight-input` for focus rotation during key input
  and braking. Keep the live clock independent of operator input.
- Run `./splat journey woodland` after changing canopy reach, mixed
  placement, bare cover or terrain joins. Review the unvisited approach
  and return, the sparse hillside, the island and the two walking sites.
  Check accepted `groups` on the ground and survey failures in flight.
  A placement count alone cannot establish visual continuity.
  For instant exposure changes run `python3 tests/woodland_light.py
  OUTPUT --max-overshoot 50` on the journey directory. Review the first
  daylight frame separately from subsequent terrain refinement.
- For optional mesh grouping run `python3 tests/surface_regions.py`
  and the [flowering revisit](programs/README.md#revisit-a-surface-entity-through-orbit).
  Compare prepared group counts separately from visible instances. For
  learned relief use the [held-out controls](tests/terrain_guide/README.md).
  Record the sample pitch and physical support before comparing terrain.
  For learned solvers compare an equally short untrained calculation
  and a finer reference. For grazing light hold out whole worlds and
  count false blocks and false clear bearings separately.
- For mineral and ice controls use `./splat journey fragments`. Verify
  the no-Life build, lamp observations, grain footprint at 180 mm and
  detail during ascent. Use `./splat review MOVIE --verify` on Ray or
  Navigator clips with a matching sidecar. Check the radius against the
  graph and the camera on 10/p13, then compare the fragment digest before
  and after orbit. For older saves keep the same scene directory and
  confirm the original radius and scene revision on restore. Run
  `python3 tests/shadow_range.py --leg ice --output DIR` to compare
  contrast at matched ground scales. Inspect the 240 m and 600 m frames
  separately from the 100 m and 400 m comparison.
- For slope changes check the solid, liquid, unknown and unsupported
  cases in Bodies. Run `tests/regolith.py` with the Life build and verify
  that a full `tool site-report` preserves the original observation.
  Run `python3 tests/fragment_area.py` for dry terrain, ice, partial seas
  and unresolved material. Keep placement counts separate from area.
  Run `python3 tests/loose_survey.py` for a declared layer. Check partial
  coverage, zero versus unknown stock and the same site without Life.
  Keep these assumed values separate from generated surface evidence.
  For offline controls follow [the formation](tests/formation/README.md)
  and [volume](tests/volume_study/README.md) studies. Keep external inputs,
  weights, generated scenes and recordings outside the checkout.
- For boulder distribution use [the block survey](tests/block_field/README.md)
  with a `woodland` journey and check `fragments` on dry and frozen hosts.
  Compare near pairs at equal population and report empty searches only
  when Ray covered the full radius without omitting groups.

- For atmospheric references compare `site BODY column` with the
  independent provider samples in `./splat journey envelope`. Keep
  unknown bounds distinct from zero and groundless hosts orbit-only.
  Run `python3 tests/seasonal_ice.py` for the latitude survey without
  state edits. Run `python3 tests/epoch_ice.py` for the separate
  orbital replay. Keep the original annual trial independent of time. Check
  rejected parcels, water conservation and unknown optical depth.
  Run `python3 tests/regional_ice.py` for all 19 latitudes, independent
  point checks, rewind, restart and the supplied dry parcel. Preserve the
  probe direction and clock when changing how Navigator requests the field.
  Run `python3 tests/season_step.py` for the seasonal boundary. Match
  the fixed camera and body-relative probe separately. Compare the mask,
  wind, light and unsupported equatorial point on rewind and pressure undo.
  Use `python3 tests/season_play.py` for the corresponding live flight.
  Check both directions at fractional epochs. Match the submitted mask,
  wind, light and camera to each published tick, then pause and compare
  the resolved scene. Preserve the distinction between zero and unavailable.
  Compare fresh processes with and without SPLATIVERSE_ICE_CACHE=off.
  For regional optics, use `python3 tests/region_flight.py` with matching
  sampler, Looks, Navigator and Ray. Inspect the polar and sunward views
  for contour steps and spokes, even when local depth and shadows pass.
  Check a selected source latitude with `python3 tests/zonal_ice.py`.
  Use `python3 tests/zonal_flight.py` for paired orbital movies. Compare
  the loaded sheet and local probe at both times and after rewind.
  Compare the paired one-second boundary captures after 100 orbits.
  Confirm fixed wind advance even as the ice centroid changes.
  Run `python3 tests/ice_lift.py` for the controlled ascents on both
  hosts. Use `--controls FILE` to retain the unknown, derived and stated
  observations. Compare the nine levels and both inventories at equal
  mass before changing the carrier. Use `--mixtures FILE` for the four
  generated exponents. Run `./splat journey carrier --output DIR` and
  `python3 tests/ice_carrier.py DIR` for the equal-input replay. Keep
  the pressure reference and gas provenance in the comparison.
  Verify the observer before and after
  column inspection in the deck journey. For added optical layers run `./splat journey layers`. Match
  the source mask, applied phase and movie frame timings on both hosts.
  Preserve the transparent control, rewind and absent inputs.
  Run `./splat journey shear` for independent drift. Compare absent,
  stationary and westward upper winds. Match both phases, sample the
  original mask at both longitudes and verify the shadow after rewind.
  Run `./splat journey flow` against shear at matched times and poses.
  Check coarse depth agreement, evolving outline, shadows, rewind and
  per-frame GPU timing. Use `./splat journey haze` for clear, absorbing,
  scattering and combined layers. Serialize each live scene edit.
  For ascent, run `./splat journey slip` and `python3 tests/ice_slip.py`.
  Check the two radii against the full year's profiles, the phase across
  an orbital boundary and the refusal of competing wind inputs.
  Run `./splat journey particles` for the mass-conserving comparison.
  Check equal supply, masks and exposure alongside radius and depth.
  Run `./splat journey deck` for the finite band. Compare the recorded
  boundary crossings and the fixed-exposure shadow against directional
  `site BODY column LAT LON` probes on both worlds. Preserve the thin
  layer when only one pressure sample carries ice.
  Check optional transport with `./splat journey deck --wind-source ascent`
  and `python3 tests/ascent_wind.py --output wind-replay`. Verify that
  changing seasons preserves the inferred angular rate and that stating
  the same speed reproduces the map, phase and probe.
  Run `python3 tests/deck_profile.py DECK_DIRECTORY` against the actual
  descent. Check both the inferred pressure integrals and Ray's loaded
  fractions. A successful fallback can otherwise hide a missed profile.
  Use `tests/deck_contrast.py --profile UNIFORM PROFILED` with the same
  provider build and camera path when comparing the two representations.
  For a change to the detail tile, use `python3 tests/deck_contrast.py
  BASELINE CANDIDATE` on two complete deck journeys. Compare vertical
  and horizontal contrast and inspect the overhead detail and motion.
  For shader changes with identical source maps, also run
  `python3 tests/deck_openings.py BASELINE CANDIDATE`. Check the full
  shadow and the centre probe. For matching maps, compare the upper
  underside patch with `python3 tests/deck_columns.py BASELINE CANDIDATE`
  and repeat with `--film`. Inspect the opening and retained texture before
  treating lower contrast as a gain. Check peak alignment and shift
  for tilted bars. On single-phase decks compare the recorded underside
  with `python3 tests/deck_source.py DECK_DIRECTORY` using the same provider
  sources. Check the light probes separately from the image correlation.
  For local cloud bounds, pair the ordinary deck with
  `./splat journey deck --taper 0.5`. Add `--taper` to the openings, columns
  and contrast comparisons. Verify local frame counts and use the source
  check on each recording without curvature. Repeat the previous build on
  the same desktop before attributing a GPU timing change to a shader.
  A diagnostic run after a failed shadow
  check cannot count toward acceptance. Replay `./splat journey flow`
  to check motion and rewind before changing the next input.
- For site changes compare the point and footprint examples in the
  programming guide. Keep the filter independent of footprint radius.
  Check identity, epoch and field status before comparing values.
- Test landings against grounded collision support. Keep filtered survey
  height separate. Compare wave samples at the same point and clock,
  and distinguish a calm measurement from a missing or frozen surface.
- For buoyancy changes use `./splat journey flotation`. Separate the
  reference material from the surface phase. Check displaced mass in
  calm water and compare the hull clock to the applied preview frame.
- Keep the programming guide current with changes to scripts, tools,
  camera controls and report formats. Document both manual and programmed
  use, errors and output paths. Distinguish proposals from working commands.
- Check a profile change with ./splat graph --resolve cornell and
  python3 tests/profiles.py. Use python3 tests/session.py for session changes.
  See README.md for the sibling builds and environment overrides.
- For startup, run `python3 tests/startup.py` and record
  `./splat journey startup --generation-delay 3`. Compare prompt,
  Navigator, camera and framebuffer timings separately. Use `--cold`
  for an isolated empty cache. Keep the user's existing caches intact.
- For observer changes, run `python3 tests/observer.py` and record
  `./splat journey recovery`. Compare the saved sample with Ray after
  restart. Keep failed loads from replacing the save. For interactive
  input use `./splat journey prompt` with the private terminal and display.
- For a change to nearby search or travel, use `./splat journey expedition`.
  Review Navigator and Ray recordings together. Choose hosts by properties,
  keep preview samples separate from graph entities and check camera stability
  before committing travel.
- For region or overlay changes run `./splat journey atlas`. Check both
  projections, the centre cell, exported report and composed HUD pixels.
  A configured probe path alone does not establish survey capabilities.
- For surface changes run `./splat journey shoreline`. Compare reference
  properties, the inspected point, the actual survey, the probe offset and
  the session clock. Preserve the distinction between an unknown coast in
  the provider and approximate rendered geography. Test explicit calm,
  missing material data and frozen water in `python3 tests/wind_fetch.py`.
- Treat light playback as a preview. Check all loaded slots together. Pair each sample
  with its applied frame and require full resolution on pause.
- Exercise optional providers with `python3 tests/physical_contracts.py`.
  Keep standalone queries and the replacement survey independent of Ray.
- Run `./splat journey attachment` for reference frame changes. Check
  the light on each moving frame and compare attached and detached poses
  at the same epoch. Watch the recording through the pause for a lens
  or exposure jump. Check the save after restarting.
- For terrain and scatter shadows run `python3 tests/shadow_range.py
  --output output/shadows` with a fresh folder. Compare the same
  `--leg stand` with `RAY_LOCAL_SHADE_ONLY=1` and separately with
  `RAY_SHADE_BUDGET_MIB=1024`. Check the startup decision in the JSONL
  event stream and verify live pages in the inner grid. Run
  `python3 tests/film_timing.py` for a delayed final frame. Keep the natural ridge
  at the generated height and check both survey visibility and the
  rendered return. Preserve standalone Cornell and the fragments journey.
- For the visible crown transition, add `--leg crowns` to the shadow
  check in a separate output folder. Compare both directions at fixed
  exposure, including the pauses. Match brightness changes against
  `mapped 1` in `crowns.log`. Camera and timing checks alone cannot
  establish that a forest retained its appearance.
- For epoch changes use `./splat journey epoch`. Compare graph offsets
  with the actual primary direction, verify restart, and keep explicit
  zero distinct from authored light and local animation time. For a crossing,
  use `./splat journey expedition --epoch=-12345.125`. Inspect the scope
  before using Up in a virtual display.
- For clear gas changes run `./splat journey atmosphere`. Hold the camera
  fixed and compare the independent column integral with direct transmission
  and the saved pixels. Keep missing absorption distinct from stated zero.
- For distant maps run `./splat journey envelope` and compare the loaded
  digest, radius and pose with the compiled record. For orbital populations
  use `./splat journey debris`. Keep the representative's weight out of
  the sphere radius. Check an engine without the optional forms too.
- For two lights run `./splat journey binary`. Keep the graph, epoch,
  camera, terrain probe and exposure identical across the pair. Check
  the scene difference and the captured night side. Treat shadow mode
  as an input, and test an actual blocker separately in Ray.
- For thermal changes run `./splat journey thermal`. Keep the shader
  build fixed while recording. Compare applied flux, spectral bands and
  both visible frames at the same exposure. Compare the infrared image
  with its own centre ray. The survey samples the site under the camera.
  Check both points at the same explicit epoch and export the selected
  beam site. Retain the first frames in video.
- For a release check, run ./splat journey reference. Inspect both mirror
  spheres and compare GPU timings at the same size before reviewing the
  saved-system views. Use the generated journeys alongside these controls.
- For generated system changes, run `python3 tests/discovery.py` and
  `./splat journey discovery`. Try a fresh contrast with `--seeds A B`.
  Keep missing pressure distinct from zero. Compare body IDs within
  the saved reality and verify scene revisions across temporary roots.
  Compare provider heights before render scaling and local detail.
  See the programming guide for the limitations of dry maps and wet terrain.
- Keep live session poses independent of Follow, saved rendered views and
  crossing stops. Verify the profile and reality on each side of a restart.
- For motion, use ./splat 190 --terminal --run explorer --exit-after on a
  visible display. Review a short interval of the MP4 with ./splat review
  and the matching JSONL. Compare source time, pose, lens and active mapping.
  The example covers a local descent. For the integrated trip use
  `./splat journey exploration`. Review the two session logs, the camera
  clips spanning the restart, the Navigator recording, passenger captures
  and the survey report. See docs/tutorials/meadow-to-moon.md. Check
  the launcher against clean sibling builds before updating the work tree.
- Run ./splat journey standpoint for a recorded Navigator visit. Read checks.jsonl,
  then compare the two movies and their separate timelines. Keep test input
  on the virtual display. Never inject it into a user desktop.
- Use `./splat journey contexts` to check the manual p12 to p4 browsing
  steps in docs/tutorials/inspect-a-planet.md. Keep the written expected
  result and the independent camera check in sync.
- For scene changes use `./splat journey --program switches --cold` on a
  Linux host with KWin and Xwayland. Compare the continuous display movie,
  timed session log and Ray clips. Preserve the operator's caches. To
  isolate Ray's cache, follow the [reopen procedure](programs/README.md#record-scene-changes)
  with an empty driver directory. Separate command readiness from presentation.
- Use `./splat journey controls` for the interactive terminal, Ray
  pointer and palette, and independent picks in Navigator. Compare
  checks.jsonl with the display, Navigator and Ray recordings.
- Keep generated outputs outside version control. For architecture changes,
  update the relevant decision or reference, include a diagram where it
  clarifies ownership, and run scripts/doc lint from docs/.
