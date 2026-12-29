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
