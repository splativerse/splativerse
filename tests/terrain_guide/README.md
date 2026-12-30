# Compare regional height guides

[Decision and illustrated results](../../docs/reference/milestone-6.md#what-the-first-guide-preserved)
· [Open work](https://github.com/splativerse/bodies/issues/11)

This optional CPU study uses the ordinary launcher to collect reference
sites and runs the candidates offline. No learned heights enter Ray,
the generated graph or a saved world.

## Reproduce

Use sibling main checkouts, [enable Life](../../programs/README.md#discover-and-pin-a-generated-coast)
and build Ray's `wind_fetch` target. The study needs a C++17 compiler,
Python with NumPy and SciPy, and a new output directory. Run from the
application checkout.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tests/terrain_guide/run.py output/guide
```

For a different layout use `--bodies PATH` for the Bodies source tree
and `--probe PATH` for the same terrain probe used by the launcher.
The test writes a small drainage executable, sampled coordinates and
heights, model parameters, the first candidate grids and `stats.json`.
The training sampler uses up to four processes for batched CPU probes.
No GPU or external weights are required.

## Read the evidence

1. [Charts](charts.py) follows the two [survey routes](../catchments.py)
   and checks another catchment at 2.1586° N, 135° W on 5158/p3. It
   crosses two cube faces on dry land. An independent survey shifts the
   centre east and south by one 64 m step.
2. [Training sites](train_sites.py) samples 80 disjoint areas of
   `1-plates-sea0.5` away from seams and evaluation coasts. Only two
   training-pool charts include water. The first 64 train the model.
   The other 16 measure denoising at unseen locations on this terrain.
3. [The denoiser](denoiser.py) learns the difference between elevations
   and bilinear interpolation from a 128 m grid. It uses coarse derivatives,
   sample parity, a noisy 3 × 3 neighbourhood and a cosine noise schedule.
   Its 2,513 parameters predict velocity for a 16-step reverse trajectory.
   Held-out velocity MSE was 0.725 against 0.920 for a zero predictor.
   This loss measures the training task. Outlet retention is a separate test.
   At reflected boundaries the training noise draws are independent while
   the sampler reflects the noisy field.
4. [The comparison](run.py) preserves the coarse nodes, water and first
   inland ring. All other samples stay above sea level. Each draw uses the
   same initial random field for the learned and noise cases. The control
   matches the RMS change relative to interpolation before the shoreline
   limits. Reverse-order replay checks exactly the same fixed chart.
5. [Bodies drainage](route.cpp) recomputes every link. The constrained
   variant halves the change in a 3 × 3 neighbourhood of a changed link
   for up to eight rounds, then restores those neighbourhoods for up to
   four rounds. A remaining discrepancy restores the full original.
   Check `fallback` for this last resort. It was zero on all three charts.

For each chart, `sameOutlet` and `samePath` follow one original starting
cell. `dryEdges` counts paths cut short by a dry chart edge. `correct`
counts matching links in the original catchment. `rmseM` uses all eligible
dry samples. The summary averages per-draw metrics including each draw's
largest absolute change within the catchment. `retainedRms` compares
the final and proposed changes relative to the native terrain.

The `windows` section separates two tests. `maxShiftM` re-centres the
entire recipe, changing parent alignment, normalization and noise indices.
The margin test shifts by three cells on a **shared** tangent grid,
comparing 28 × 28 overlapping raw predictions before shoreline locks.
The fixed scale comes from the original chart's coarse samples. A matching
overlap here cannot guarantee independent face replay, correct drainage,
stable surface contact or equal results on another backend.

## Train a model against a physical process

Use the pilot directory above. Both destinations must be new. The
first command compiles the two Bodies checks and fits the model. The
second runs ordinary terminal surveys in temporary profiles.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tests/terrain_guide/evaluate.py output/guide output/transport
python3 tests/terrain_guide/scales.py output/scales.json
```

- [Transport](transport.py) starts with a uniform loose layer, exchanges
  material between adjacent cells and limits outgoing flux to the stock
  at the start of each step. The sides are closed. The 12 steps describe
  a numerical experiment. No calendar duration, liquid, age, density or
  atmosphere is implied. The slip threshold is rise over run.
- The model learns the height residual and net transfer from 64 entire
  charts under five scenarios. The initial height uses a fixed material
  input. Predict the transfer with the requested material, then project
  the result onto nonnegative stock with the original total volume.
  This global correction cannot establish local flux direction.
- [Evaluation](evaluate.py) measures 16 separate sites and a sixth
  combination of layer depth, slope threshold, slip and creep. Inspect
  `report.json` for errors on all 961 cells, including the 256 known
  parents. `transport.npz` shows the chart with the greatest mean absolute
  transfer. Use `--weights output/transport/predictor.npz` to reuse a fit.
  `--probe` and `--bodies` select other sibling builds.
- Each route starts with 256 values. At most five rounds query missing
  neighbours along the proposed path, up to 96 more values. Recompute
  drainage after each round. A covered corridor can still have the
  wrong spill height. `coveredWrong` counts those errors. The fixed
  starts at x and y of 10 or 20 precede routing. They share one draw per
  chart and are correlated. The full chart supplies the answer key.
- [Descent](descent.cpp) uses a separate budget of 96 total reads with
  no parents. The harness repeats the check after changing every
  unread value. It also replays the three coastal read lists with
  `wind_fetch --footprints`. Samples count requested centres. The probe
  also computes ancillary footprint points that this comparison ignores.
  A dry edge ends the chart and says nothing about the next region.
- [Scale controls](scales.py) check elevation support at 960 m before
  requesting the smallest supported 31 × 31 chart at two longitudes.
  An absent sea datum stays absent. Compare only the two interpolation
  controls on these grids. Do not train or predict a 64 m layer there.

[Measurements, figures and decision](../../docs/reference/milestone-6.md#learning-from-loose-material)

## Hold the slope fixed and vary gravity

After the two training runs, use the same sibling builds and terrain probe.

```sh
python3 tests/terrain_guide/loads.py output/guide output/transport output/loads.json
```

The [test](loads.py) reads two pairs of gravity components through ordinary
terminal landscape queries and recovers the reference magnitudes. It applies
both to identical relief on the 15 fully dry held-out charts. At each of
196 interior parent centres the four 64 m neighbours are hidden from the
estimator. The full grid supplies the slope used as the answer key.

A hypothetical block exceeds resistance when the downhill component
is greater than 0.12 times the normal component plus a stated offset.
The second trial adds 0.02 N/kg. Neither input is a measured material
property. Compare missed and extra positives. The final column of each
method's record counts remaining discrepancies after replacing the
24 closest calls per chart with their exact answers. These are simulated
extra footprint queries with no timing claim. [Results](../../docs/reference/milestone-6.md#what-changes-with-gravity)

## Turn the chart and repeat the transfer

Reuse the pilot and transport outputs. Choose a new destination.

```sh
python3 tests/terrain_guide/orientation.py output/guide output/transport output/orientation
```

[Orientation](orientation.py) runs the unseen layer for 12 steps on all
eight rotations and reflections of each held-out square. Reindexing the
64 m grid keeps the same physical cells and 128 m parents. The test
undoes each transform before comparing net transfer in metres. Positive
values mean deposition. This checks coordinate consistency on one terrain.
Independent projections and other worlds remain open.

In `report.json`, `rmsChangeM` compares the seven other orientations with
the original across all 15,376 cells. A reversal counts a cell once if the
eight estimates include both erosion and deposition exceeding 0.10 m each.
The original and eight-way mean errors use the full-grid solver as reference.
The learned transfer reversed at 968 cells. Learned heights followed by the
solver reversed at 199 and cubic interpolation followed by the solver at zero.

`grids.npz` stores the original transfer, extrema, RMS change and reversal
mask by method, chart, northward row and eastward column. The methods are
the full solver (`reference`), solver on cubic or learned heights (`cubic`,
`network`) and learned transfer (`joint`). `coords` gives chart centres in
degrees of latitude and longitude. `heightM` holds the original elevations.

## Learn a symmetric height stencil

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tests/terrain_guide/stencil.py output/guide output/stencil.json
python3 tests/terrain_guide/scales.py output/other-heights.json --stencil output/stencil.json
```

[Stencil](stencil.py) fits five coefficients by least squares on the
original 64 charts. It estimates the height halfway between two parent
points from three symmetric groups of neighbours. The same three
coefficients work across and down. Two more coefficients estimate the
height at the centre of each parent square. A one-sample linear extension
preserves planes at chart edges. Every original parent stays fixed.

Run the 12 physical redistribution steps on each reconstructed surface.
Check that turning or reflecting the grid and undoing the transform
changes net transfer by less than a nanometre on this test set. The
median timing covers reconstruction and redistribution on one chart.
The solver still uses four neighbours. This test says nothing about
arbitrary angles or different projections.

The second command freezes the fit and tests only height on the ten
coarser charts. It makes no assumptions about mobile material on other
worlds. Compare `interpolationRmseM` within each chart. Error magnitudes
vary with the physical spacing and relief.

## Withhold a world

Use the pilot's `training.npz` and a fresh output path.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tests/terrain_guide/holdout.py output/guide output/holdout.json
```

[Holdout](holdout.py) obtains two equatorial charts per body through
the launcher. Each fit uses four worlds and the fifth supplies both
test charts. Compare errors on missing heights in `hiddenRmseM`. The
interior omits four fine rows and columns on every edge. A natural
cubic spline and the earlier cubic method provide separate baselines.
The wider fit pools symmetry-related offsets in 5 × 6 and 6 × 6
patches. Every estimate keeps the original 16 × 16 parent heights.

For `boundary`, split at fine column 14 and give both halves the
shared parent column. The overlap is the number of extra parent
columns each side can see across that split. Compare the maximum
disagreement along the shared column and the error on withheld
samples up to three columns away on either side. With two extra
columns the entire fitted band must match the unsplit chart to
within 10⁻⁹ m.

The local trial trains independently on 63 dry sites and tests on 15
other dry sites. Every reconstruction and its reference pass through
the same physical transport solver for each of three layer settings.
Read `finalRmseM` for the pooled error after transport and
`transferRmseM` for the error in material movement alone. These
settings describe hypothetical loose layers on one terrain.

## Compare independently projected edges

Run from the application root with a built sibling Bodies sampler.
Supply a fresh output path. No training archive or display is needed.

```sh
python3 tests/terrain_guide/edges.py output/edges.json
```

[Edges](edges.py) fits on four worlds at a time, then compares west and
east charts with a third chart along a common meridian on the withheld
world. Compare the two 45° E trials. The edge stays fixed while both
chart centres move by half a sample. Read the difference between the two
predictions separately from their errors against the central survey.
Use `--sample PATH` to choose another sampler. To replay just the
training charts, use `--charts output/controls` after the next study.
The edge probes always come from the selected sampler.

## Check changes at preserved heights

Use the local weights from [the holdout trial](#withhold-a-world).
The capture uses the ordinary launcher with isolated settings. Choose
new directories for the three inputs and a new file for the results.

```sh
python3 tests/terrain_guide/exchange.py --capture output/points output/charts output/controls output/holdout.json output/exchange.json
```

To replay offline, omit `--capture` and choose another output filename.
[Exchange](exchange.py) keeps every second location in both directions
and fills the gaps on nine coastal surveys. At each retained interior
location compare the change in thickness with the change from the
original 16 m grid. Count opposite signs only where each magnitude
reaches 1 mm. Compare those counts with total mass error.

The hypothetical stock starts at 0.5 m on dry land and zero under water.
At most one quarter of that stock can move toward each neighbour.
The perimeter is closed. The mass check uses a uniform 1,600 kg/m³.
Ten broad control charts lack evidence for this exchange. Preserve
their unknown or unsupported results. None of these estimates drive
live terrain or placement.

## Train on the effects of relief

Run [objectives.py](objectives.py) after the regional pilot and the
[exchange comparison](#check-changes-at-preserved-heights). This uses
the same 13 interpolation coefficients for every training objective.
The natural spline has no fitted parameters.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/terrain_guide/objectives.py \
    output/guide output/points output/charts output/losses.json \
    --sites output/sixteen.npz --capture ../ray/build/wind_fetch
```

Omit `--capture` to reuse the 16 m archive and give a new output name.
The five broad controls still use the sibling Bodies sampler. Specify
`--sample PATH` to select a different executable.

- `dry` and `coast` use the same 63 dry 64 m training charts as the
  holdout trial. Score 12 transport steps on 15 withheld dry charts and
  one capped exchange on the nine coastal charts at 16 m. Compare wet
  classification, RMS error, reversals and missed changes separately.
- `broad` fits separately on four worlds, then checks elevation, grade
  and curvature on the fifth. The loss uses grid differences. Convert
  those differences to physical units at each test world's spacing.
  There is no transport assumption on these worlds.
- `matched` samples the original 80 centres again at 16 m spacing. Fit
  on the first 64, including any wet cells. Evaluate the last 16 and
  the nine coastal charts without further updates. The two tests use
  the same underlying plate terrain. They measure geographic transfer
  within that terrain.

The first three fits minimise squared error in elevation alone, then
add central differences and finally the five-point Laplacian. These
last two terms use only retained interior locations. Each term is
normalised by its error with all coefficients set to zero. The direct
fit uses height, central differences, net exchange and the inverse
hyperbolic sine of net exchange in millimetres. The last term preserves
the sign while reducing the influence of very large transfers. A
least-squares solver starts from the height fit and changes the eight
coefficients affecting cardinal neighbours. Check both endpoints
against the independent full-grid exchange calculation.

[Read the results](../../docs/reference/milestone-6.md#does-training-on-material-movement-help).

## Choose the next 64 heights

After [training on relief](#train-on-the-effects-of-relief), run these
commands in the application checkout with unused output names.

```sh
export OPENBLAS_NUM_THREADS=1
python3 tests/terrain_guide/probes.py output/sixteen.npz output/losses.json \
    output/points output/charts output/probes.json --timing output/selection.json
python3 tests/terrain_guide/probe_cost.py ../ray/build/wind_fetch \
    output/sixteen.npz output/probes.json output/single.json
python3 tests/terrain_guide/probe_cost.py ../ray/build/wind_fetch \
    output/sixteen.npz output/probes.json output/group.json --batch
```

[The selector](probes.py) keeps the height fit frozen. Each chart starts
with 256 known heights. All four plans add 64 distinct heights. A decision
uses four neighbours. Adjacent decisions can share a measurement. We
select complete sets, then count every affected decision, including
those with only some neighbours newly measured.

- Uniform measures four neighbours around each of 16 fixed centres.
- Gross ranks by the sum of predicted incoming and outgoing thickness.
- Cancellation divides this sum by absolute net change with a 1 mm floor.
- Logistic fits six coefficients and an intercept on 64 charts. Predict
  a missed active change or reversal from signed net, absolute net, total
  movement, cancellation fraction, a below-threshold flag and wetness.
  The JSON records scaling, transforms, loss and fitted coefficients.

Each plan sees only the reconstruction until it fixes all its indices.
Score the 196 retained interior points per chart against the complete
survey. A true net magnitude of at least 1 mm counts as active. An
estimate below that threshold misses an active change. A false flow
crosses the threshold at a quiet point. The report separates these
cases from reversals and the RMS error in net thickness.

[The replay](probe_cost.py) queries the 16 held-out charts. It checks
every selected index and compares each returned height with the archive
to within 10⁻⁹ m. The default run rotates method order across charts.
Batch mode combines all 16 charts and measures each method once. Both
include coordinate generation, process launches and JSON handling.
Timings end when the heights arrive. Training, final scoring and rendering
are outside that interval. The separate selection timing in probes.py
uses already reconstructed charts.

[Read the comparison](../../docs/reference/milestone-6.md#where-should-we-measure-next).

## Check an initial mass distribution

Run `python3 tests/deposit.py output/deposit` from the application checkout
using a new output path. The [six observations](../../programs/README.md#follow-a-finite-deposit)
include a clipped shoreline, a translated survey on an icy moon and a
dry mineral surface. The test uses independent spherical integration
for the starting mass. Then `survey_flux.checked_layer` divides each
recorded square’s mass by its slope area and checks the exchange against
the array calculation. Uniform inventories still use the scalar loading.
Nulls denote excluded squares. All six trials use zero friction and
cohesion. The separate inventory check covers resisted transfers.

## Check an exit and its rim

With the sibling Bodies sampler built, run the independent CPU study
from the application checkout. It needs NumPy and SciPy. No earlier
training archive is necessary.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/terrain_guide/spill.py spill.json
```

[The script](spill.py) queries 31 × 31 dry charts with open edges
and no sea level. Use `--sample PATH` for another build. It fits
`wide_fit` on 16 charts each from 55/p2, 6/p4 and 5158/p6. All
charts of each test system stay together. Revisit 1/p5.m1 and 10/p9
from the grade study, then 217/p2, 222/p3.m4 and 218/p1. After the
route trial, reserve 226/p12.m3 and 228/p7 to check the rim rule.
The seeds are separate, but all samples use dry-v1.

The full grid is the reference and supplies the requested probe values.
Each guide sees only every second row and column plus the exact centre.
Find the route whose highest cell is lowest, allowing diagonal steps.
For the lower bound, allow all missing heights to be arbitrarily low.
For the upper bound, block every missing cell. While the bounds differ,
sample a proposed exit that might improve the upper bound. In the rim
variant, when the estimate predicts no improvement, sample the boundary
of the centre component below the best known exit, lowest estimate first.
Stop when both bounds agree or 64 extra probes have been used.

Each chart records the predicted rise, both bounds and the extra probes
as zero-based indices from the southwest corner, east first. A null upper
bound means no measured path to the edge. A zero lower bound alone leaves
the possibility of a hollow. The test checks the full answer against
`bodies.spill-depth`, verifies every interval covers it, and independently
tests connectivity at and just below each claimed exact result using only
the measured cells. See the [illustrated comparison](../../docs/reference/milestone-6.md#can-a-sparse-survey-prove-the-way-out).

## Transfer a sampling rule to other worlds

Run this after the [16 m trial](#train-on-the-effects-of-relief).
The five additional worlds supply heights on a much coarser grid.
Use `--sample PATH` for a different Bodies sampler.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/terrain_guide/grades.py \
    output/sixteen.npz output/controls output/grades.json
```

[The experiment](grades.py) holds the interpolator fixed. Select 64 of
420 missing midpoints adjacent to the 196 interior gradient estimates.
Compare even spacing, disagreement with linear interpolation, roughness
along the edge, and a five-weight fit to absolute midpoint error.
The fit combines those last two cues with disagreement with a natural
spline, the elevation difference across the edge and transverse
roughness. Extend the nearest complete set of features to the two ends
of each row and column. Divide inputs and targets by the chart's RMS
edge difference during fitting to limit the influence of large relief.

One fit uses 64 local charts at 16 m spacing. The other uses the two
equatorial surveys of each of the four other worlds. The 16 test charts
per world lie at ±30° and ±60° latitude, and ±45° and ±135° longitude.
Check support, material status and the lack of a sea datum at each site.
Report the RMS length of the gradient error vector in metres per metre.
An opposed vector has negative dot product with the surveyed gradient.
This can occur on nearly level ground too.

[See the comparison](../../docs/reference/milestone-6.md#which-parts-transfer-to-another-world).

## Learn when to move material

After [varying gravity](#hold-the-slope-fixed-and-vary-gravity), run

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/terrain_guide/relax.py \
    output/guide output/loads.json output/relax.json
```

The [trial](relax.py) isolates the solver by supplying every surveyed
height. For an edge with absolute grade s, friction μ, gravity g and
added resisting acceleration c, the requested downhill transfer in
metres is

```text
rate × 64 m × max(0, (s − μ) / √(1 + s²) − c/g)
```

This synthetic law uses the earlier force margin divided by gravity.
Only c/g distinguishes the two settings. A pass computes all requests
before moving any material. If outgoing requests exceed a share of
available thickness, scale all transfers from that donor together.
Each shared edge debits and credits the same thickness over equal areas.
Closed boundaries prevent loss. The passes have no assigned duration.

The reference takes 96 passes at rate 0.01. Check sensitivity with 192
passes at 0.005. The fast control uses eight at 0.12. Fit three numbers
with L-BFGS-B on 63 dry training charts under planet gravity. The first
four passes use the learned rate, the last four use 0.24 minus that
rate. Each group also learns a donor share bounded by 0.05 and 1.
Minimise mean squared thickness error relative to initial stock with
equal weight for the four training conditions. Test three unseen
conditions on 15 separate dry charts under both gravities.

The JSON lists each scenario as thickness in metres, dimensionless
friction and added resistance in m/s². Report changes of at least
1 mm as active. A reversal requires activity in both calculations.
Timings are medians of 17 calls after warming up on one chart in the
first test condition, excluding training and terrain sampling.

[Compare thickness changes and error](../../docs/reference/milestone-6.md#can-we-learn-a-shorter-solver).

## Choose a rate from the initial slope

After [varying gravity](#hold-the-slope-fixed-and-vary-gravity), run

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/terrain_guide/budget.py \
    output/guide output/loads.json output/budget.json
```

[This trial](budget.py) keeps the previous training split and loss. It
uses a fixed donor share of one. Try first rates from 0.01 to 0.23 in
0.01 steps. Use the best single rate as a control. Fit a second rule
with one split and at least eight training charts per branch. The input
is the 95th percentile of requested outgoing thickness at rate 0.12,
divided by initial depth. Include stationary cells. A narrow strip of
activity can leave this statistic at zero. Reuse the first set of
requests by rescaling before applying the donor limit. After four
passes switch to 0.24 minus the chosen rate.

The four Heun steps each average the starting stock with the result of
two successive capped Euler steps at 0.24. This keeps all four fast
Euler variants and the Heun control at eight evaluations per edge.
All use the same closed boundary. Report the 96 and 192 pass controls
separately. The trial checks the volume balance, minimum stock and
rotation by 90 degrees. The CPU medians include rate selection over
20 calls after warmup on one chart, excluding training and sampling.

Each row in `scores` follows the order in `scenarios`. The `quiet`
flags mark charts with zero initial requests. Compare `rmsMm` by paired
chart, counting differences below 1e-8 mm as ties. [Results and limits](../../docs/reference/milestone-6.md#does-a-slope-specific-rate-help).

## Check which inputs the model needs

```sh
python3 tests/terrain_guide/inputs.py output/guide output/loads.json output/inputs.json
```

[This control](inputs.py) uses the 15 held-out dry charts and the two
gravity samples from the preceding run. Hold the initial top surface
fixed. Put the bed either 0.25 or 4 m below it. Cross these depths with
friction coefficients 0.04 and 0.18, extra resisting accelerations 0 and
0.04 m/s², and both gravities. Run all 16 combinations on each chart
using the 96-pass schedule. Each run checks volume balance and stock.
At zero extra resistance changing gravity alone must have no effect.

Give each combination and grid cell equal weight. For each hidden input,
pair responses at the same site with the other three inputs fixed.
The best single prediction under squared error is the pair mean.
Its RMS error is half the RMS difference between paired thickness
changes. For classification, count net changes of at least 1 mm in
either direction as active. When the two labels disagree, one must be
wrong. Also hide all three material inputs together, then all four
inputs. Average the responses and choose the more frequent label within
each group. These lower bounds describe this finite set of controls.
They depend on the chosen ranges, threshold and weights.

[Read the results](../../docs/reference/milestone-6.md#which-inputs-does-a-slope-model-need).

## Predict obstruction by terrain

Run with the sibling Bodies build or pass `--sample PATH`.

```sh
OPENBLAS_NUM_THREADS=1 python3 tests/terrain_guide/skyline.py output/skyline.json
```

The [skyline experiment](skyline.py) compares an independent spherical
calculation with all 72 horizon readings on each of 90 charts. The
point source in the trial sits 0.1° above the local horizontal.
The generated primary at 36,000 seconds is a separate control.

Hold out an entire world at a time. Fit a height stencil on eight
equatorial charts from the other four worlds. For each test chart
pay for the 256 even samples and the centre. Compare the stencil,
bilinear interpolation and natural cubic splines. Adding all four
cardinal neighbours to every chart costs another 64 heights per world.

For a tighter budget start with the natural spline. Spend just 16
extra heights per world on four charts. Try evenly spaced chart
indices, the largest disagreement count between linear and spline,
the most bearings within 0.05° of the cutoff, and a regression. Fit the
number of errors avoided, including negative results, on the other
worlds' 64 non-equatorial charts. The features are both counts above,
the highest predicted angle and an intercept. Report false blocks
and false clear directions separately.

[See the horizon comparison](../../docs/reference/milestone-6.md#which-hills-hide-a-low-light).

## Replay across two cube faces

Use the pilot output with `learned.npz` and `route`. The launcher needs
the landscape providers and the same terrain probe as the pilot. These
commands assume sibling checkouts. For a different layout pass
`--probe PATH`. Keep the working directory on the host running the
launcher. No running Ray window is needed.

```sh
td=tests/terrain_guide
g=output/guide
w=output/crossing
OPENBLAS_NUM_THREADS=1 python3 "$td/face_guide.py" "$g" "$w"
c++ -std=c++17 -O2 "$td/replay.cpp" -lvulkan -o "$w/replay"
glslc -O "$td/replay.comp" -o "$w/replay.spv"
```

The runner needs Vulkan headers including Vulkan-Hpp and a compute
device. Use the same SPIR-V and exported inputs on each little-endian
host. In the directory with those files, run the following twice with
distinct names, once per device. Each invocation starts a new process.
Copy both pairs of results back into the original crossing directory.

```sh
device=first
./replay replay.spv forward.bin "$device-forward.bin"
./replay replay.spv reverse.bin "$device-reverse.bin"
```

From the application checkout run

```sh
OPENBLAS_NUM_THREADS=1 python3 "$td/face_compare.py" "$g" "$w" first second
```

[Collection](face_guide.py) queries both sides of 135° W on 5158/p3 and
the independent coast on 17305/p2. Align parent samples by parity across
the one-step shift. Recompute each origin's heights and scale separately
on a 73 × 73 grid with at least 20 fine samples of border per side.
Each origin uses the same noise addresses in the overlap. The two
additional controls require local support to be unavailable and sea
level to remain absent at the native map scale.

The v1 binary starts with unsigned 32-bit width and batch count,
then 2,513 float32 parameters in NumPy row order and eight float32
values per pixel (seven conditioning channels and masked noise).
[Compute](replay.comp) returns the normalized residual in float32 after
16 steps. Feature preparation, base height and rescaling stay on the CPU.
[Comparison](face_compare.py) requires exact replay after reversing
site order and agreement within 1 mm of the double precision model.
The JSON records source and input hashes, per-draw paths, membership
differences, dry grade, cached offset bytes and times. Use two different
device names distinct from `native`, `linear`, `cpu` and the derived
method labels. Reverse order tests repeatability within a device.

Retain coarse parents, the four route anchors at the seam, the first
and last path samples at the control, water and one inland ring. The
replacement uses absolute learned heights subject to a 1 mm dry floor.
The alternative adds only the learned residual relative to interpolation,
clipped to ±250 mm, rounded to signed integer millimetres and suppressed
within 250 mm of sea level. It needs all original heights. Neither
version changes a live height. [Decision and comparison](../../docs/reference/milestone-6.md#can-the-guide-keep-a-basin).

## Check banks and blocks

After the two-device comparison above, keep the same device names and
directory. Build the ordinary Bodies target with the matching Latentverse.

```sh
cmake --build ../bodies/build --target bodies_substrate
c++ -std=c++17 -O2 -I../bodies/modules -I../latentverse "$td/banks.cpp" \
  ../bodies/build/modules/substrate/libbodies_substrate.a \
  ../bodies/build/latentverse/libgraph.a -o "$w/banks"
python3 "$td/banks.py" "$w" "$w/banks" first second
```

For every original dry contributor with four dry neighbours, keep the
same candidate keys across all draws and aligned chart origins. Each
row counts changes against native heights across draws and samples.
Overlap rows compare the two origins directly. The four counts track
a change to any uphill direction, positive mean rise, accepted ID set
and empty versus occupied. A zero mean rise falls outside the hollow
class. The script checks the results across devices by sample and draw.

The C++ probe uses the ordinary placement function with an assumed dry
mineral and a fixed area for 8.5 nominal 1.2 m disks. An unspent half
disk and rejected trials stay unresolved. Each 128 m square spans two
64 m intervals. These squares overlap and test sensitivity independently.
Do not sum their stocks, infer geology from the water mask or treat the
counts as a population survey. Compare with the [live survey](../block_field/README.md)
for the separate 16 m case.

## Turn the slope before fitting a solver

Run from the application checkout with NumPy and SciPy. Use the normal
launcher with the terrain probe for the inventory. For the optional
coastal check, pass the directory containing the three `.npz` files
from [the face replay](#replay-across-two-cube-faces). No GPU inference
is needed here.

```sh
python3 tests/loose_survey.py --inventory --output output/inventory
python3 tests/terrain_guide/survey_flux.py output/inventory/inventory.json
python3 tests/terrain_guide/flux_checks.py
python3 tests/terrain_guide/flux_checks.py --origins output/crossing --gravity 12.2659
```

[Survey replay](survey_flux.py) takes the observed grade and gravity,
extends them on an ideal plane and turns it in one-degree steps. The
arbitrary 64 m grid matches the [earlier solver](relax.py). Its cells
are synthetic, including for the moon, where the original footprint
is much larger. Each plane uses the stated packing, friction, inventory
and cohesion. Empty, unsupported and unknown inputs stay separate.
Compare the central transport vector with the graph's excess acceleration
after dividing out the numerical rate and mass scale. Check the vector
before supply runs out. Interior net deposition on a uniform plane is
zero even during transport.

[The new trial](slope_flux.py) assigns each face a gradient from its
height difference and the mean transverse slope on its two sides.
On slope magnitude `s`, with friction coefficient `μ`, cohesion `c`,
current mass per slope area `σ` and reference gravity `g`, compute
`max(0, (s − μ) / sqrt(1 + s²) − c / (σ g))`. Project this value
onto the face normal. An empty cell exports nothing. Multiply by a
dimensionless numerical rate and either of two mass scales.

- **Fixed volume** uses the mass of a cube of material one grid interval
  wide. Cap all exports together at the donor's starting mass.
- **Fractional** uses the donor's actual mass. Each face can request at
  most one quarter per pass. This bound works even at a four-way peak.

Apply every signed transfer to both sides. Recompute top elevations
from volume per projected area, slope areas and effective resistance
each pass. Arriving material takes the packing and strength of the
receiving site. A wall blocks each edge adjoining an excluded cell.

[Controls](flux_checks.py) include thin stock, exhaustion, one-pass
delay before re-export, a closed gap, quarter turns and a basin balance
reconstructed from signed face transfers. The three coastal charts use
identical hypothetical inputs of 300 kg/m², 1200 kg/m³, friction 0.04,
cohesion 12 Pa and the supplied gravity. This isolates the effect of
terrain. The mask stays fixed at the initially dry cells. The numerical
budgets are 0.96 for the original volume trial, 24 for the fractional
trial, and 0.09375 for a second volume trial. The last two share the
same initial mass scale times budget for a level column. Their response
on slopes and after depletion differs. No budget represents elapsed
time. [See the measurements and limitations](../../docs/reference/milestone-6.md#does-turning-a-slope-change-when-material-starts-to-slide).

## Repeat a survey in tiles

Collect the [inventory and shifted surveys](../../programs/README.md#supply-a-loose-material-inventory)
once. Run the comparison on the recorded JSON.

```sh
python3 tests/terrain_guide/partition.py output/inventory/site.json output/crossing-sites
```

[Partition](partition.py) first checks the native one-pass result against
the array solver. It holds the original dry mask and bed fixed. After
each pass, the material above the bed determines the new top elevation.
The comparison uses a total numerical budget of four and no clock.

Each tile reads a copy of its neighbours' state from the same generation.
The run advances that extended area privately, then writes only the tile's
own squares. For the 16-pass run, compare the whole array to an undivided
calculation after reversing tile order and changing tile size. The gradient
of an adjacent donor can depend on the next square beyond it. Allow two
rows on each side for each pass between exchanges. The controls include
closed tiles, insufficient margins and stale margins.

- `change` compares the 16-pass undivided result to the initial inventory.
- `tiles` compares seven-square tiles to that undivided result. For example,
  `4 cells every 2` reads four additional rows every two passes.
- `steps` compares undivided calculations with the 1,024-pass reference.
- `sumKg` is signed mass drift. `absoluteKg` sums absolute errors across
  all squares. `worstKg` and `heightMm` report maximum absolute differences
  in mass and vertical thickness respectively.

[Interpret the results](../../docs/reference/milestone-6.md#can-tiles-advance-independently).
Each survey defines its own closed surface. We never transfer material
between shifted survey origins in this comparison.

## Limit detail where downhill routes compete

After running the local training study above, use a fresh output directory.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tests/terrain_guide/shore_detail.py output/guide output/detail
```

For each cell on a 64 m grid, compare the steepest downhill drop to
the next best, allowing for the longer diagonal step. Include zero
as an alternative to a downhill route. Give each height in the local
3 × 3 neighbourhood at most 24% of this difference, using the smallest
allowance from all overlapping neighbourhoods. Each drop can change
by twice the allowance. This leaves a margin for two competing drops.
Dry depressions and flats can route through distant spill points.
Always recheck with the full Bodies flood.

Two draws per chart on two coasts and one seam changed 804 downstream
links with the local diffusion model, 987 with energy-matched noise
and 512 with linear interpolation. A uniform ±25 cm cap on the
diffusion change left 254 differences. The local limit preserved
every tested link with either noise or diffusion. The limited learned
changes had RMS 2.3–5.5 cm on the coasts and 31.7–32.3 cm on the seam
over eligible samples. These tests use the saved native fine heights.
They establish a way to constrain detail after terrain generation.
They give no evidence of a speedup over native subdivision.

Split charts shared noise coordinates, parent alignment and normalization.
Raw predictions disagreed by up to 13.76 m on their common column.
Holding two columns at each edge preserved the join and its first
differences. Interior disagreement with a single chart still reached
1.40 m. Keep this study offline until spatial identity survives changing
the partition and a matched comparison demonstrates a useful advantage.
