---
id: 01.003.T
domain: world
mode: tutorial
related:
  - "[[01.002.R]]"
aliases: []
---

# Inspect a planet and its night side

When the sun sets on one coast, which regions still see daylight?
Use Navigator to find a point, then compare two views of the same
hemisphere in Ray at different hours.

Start [the integrated build](../reference/scene-nodes-and-renderer-resources.md#interface-boundaries)
with `./splat 190`. Use the terminal or the prompt at the bottom of Navigator.
In the Ray window the grave accent key opens the same prompt. Esc closes it.

## Find a point from the map

1. Select p12 in **Spatial** and click **System view**, or enter `at p12` in System. If the map is folded, click the
   narrow strip beside the globe. The map shows both hemispheres.
2. Pick a spot outside the night stripes for daylight. Hover to check
   which stars are above the local horizon. The stripes appear by default
   when lighting is available. To restore them, right-click the map and
   check **Hatch night on globe and map**.
3. Click the map. The globe turns toward the crosshair. Click elsewhere
   on the map to move it or click blank space to clear it. With a point
   selected, enter `cat $selection.latitude`
   to read the latitude in degrees. A negative number means south.
4. Choose **Travel here** to place the camera, or **Orbit here** for a
   higher view. If Ray is already on this terrain, the surface actions
   are **Jump here** and **Fly here**.

![System with the p12 globe and night hatching on the unrolled map](https://raw.githubusercontent.com/splativerse/navigator/4055b9cb578bf4eae5951fdeb8fe362e9911f61a/media/standpoint-night.png)

Selecting a point keeps the observer in place. Travel moves it. Esc in
Ray stops an active flight. With no flight in progress it frees the
pointer. Click empty sky to resume mouse look with the last selection
intact. Right drag orbits that target. The HUD **Mode** row tells you
whether you currently have a free pointer or mouse look.

## Compare two hours from one camera

Enter `go p12 orbit`. Wait for Ray to show the planet. Enter the following
commands one line at a time. They put the camera 11,200 km above 10° north,
179.9° east, set a 20 mm lens and draw the map through that lens.

```text
ray goto 1-plates-sea0.11@10.0000000,179.9000000,11200000.00,10.00,-88.00
ray lens 20 6 0
ray overlay standpoint on
```

Now enter `go p12 night`. Wait for the new scene and repeat the three
lines above. Compare the same central outline in each view.

| Orbit hour | Night at the starting coast |
| --- | --- |
| ![A bright crescent and hatching over most of the visible hemisphere](figures/p12-orbit.png) | ![The same central region in sunlight with hatching near the right limb](figures/p12-night.png) |

The starting coast determines when the night scene takes place. At that
hour the star lights much of the far side. The map and Ray use the same
directions from Bodies. A change of hour moves the hatching while the
region outlines stay in place. These two snapshots have a fixed orbital
configuration. The clock does not advance between commands.

Use `ray overlay standpoint off` to compare the underlying terrain.
The HUD outlines use a reference sphere, so mountains and coastlines can
differ at close range. Each star contributes a hatch where it lies below
the horizon. A second star can still illuminate that point.

## Follow the observer

Right-click in Navigator and enable **Follow Ray**. In Ray, move the
camera or try this second position on p12.

```text
ray goto 1-plates-sea0.11@-38.0000000,70.0000000,704500.00,96.00,-30.00
```

![Observer arrows at 38 degrees south and 70 degrees east on the globe and unrolled map](figures/p12-follow.png)

The arrow marks the position below the camera and its heading. The
readout shows 704.5 km above the reference sphere. Drag the globe to
look across either pole. Turn off **Follow Ray** to browse independently.

With the HUD visible, press Esc in Ray and right-click to show or hide
Standpoint, copy a camera report or return to mouse look. Right-click a
pickable object for its available actions.

## Inspect a moon without leaving p12

Switch to **Spatial** and enter `at p4`. Pick one of its three named
moons and choose **Inspect**. Click a property for its explanation.
Press Esc to close the inspector. Ray keeps its camera over p12. To see
the same selection in both windows, turn on **Sync selection both ways**.
Ray highlights the moon when it is visible in the current scene. To revisit the map, enter `at p12` and switch to **System**.

## Compare two planets while holding orbit

Start in system 190, looking at p12 in System with Ray in p12 orbit. Use
the map to choose a possible destination. Keep the other window visible.

| Action in Navigator | What should happen |
| --- | --- |
| Click a point on p12’s flat map | A crosshair and card identify one candidate. Ray stays in orbit. |
| Choose **Spatial view** on that card | Frame p12. The scale and breadcrumb still identify p12. |
| Choose **Up** | Show the containing system in Spatial. |
| Click p4 once | The card offers p4 actions. The enclosing system stays open. |
| Choose **System view** on p4 | Read p4’s diagram. Ray still sees p12. |
| Choose **Up**, then **Back** | Up shows the parent. Back returns to the p4 diagram you just left. |
| Click **Ray at p12** in the breadcrumb | Return Navigator to p12. Ray holds its position and direction. |
| Click **Back** again | Recover p4’s diagram. |

![The p4 diagram with Ray at p12 in its breadcrumb, followed by p12 after clicking the link](figures/locate-ray.png)

**Ray at p12** appears in a different local diagram or Spatial view when
the session can identify p12 in the system you are browsing. In a
different star system, use **Back** to retrace your visit. The same short
name could refer to a different planet there.

The terminal follows the same session. Use `whereami` to check the camera
and `cat $selection` to inspect a candidate. A selection can change or
clear as you browse. Only an explicit travel action should move Ray on
this route. To visit p4 afterwards, choose **Travel in Ray → Orbit**.

### Verify the steps

Run `./splat journey contexts` on a Linux machine with the
[recording tools](../../programs/README.md#drive-and-record-navigator).
Review the last four steps in `checks.jsonl`, then compare the two movies.
The test checks the selected body and focus separately, watches for
camera changes between clicks and compares Ray's recorded addresses.
A successful run keeps the original p12 camera through the final Back.

## Share a view

Run `whereami` for the live camera, orientation and lens. Keep the full
report when describing a visual problem. The short address alone leaves
out roll and field of view. A generated scene path can disappear after exit.

`ray save-image p12.png` saves a [clean frame](figures/p12-clean.png).
Its PNG metadata includes `RecordedFrame`. Compare that value with
`lastRecordedFrame` in a camera report from the same renderer. Refinement
can advance the count between commands. The counter tracks recorded work
and gives no guarantee of desktop presentation.

Use `quit yes` to end the session. For configuration and shortcut examples,
see the [Navigator interaction guide](https://github.com/splativerse/navigator/blob/main/line/navigation.md#inspect-a-surface-in-both-windows).
