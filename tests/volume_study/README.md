# Predict the last four cloud fitting passes

Can a small regression recover what is lost by stopping a six-pass
Gaussian fit after two passes? This optional CPU diagnostic compares both
shortcuts with the direct fit at identical storage. All three are scored
against the original voxel field. No fitted data enters the application.

## Supply the inputs

Use five external Atmos v1 lab exports. The application ships no packets
or model weights. For each row below, put a file named `matched.zip` in
the named directory under one archive root.

| Directory | Purpose |
| --- | --- |
| `cloud-onset-101` | Train |
| `lift-35-101` | Train |
| `marine-layer-509` | Test a new recipe and seed |
| `marine-layer-1729` | Repeat with another unseen seed |
| `dry-boundary-1729` | Check full transmission in an empty field |

Use the native 96³ water recipes at the indicated seeds, exported with
the six-pass free-centre fit at the adaptive block count (`block = -2`).
Keep the original row order. Every ZIP needs `manifest.json`,
`extinction.f32` and `gaussians.f32` at its root in the
[Atmos chord diagnostic's format](../atmos_chords.py). The manifest supplies
the seed, resolution, kernel count, origin and cell step in metres, and
`params.sun` in degrees. Extinction is scalar in inverse metres with X
fastest. A kernel has a centre, six upper-triangle covariance terms and
an integrated extinction weight. Both arrays use little-endian float32.
The dry kernel file is empty. Systems exports lack the required voxel grid.

The script verifies seed, resolution, budget, dry status and the six-pass
replay. Recipe names come from the directory layout. Check provenance
when providing a new archive. A different generator revision may yield
different results or fail the row comparison.

## Run

From the application checkout, use Python 3.11 or later, NumPy, SciPy and
g++ with C++17 on Linux. Set `ATMOS_FITS` to the archive root.

```sh
run=$(mktemp -d)
python3 -B tests/volume_study/study.py "$ATMOS_FITS" "$run/fit"
python3 -B tests/volume_study/study.py "$ATMOS_FITS" "$run/fit" --check
```

The first run creates a new output directory with `results.json` and
`model.npy`. The second retrains, verifies input digests, weights, path
counts and errors against the saved run and leaves those files unchanged.
The [C++ helper](fit.cpp) builds in a temporary directory. Choose an
executable filesystem for `TMPDIR` if the shared library cannot load.

## Interpret the output

- [The regression](study.py) uses each kernel's previous change in cell
  coordinates, its signed squared change, covariance factor and relative
  weight. It fits a ridge penalty of one with a free intercept. Logged
  Cholesky diagonals and weights preserve positivity. The fit rescales
  total integrated extinction and rounds each row to 40 bytes before
  testing it. No lamp, view, recipe or absolute position enters the model.
- The reference integrates piecewise constant extinction to each finite
  endpoint. The mixtures use full Gaussian tails. The first three probes
  compare the silhouette, sunward transmission and 48 embedded lamps.
  Each moving probe uses 144 fixed receivers over 13 frames. The sun moves
  through 12 degrees. A lamp moves across five occupied X cells near the
  centre. The dry control skips the probes that require occupied cells.
- The printed table averages mean absolute errors across the two cloudy
  fields in percentage points. The change rows compare consecutive-frame
  differences at each receiver. Inspect `testing` in the JSON for individual
  fields, worst rays, signed bias, mass errors and payload sizes.
  `replay_changed` counts differences between replayed and exported
  float values within the allowed numerical tolerance.
- `median_ms` measures six warm CPU fits per method, rotating their order.
  It includes initialization and any prediction. Input loading, teacher
  verification, helper compilation and chord evaluation are outside those
  timings. Training preparation and regression solve times are separate.
  The original cost of producing the supplied targets is excluded.

In the initial trial the moving lamp's mean error fell from 4.66 to 3.75
points with prediction. Six direct passes reached 3.07 and led on all five
probe groups. The early stop accounted for the time saving. Only one
cloudy recipe family was held out. These measurements cover direct
attenuation through static fields. Scattered radiance, cloud motion and
Ray frame time remain untested.
