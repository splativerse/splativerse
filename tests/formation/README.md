# Can a walker fit under a caprock?

This CPU study exports standalone Ray scenes for a hoodoo, its upper
surface filled to grade, and a less eroded outcrop. All three share a
crown, sunlight and camera poses. No generated world or save changes.

Use Python 3 with NumPy. From the application checkout, choose a new
or empty directory. Supply the path to Ray’s optional CPU scene checker
to validate loading too.

```sh
python3 -B tests/formation/run.py output/formation --scenecheck ../ray/build/scenecheck
../ray/build/ray --view --scene output/formation/travel.scene
```

Compare `hoodoo.scene`, `height.scene` and `resistant.scene` from
`front` (H), `approach` (N) and `retreat` (J). Only the hoodoo has an
`under` (K) pose. At that location `section.svg` shows 3.23 m of
clearance beneath rock reaching 4.38 m. Both controls block the walk.

`metrics.json` records the exported mesh hashes, volumes, loose fragment
counts, vertical intersections, sun occlusion and route timing. The test
checks closed edges, ground contact and a 0.56 m wide, 2 m tall corridor.
The shape uses differential wear by bed. Reducing wear from 1 m to
0.18 m leaves a wider pedestal and fewer fragments. These are illustrative
inputs without a calibrated rate or sediment budget.

The 12 s loop approaches from 0.8 to 5.2 s, pauses beneath the cap until
6.8 s and backs out by 11.2 s. It crosses the reference edge at z = 4 m
at 1.944 and 10.056 s. The scene stays loaded and the camera follows a
track. Collision response, tile eviction and shadow continuity across
changes in detail remain open.
