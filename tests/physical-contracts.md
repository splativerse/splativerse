# CPU acceptance for physical observations

From the application checkout run `python3 tests/physical_contracts.py`.
Build Latentverse, Bodies and Navigator in their standard sibling
`build` directories first. Set `SPLATIVERSE_PARTS` to their parent
directory for a different layout. The test creates a temporary module
tree, private command sockets and reports. It needs no display or Ray
installation.

The test first resolves a local scene with Latentverse alone. Placing
the same scene on a planet requires a provider for planets. Finding
the nearest planet also requires the spatial module. The rejected
query leaves ordinary scene resolution available.

The binary control compares system 406, p1.m1, 0° N, 105° E at 43 s
with explicit graph queries for both stars. The test checks each source's
offset, distance and irradiance in the CLI and exported JSON, then checks
the HTML fluxes and provenance. It runs once without a renderer or scenes
and once with a CPU stand-in that advertises scene capabilities.

A cache fixture replays a real sample with the terrain probe absent.
Repeated visits to the same coordinates succeed. A different selection
under the same frame ID, catalogue revision and clock is rejected. The
saved report must still identify the last confirmed location.

Next, a direct Bodies sample at system 190, p12, 0° N, 0° E and 43 s
provides a baseline for `./splat` and `tool site-report`. The replacement
survey is a fixed fixture for a 100 m footprint and 2 m filter.

| Provider offered through `--forms` | Point | 100 m radius |
| --- | --- | --- |
| Absent | Physical facts only | No terrain observations |
| Point only | Dry | No terrain observations |
| Point and footprint | Dry | East sample wet, other four dry |

The JSON report must preserve the entire inspection. The HTML table
for measured terrain appears only when evidence is available. Adding
the footprint supplies the centre elevation and six measurements of
local shape. The fixture drops 2 m over 200 m going east. Expect a
1% grade, downhill bearing of 90° and curvature of −0.0002 m⁻¹.
Without the footprint these fields must report the missing dependency.
The independent graph facts, site identity and map must stay unchanged.
One wet sample out of five describes the fixture's sample
count. For a real terrain and rendering comparison, run
`./splat journey shoreline`.
