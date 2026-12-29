---
contract: adr/v1
kind: decision
verb: constrain
capability: navigation
basis:
  - precedent: ADR-102
  - precedent: ADR-106
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: At a stated epoch, changing the selected viewpoint leaves the direction of the primary fixed in body coordinates.'
  - 'see: A point sample, Spatial and a rendered frame agree after a quarter turn.'
  - 'see: An explicit epoch survives a restart independently of local animation time.'
status: accepted
date: 2026-12-28
deciders:
  - Splativerse maintainers
related: [ADR-102, ADR-106]
---

# ADR-107: Resolve the session at a paused epoch

## Summary

The session owns one optional simulation instant. Providers resolve moving frames at that instant. A scene carries the result to the engine. An observer save records the instant confirmed by the rendered frame.

## Context

An authored coast view can arrange the sun for sunrise. An orbital inspection may use a different angle. Those defaults are useful for a tour, but changing viewpoints would also change the sky during a measurement. A paused clock reading zero was ambiguous. The user also needs to be able to restart at a chosen instant without advancing the world by the time spent rendering or travelling.

## Decision

```mermaid
flowchart TD
    Request[Clock command or saved epoch] --> Snapshot[Session snapshot]
    Snapshot --> Query[Point or region query]
    Snapshot --> Bodies[Motion and illumination providers]
    Bodies --> Spatial[Spatial positions and light directions]
    Bodies --> Scene[Local scene with an epoch]
    Scene --> Ray[Ray]
    Ray --> Frame[Completed camera and applied epoch]
    Frame --> Check{Matches request and scene?}
    Check -->|Yes| Save[Checkpoint pose and epoch]
    Check -->|No| Keep[Keep previous checkpoint]
    Query --> Compare[Compare site and survey]
    Frame --> Compare
```

1. Missing time keeps authored views. An explicit zero selects the initial physical orientation. Signed seconds refer to the reality's local origin. The initial implementation accepts finite values within ±10¹² seconds. This is an input range, without an accuracy guarantee over that entire interval.
2. Capture the request when scheduling work. Reuse the same motion functions for the body frame, the point query and the positions used by the interface. Materialize light direction and scene data before drawing. A different camera does not rotate a physical sky.
3. Keep camera travel duration, recording time and local track playback independent. Anchored sea waves can use the stated epoch. A scene without an epoch keeps its previous timing. A change is a new snapshot and can require a scene load.
4. Publish the requested clock while a replacement loads. Withhold a stale pose and refuse a mismatched survey. An interrupted update must preserve the last confirmed checkpoint. Version 1 observer records store local track time. Version 2 adds the explicit epoch separately from the camera's track time.
5. A crossing holds its simulation instant until arrival or departure from the crossing. An observer can inspect a different system without transferring ownership of the live camera to the selection.

### Playback and committed observations

```mermaid
flowchart LR
    Rate[Rate and monotonic time] --> Request[Requested instant]
    Request --> Worker[One provider request in flight]
    Worker --> Check{Complete matching sample?}
    Check -->|Browsing| Publish[Commit epoch and motion together]
    Check -->|Ground| Light[Adapter supplies one or two directional lights]
    Check -->|Attached| Focus[Adapter supplies focus frame]
    Focus --> Rotate[Rotate sphere and observer with the resolved light]
    Rotate --> Frame
    Light --> Frame[Ray completes the matching frame]
    Frame -->|Serial, epoch and inputs match| Publish
    Frame -->|Stale or failed| Hold
    Check -->|No| Hold[Keep the last complete sample]
    Publish --> Diagram[Spatial and Standpoint]
    Publish --> Pause[Pause for full scene and camera transfer]
    Pause --> Save[Resume normal checkpointing after confirmation]
```

During browsing, the session clock publishes only completed observations.
The provider resolves the requested instant at most four times a second
and skips missed ticks. Body positions, illumination and the sampled
debris belong to one update. A deferred reply cannot rewind the clock.
A provider failure pauses at the last valid observation. A late client
can attach to that snapshot.

### Images between confirmed observations

For interactive playback, the session uses a 148 ms blend unless a
saved setting or the environment overrides it. Zero selects endpoints
only. [Clock blend](../../../programs/README.md#adjust-the-observer)
and pointer easing have independent controls.

For a surface scene, the renderer can interpolate within a supplied
interval. It keeps both endpoint samples fixed. It evaluates light
directions, sky orientation, finite positions, orbit guides and water
phase at the same fraction of the interval. It holds the endpoint when
the interval expires. The graph receives one completed endpoint receipt.

```mermaid
flowchart LR
    Start[Confirmed A] --> Next[Resolve B]
    Next --> Check{Short compatible arc}
    Check -->|yes| Draw[Render intermediate poses]
    Check -->|no| Submit[Submit B]
    Draw --> Submit
    Submit --> Fence[Confirm B after queue completion]
    Draw -->|interrupted| Camera[Match scene, request and interval]
    Camera --> Reload[Transfer camera and resolve A]
```

Intermediate poses carry no authority to advance the saved clock.
A changed lens can make the next sky pass unavailable. Recovery
requires the same scene serial, outstanding request, both endpoints
and consistent view and terrain time inside the interval. In that
case only the camera can cross into a fully resolved scene. A failure
to establish the match preserves the previous save.

### Following a rotating focus

The observer can opt into a rigid attachment for a step or live preview.
The adapter supplies the centre, scale and three basis vectors in the
coordinates used for the rendered sphere. The session checks the sphere
identity, axis, turn, radius, units and epoch against a completed camera
sample from the active scene.

```mermaid
flowchart LR
    A[Confirmed pose at t] --> B[Resolve offset in local frame]
    C[Focus at t] --> B
    B --> D[Rotate position and orientation]
    E[Focus at next epoch] --> D
    D --> F[Restore camera in staged scene]
    F --> G{Matching rendered frame?}
    G -->|Yes| H[Publish clock and attachment]
    G -->|No| I[Keep last confirmed save]
```

For centre `c` and orthonormal basis `R` with local axes as columns,
the observer offset is `transpose(R) * (eye - c)`. At the next epoch,
apply the new basis and add the new centre. Rotate the forward and up
vectors without translation. The lens and target distance stay fixed.
During playback, the quick frame must agree with the loaded frame
before the first tick. Each preview changes one sphere and its attached
camera at a fixed centre, scale and radius. The globe framing can change
the coordinate axes used for illumination. Apply the sphere’s local light
in that same update to preserve its lit face. Other objects and lights
remain at the scene epoch. Keep the last acknowledged pose paired with
its frame. An unacknowledged update may already be on screen. On pause
the session resolves the entire scene and transfers the confirmed pose
from its own basis, so a dropped reply cannot advance the saved position
or apply the same rotation twice.

The full transition requires an unchanged scale and radius. It
records the attachment identity and transform with the saved pose,
then checks the regenerated frame and the newly opened renderer on
restart. A prior profile without an attachment retains world behaviour.

### Choosing a reference for a paused step

Switching modes leaves the current camera alone. The mode chooses which
quantities the next step preserves. The display can recompose a globe
at each epoch. Comparing its displayed longitude or scene coordinates
alone therefore gives a misleading measure of motion.

| Mode | Preserved pose | Required inputs |
| --- | --- | --- |
| `world` | In the loaded scene | No attachment |
| `focus` | In the rotating body | Body centre and body axes |
| `translating` | Relative to the moving centre, along system axes | Also the projected system axes |
| `inertial` | Relative to a fixed system origin | Also physical centre positions in the same fixed system |

For the last two modes use the columns of `reference.axes` as the
basis. For an inertial step add the old physical origin minus the new
one to the local offset, divided by metres per scene unit. Subtract
the two origins in double precision before adding the nearby offset.
Only points receive this displacement. Reject an inertial request
against a moving primary in a binary. A legacy provider can still
restore a body-fixed checkpoint without the optional reference.

The [moon comparison](../../../programs/README.md#compare-frames-at-a-moon)
uses the independent physical coordinates to check reversals and restart.
These modes cover resolved globe views. Attaching directly to an arbitrary
terrain camera or nested local geometry requires a transform for that
specific scene.

## Consequences

An observer can revisit the same phase of a rotating body, compare samples and keep local rendering independent of graph traversal. A missing period, unsupported frame override or incompatible renderer may block an explicit snapshot. The live preview supports one or two body-relative directional sources. A pair requires the same source identities, slot order and shadow policies as the loaded scene. Ray applies both numeric inputs together. A missing or stale slot leaves the confirmed clock unchanged. Its bounded update includes anchored sea phases. Distant descriptors and thermal properties stay at the loaded scene epoch. The preview carries both instants. The session accepts a provider sample only after Ray completes the matching frame and reports the applied light, camera frame and scene serial. Quitting preserves the last full checkpoint. Pausing rebuilds the complete scene even if a lost receipt leaves the session at the original instant. Cloud drift, animated assets and dynamical history require separate treatment.

## Alternatives considered

Using elapsed video time makes the simulated instant depend on frame rate. Reusing animation time would bind an orbital period to the playback state of an unrelated scene. Resolving all providers per frame would compete with local rendering.

## References

- [Observer coordinates and recovery](ADR-102-keep-observer-addresses-independent-of-travel.md)
- [Physical sample contract](ADR-106-resolve-physical-samples-before-rendering.md)
- [Recorded clock comparison](../../../programs/README.md#compare-a-paused-epoch)
