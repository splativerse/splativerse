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
