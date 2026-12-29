---
id: 01.008.T
domain: world
mode: tutorial
related:
  - "[[01.007.R]]"
aliases: []
---

# Explore a seasonal sky and a living coast

Start with the [sibling builds](meadow-to-moon.md#build-the-siblings).
Run shell commands in the application checkout. Each launch below uses a
temporary profile so you can explore without replacing your saved view.
Enter the other commands one at a time in the terminal or Navigator Session.

## Where can ice form?

```sh
SPLATIVERSE_SETTINGS="$(mktemp -d)" ./splat 704 --no-session
```

On a fresh profile, Navigator opens first. Give the ice layer a wind and
an extinction coefficient. These are experimental inputs you supply.

```text
clock set 36000
state p2.level-ice-source regional
state p2.level-east-wind 25 m/s
state p2.level-ice-extinction 0.25 m2/kg
at p2
site p2 column zones
site p2 column 80 0
site p2 column 0 0
```

Compare the northern column with the equator. The graph can supply ice
at 80° north. At the equator it lacks support for this source. A missing
estimate leaves open how much water is present. Inspecting a column
leaves the camera alone. Open the globe in Ray to see the result.

```text
go p2 globe
```

![Ray at two angles. The left column has zero extinction, the middle uses one band and the right uses the supported zones.](../reference/figures/regional-layer.jpg)

Wait for the globe after each change. Compare the last second of one
climate step with the first of the next, then rewind. The change can be
subtle. The longer jump below makes the seasonal difference easier to see.

```text
clock set 343707
clock set 343708
clock set 343707
clock set 12957624
clock set 36000
state p2.level-ice-extinction 0 m2/kg
```

With extinction at zero the layer becomes transparent. Repeat the northern
query to see that its ice inventory remains. During `clock play` the wind
moves the loaded pattern. Use `clock pause` or an explicit time to resolve
the full scene. See [the replay and its limits](../../programs/README.md#render-regional-ice).

## Look across the water

Switch to the terrain scene. The experimental layer above belongs to the
globe. Wait for orbit before sending the second command.

```text
go p2 orbit
ray fly-to 1-plates-sea0.66@29.2583807,-169.5694459,115.04,91.96,-1.34
whereami
```

This is an explorer's suggested viewpoint. The address identifies a
terrain recipe and camera pose. It omits the system seed and time, so
keep those with any view you want to reproduce. Use `quit yes` to leave.

## Can you find the same flower twice?

For this part [build Bodies with Life](../reference/scene-nodes-and-renderer-resources.md#interactive-system-build)
and build Ray's `wind_fetch` beside the renderer.

```sh
SPLATIVERSE_SETTINGS="$(mktemp -d)" ./splat 5158 --with biosphere --no-session
```

Wait for orbit, then look down. Let each landing settle before you survey.

```text
go p3 orbit
ray lens 44 2 0
ray fly-to 1-plates-sea0.5@22.7011208,-151.4149915,0,0,-89 surface
survey
ray fly-to 1-plates-sea0.5@22.7011581123,-151.4146900177,0,0,-89 surface
survey
```

Compare the root ID and morphology at the first point with the gap a
short flight away. Repeat the first landing and survey. Look for
`growth-1-3516140522879324627` at this generation revision.

![A flower, the view from orbit, the nearby gap and the flower after returning.](../reference/figures/checkpoint-return.jpg)

For an independent check across an orbital detour and restart, follow
[the paired landing test](../../programs/README.md#check-a-flower-and-a-nearby-gap).
The [shared build review](../reference/milestone-6.md#weather-and-land-on-one-build)
explains which observations were checked against the rendered images.
