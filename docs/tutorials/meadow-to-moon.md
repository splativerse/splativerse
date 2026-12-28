---
id: 01.004.T
domain: world
mode: tutorial
related:
  - "[[01.002.R]]"
  - "[[ADR-102]]"
aliases: []
---

# From the Cornell meadow to another system

This trip takes two launches. You can inspect a second system while the
first planet stays in view, stop between stars and come back to the same
position after quitting. Use a fresh settings directory if you want to
keep an earlier crossing.

## Build the siblings

Use Linux with a Vulkan ray-query device, CMake, Ninja, a C++20 toolchain,
Qt 6 including Test, spdlog, Bullet, Vulkan development files, glslc,
spirv-opt and Python with NumPy. Ray fetches its pinned Jolt dependency
during configuration. For the recorded route install FFmpeg with libx264,
Python Xlib and Pillow, KWin Wayland, Xwayland, dbus-run-session, xauth,
Xvfb and xvfb-run. Allow space for the generated planet models and movies.

If Bullet is installed outside the system paths, set `BULLET_ROOT` to
its installation prefix before running CMake. The directory should
contain `include/bullet` and `lib`. Keep the library directory on the
runtime loader's search path for shared builds.

From an empty parent directory with GitHub CLI available, run the following
in Bash. The standard launcher finds each sibling without a wrapper.

```bash
set -e
for repo in splativerse latentverse bodies navigator ray
do
    gh repo clone "splativerse/$repo" "$repo" -- --branch main --single-branch
done
for repo in latentverse bodies navigator ray
do
    cmake -S "$repo" -B "$repo/build" -G Ninja -DCMAKE_BUILD_TYPE=Release
done
for repo in latentverse bodies navigator
do
    cmake --build "$repo/build" --parallel 8
done
cmake --build ray/build --target ray planet_models wind_fetch --parallel 8
unset SPLATIVERSE_PARTS SPLATIVERSE_RESOURCES SPLATIVERSE_PLATES RAY SCENES
cd splativerse
./splat journey exploration
```

The first run may spend minutes preparing shaders. The [programming guide](../../programs/README.md#record-a-crossing)
describes the checks and artifacts. The compatible sibling revisions for
this route are [Latentverse 40f1564](https://github.com/splativerse/latentverse/commit/40f1564),
[Bodies e42b2cf](https://github.com/splativerse/bodies/commit/e42b2cf),
[Navigator 41a5a8c](https://github.com/splativerse/navigator/commit/41a5a8c)
and [Ray 143acf39](https://github.com/splativerse/ray/commit/143acf39).

## Walk outside

Launch `./splat 190 --browse` to skip the default orbit. Enter `go p12 meadow` in the terminal. Wait for
the room to appear. The box is open to the east. Hold W until the floor
gives way to grass. The reflection should show the trees outside.

![The view through the opening and the reflected forest](figures/trip-meadow.jpg)

Keep close to the room horizontally. Enter this command for an eased
ascent to 5,000 km. Wait for the flight to finish.

```text
ray fly-to 1-plates-sea0.11@30.4233796,-21.4900800,5000000,90,-72
```

## Inspect before travelling

In Navigator open **Spatial** and go **Up** from p12 to its star. Click
the **s16-1** signpost to inspect it, double-click to open the system,
then select p4. Check `whereami`. Ray should still be over p12. The
terminal equivalent of opening the second system is `near s16-1`.

![Spatial shows p4 in the new system and offers Fly to s16-1](figures/trip-navigator.jpg)

Choose **Fly to s16-1**. After the star field appears, choose **Stop flight**
or press Esc in Ray during motion. Alternatively use `cross start 18`
and then `cross stop`. Wait for the save confirmation. The camera now has
Cartesian coordinates. Check `whereami`, then enter `quit yes`.

## Return and land

Launch `./splat 190 --resume` with the same settings. Compare the position,
forward, up and focal length to the stopped view. Choose **Continue**
or enter `cross continue`. The destination grows as you approach.

![The enlarged stellar marker on approach](figures/trip-resume.jpg)

Wait for arrival, then enter `go p4.m1 orbit`. Once the moon appears,
enter `ray fly-to 1@22,-132,0,100,-10 surface`. The surface option asks
Ray to find the local floor. Wait until `whereami` stops reporting
`journey`. If it reports `flight`, enter `ray fly` once to settle on foot.

![Rocky relief near 22 degrees north, 132 degrees west](figures/trip-moon.jpg)

Enter `survey` and open the HTML path it prints. The report measures
the centre and four points 100 metres away. Relief is the difference
between the highest and lowest of those five samples. Compare camera
clearance with eye height. The moon's graph properties describe the
generated body. Read the terrain
source in the report. Mapped dry terrain uses provider relief scaled to
Ray’s reference sphere, plus local detail. Other terrain can use a
substitute. Measurements describe the rendered surface.

## What changes at the handoffs

This first route uses explicit scene changes from orbit to the crossing
and from the destination marker to moon orbit. There can be a loading
pause at each. The room uses a fixed tangent frame with a 50 km lateral
limit. Each visit loads one authored placement. The star field has fixed
distant directions and up to 96 enlarged nearby discs with parallax.
The journey ends at 98.8% of the catalogue separation. The simulation
clock stays at the authored default for this journey. Travel time controls the camera only.

Interrupted travel uses a separate checkpoint for each home system and
graph profile. Confirmed arrival marks that crossing complete. The old
stop remains available for inspection. To continue from a normal exit
elsewhere, use the [ordinary observer checkpoint](../../programs/README.md#check-observer-recovery).
It saves a completed view when the session can reconstruct the scene.
Keep the original catalogue and provider revision for old saves.
Moving anchors, periodic seam crossings and edited systems remain open
in [the work tree](https://github.com/splativerse/splativerse/issues/10).
