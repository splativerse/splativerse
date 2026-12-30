# Check two flowering stands and nearby gaps

Build Bodies with Life and Ray's land library. Use Python with NumPy
and SciPy, a C++17 compiler and Qt 6. From the application checkout,
supply a new output directory and optionally the Ray source directory.

```sh
sh tests/stand_field/run.sh /tmp/stands ../ray
sh tests/stand_field/run.sh /tmp/repeat ../ray
cmp /tmp/stands/stand.json /tmp/repeat/stand.json
```

No display is needed. The [terrain sampler](../block_field/terrain.cpp)
reads Ray's plate grid, normals, edge and intermediate heights and five
wet taps. The [comparison](stand.py) asks the ordinary surface worker for
nine full pages per site at epoch zero, including the living pages' halo.
It checks the host's biosphere, counts roots and shoots against the
registered population and rejects delivery omissions. A sterile host
has no living census (`population` is null) and can still supply minerals.

For living sites, `stemSpacing` measures delivered primary centres
across all nine pages. A spatial index checks the 10 cm minimum with
20 micrometres of tolerance for the two float32 offsets. Count pairs
within half a metre that span page boundaries to confirm the sample
includes close neighbours on opposite sides. These sites use the same
cube face and a 6,371 km reference radius. Use the provider's
[seam tests](../../programs/README.md#check-stem-spacing-across-a-boundary)
for rotated neighbours.

The output keys are the system seeds. Use each site's latitude and
longitude with the ordinary launcher. Match `home`, `page.digest`,
`page.supplied` and the group properties to the recorded surface stream.
A group counts supplied placements here. Ray checks contact and applies
display limits before reporting accepted counts. Its nearest accepted
ID may differ from the nearest supplied ID.

For each flower, search dry cells on a one metre grid within 32 nominal
metres. Choose the grid point farthest from any plant centre, including
shoots across page boundaries. Both chosen gaps must also have no mineral
centre within 2.5 nominal metres. The two closed disks in `disks` count
all supplied centres within 2.5 and 16 nominal metres. Flowers are a
subset of roots. Zero flowers alone leaves other plants possible.
`coverage` counts touched cells, including empty cells, and page owners.
These chart distances exclude height and sphere distortion. An empty
disk can still have overhanging leaves or shadows. Check visibility and
eviction separately in the recorded journey.

## Explain the decisions

Run the [headless queries](../../programs/README.md#explain-a-flower-and-a-gap-without-a-window)
after the two surveys above. Use the matching Life and Bodies builds
with decision support. On Linux, pass an additional Bodies build
compiled without Life to include the missing-provider check.

```sh
python3 tests/stand_field/explain.py /tmp/stands --seed 5158 --body p3 \
  --home 5 53582 14218 --at 123.901 125.736 --radius 2.5
python3 tests/stand_field/check_explanation.py /tmp/stands \
  --without-life ../bodies/build-bare/bin --repeats 40
```

The address form accepts other generated mixed plate hosts at epoch zero.
Supply the tangent cube face and page indices, then nominal east and
south metres within that page. The CPU helper uses the reference plate
sphere and requires a halo within the same face. Maximum radius is 16
nominal metres. At most four owner pages intersect the disk. The helper
samples neighbouring terrain to assemble the halo. Only the owner pages
run population generation. Each uses 64 cells and 36 halo samples.

`--pages` caps owner visits and `--limit` caps decisions per page
(default 128, maximum 256). Truncation leaves `empty` null. `sterile`
is a known world state. A build without the biosphere provider reports
`missing-provider`. The result concerns plant centres after the initial
candidate generator. An empty trace by itself cannot explain which
earlier placement attempts were skipped or whether the soil is bare
of minerals. The returned ID coordinates use provider precision.
The ordinary placement stream rounds coordinates to floats.

The check compares counts and home page digests to the independent
survey. It repeats the trace in reverse order, after worker restart,
in two half-open clips, and with deliberately insufficient budgets.
The worker benchmark includes both pages, JSON encoding by the worker
and pipe transfer. It excludes startup, terrain, Python decoding and
rendering. Two warmups precede each series. Peak resident memory comes
from the live worker's Linux `VmHWM`. Set `--repeats 0` to skip timing.

## Match the submitted views

Use the [two paired flights and sterile control](../../programs/README.md#check-a-flower-and-a-nearby-gap).
For each completed recording, pass the directory containing `checks.jsonl`.

```sh
python3 tests/stand_field/compare.py /tmp/stands/stand.json output/stand-5158
```

The comparison requires the original page digest, provider counts and
accepted groups at the recorded frame. A full page can exceed the local
instance budget. Check accepted and supplied distances independently.
An accepted neighbour may be farther away than the closest supplied one.
The individual flower must retain its ID through the splat and mesh
holds, return and restart. An entry in the tracing tree establishes
eligibility for ray queries. Review the frames for occlusion and light.

## Does a wider visual trunk displace a stone?

Use Life `20ecca5` and Bodies `68791cc` on `feature/population-decisions`.
For the original fixed chip sizes use Bodies `cd09dd4`.
Run from the application checkout alongside Life, Bodies and Latentverse.
Reuse the survey directory containing the compiled `terrain` helper. The
experiment changes one base ring in a private copy of Life. It leaves the
growth scenario, height, palette keys and ordinary builds alone.

```sh
work=$(mktemp -d)
mkdir "$work/wide"
git -C ../life archive 20ecca5 | tar -x -C "$work/wide"
sed -i 's/1.42\*stem/2.84*stem/' "$work/wide/woody.cpp"
cmake -S ../bodies -B "$work/stock" -DLIFE="$PWD/../life"
cmake --build "$work/stock" --target looks system atlas -j4
cmake -S ../bodies -B "$work/variant" -DLIFE="$work/wide" -DLATENTVERSE="$PWD/../latentverse"
cmake --build "$work/variant" --target looks -j4
python3 -B tests/stand_field/shared_ground.py /tmp/stands \
  --bin "$work/stock/bin" --variant "$work/variant/bin/looks" --repeats 10
```

Add `--previous PATH` for a stock `looks` built from Bodies `67cd66a` with
Life `ba9cf3b`. Omit `--repeats` outside Linux. Both workers consume the
same manifest. The script removes `chipSizeRevision` to replay the
original fixed chip control. Removing `basalContactRevision` from
that control selects historical clearance. The positive control must lose chips there. The revised
worker must return identical complete pages with either mesh, even
after reversing the requests and restarting. The probes compare
mixed census centres in the same chart as the survey. They clip full
page records on the client and independently clip plant decisions at
the worker. A compact plant reply cannot count stones.

With variable chip sizes, the test also compares revised pages against
the wider mesh and checks that every plant and block matches the fixed
control. On 17305/p2 the 16 m disk holds 24 fragments with variable
sizes and 25 with fixed sizes. The 2.5 m disk holds the same two
stones. Run the Bodies `looks-fragments` and `looks-stream-replay`
tests for the scale values, shape bins and archived resource checks.

## Check placement and inventory at larger scales

With the same stock binaries and Node, supply an independent checkout
of [Studies at 7a3b1f6](https://github.com/splativerse/studies/tree/7a3b1f6)
as the first argument. No study code enters the application.

```sh
node tests/stand_field/scale.mjs ../studies "$work/stock/bin"
```

The test checks one shared edge in the unwarped reference network, the
authored atlas path and a separate orbital reference. It follows declared
reads from three system properties with a cap of 32 distinct observations.
See [the results and limits](../../docs/reference/graph-first-generation.md#shared-ground-results).

## Compare the fracture palettes

Use Bodies 68791cc as the first build and b0dd13d as the second, both
with Life 20ecca5. The two builds must agree on the worker revision.
Install Pillow alongside NumPy. Run from the application checkout with
the two binary directories and a fresh output path.

```sh
python3 tests/stand_field/fragment_shapes.py BEFORE/bin AFTER/bin OUTPUT
```

The [comparison](fragment_shapes.py) uses one catalogue per pair. It
checks the whole manifest, prototype declarations, materials and other
assets for equality. The fragment OBJ files and scatter ID must change.
Both sets of OBJ and MTL files remain in the output for inspection.
`comparison.json` records the median overlap and the number of pairs
with at least 90% overlap across matching side, end and plan views.

Each mask is the union of the projected triangles in its own 256 × 256
bounding box. Intersection over union removes the shared empty background.
Each axis is scaled independently to exclude changes in size or aspect
alone. These views include the buried base. The test measures variety in
the available palette. Placement frequency, rotation, lighting and
occlusion still affect the user's view.

## Compare placement diversity

Use the output from the stand survey above. Run from the application checkout.

```sh
BLOCK_FIELD_OUTPUT=/tmp/stands python3 -B tests/stand_field/diversity.py > /tmp/diversity.json
```

The six sites include four regions of 5158/p3, a second living world
and a sterile coast. Each site uses nine full pages of 64 cells each.
The script asks a fresh worker for the same pages in reverse order,
checks every response, then removes only the mineral edge and profile
measurements. It checks the decoded plants against the original response.
A changed stone retains its ID but has a different decoded record.
The report counts primary lineages and forms separately from shoots.
Each layer lists occupied cells, a histogram over occupied cells and
the 5th, 50th and 95th percentiles of height in metres. For minerals
this is exposed thickness after burial. Occupancy measures the presence
of centres, independent of projected crown area or rendered visibility.

On the reviewed sites 2,509 of 2,515 occupied canopy cells supplied
six stems, the limit passed to Life. Of 2,770 occupied chip cells,
1,807 supplied eight chips. These selected stands and coasts cannot
establish a global frequency. Before changing placement, compare
uncapped demand, the admitted count and projected cover separately.

## Compare habitat admission

Use a paired Bodies and Life build from `feature/habitat-populations`.
Start with the stand survey above with the surface profile unset. Reuse
its terrain sampler. To select isolated providers set `SPLATIVERSE_PARTS`
to the parent directory of the candidate Bodies checkout.

```sh
BLOCK_FIELD_OUTPUT=/tmp/stands python3 -B tests/stand_field/habitat.py > /tmp/habitat.json
SPLATIVERSE_SURFACE_PROFILE=habitat-v1 ./splat 5158 --no-session --browse --with biosphere
```

In the application, use `at p3` then `go p3 22.7011208 -151.4149915`.
Compare the hillside at `22.6989145 -151.9992828`. Repeat with the
profile unset. Record the approach and pause before reading the census.

The four-site check compares default and candidate canopy counts. Each
pair under `established` gives the median for resolved plots. For `chips`
and `fullChipCells` the comparison holds the new plant population fixed
and changes only chip supply. The survey also requests the same candidate
pages in reverse order with canopy inspection off, checks the registered
population and verifies the sterile control.
