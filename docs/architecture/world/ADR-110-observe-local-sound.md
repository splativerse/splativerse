---
contract: adr/v1
kind: decision
verb: add
capability: rendering
basis:
  - precedent: ADR-104
  - precedent: ADR-107
agent:
  name: codex
  model: gpt-6
observable:
  - 'hear: Air rush changes with relative velocity while a turn in place leaves the speed unchanged.'
  - 'see: A missing output device leaves the viewer usable.'
status: proposed
date: 2026-12-29
deciders:
  - Splativerse maintainers
related: [ADR-104, ADR-107]
---

# ADR-110: Observe local sound

## Summary

Give the active observer an optional acoustic receiver. Use **Sonus** for
the study and the first native experiments. Keep the default silent.
Browsing another destination leaves the listener where Ray is.

## Context

A camera flying through rain can collect drops and hear them strike glass.
A camera watching the same storm from a distance might receive sound later
by several paths. Local contact needs no search for distant emitters.

The [Sonus study](https://splativerse.github.io/studies/sonus/dist/sonus.html)
separates synthesis, paths and playback. Its 14 tests passed. A 2 kHz
pulse across 30 m of air at 20 °C, 60% relative humidity and 101.3 kPa
arrived after 87.4 ms. A wall 20 m to the side added a 50 m path, 58.3 ms
behind the direct sound. The vacuum control was silent.

In a local Node 26 run, processing 12 seconds of stereo audio at 24 kHz
took 1.65 ms for one return and 4.83 ms for eight, excluding synthesis.
A separate seeded surf preview took about 641 ms initially, 70 ms with a
wall edit and 386 ms after moving the receiver. These offline measurements
justify separating regeneration from playback. Live latency still needs
measurement.

## Decision

```mermaid
flowchart LR
    Sources[Optional source providers] --> Events[Timed emissions in local frames]
    Medium[Medium and boundary observations] --> Paths[Bounded propagation]
    Events --> Paths
    Pose[Active observer pose and clock] --> Paths
    Pose --> Contact[Relative flow and local contact]
    Weather[Resident liquid and air] --> Contact
    Paths --> Mix[Receiver mix]
    Contact --> Mix
    Mix --> Output[Optional audio device]
    Contact --> Report[Observer telemetry]
```

Start with local contact. For remote sound, let providers register
emissions with stable identity, frame, epoch and lifetime. Keep the
graph independent of acoustic vocabulary. Resolve the propagation medium
and reflecting boundaries independently. A known vacuum excludes airborne
paths. An unknown medium should report missing evidence. A muted receiver
expresses a user choice. Keep these outcomes distinguishable.

Evaluate bounded paths locally. Start with a room, a pulse and one movable
wall, then try a supplied shoreline. Reuse the source on a wall edit.
Retire old arrivals on a scene cut or epoch jump. Keep synthesis and device
writes off the render thread.

### First implementation

[Ray](https://github.com/splativerse/ray/tree/2f1cd776/src/apps/ray/sonus)
accepts relative velocity in camera axes, air strength and a liquid
contact estimate. A 48 kHz stereo synth uses these values to control air
rush and discrete impacts. Hardness shapes each transient. Rain uses a
short spray and a subdued tick. The hard endpoint is available to tests.
Automatic ice and sand detection remain future work.

The [session controls](../../../programs/README.md#adjust-the-observer)
enable sound separately from wet glass. Qt Multimedia is optional at
build time. Use `-DRAY_AUDIO=OFF` for a silent build. A device failure
logs a warning. Camera telemetry records support, request, air speed and
contact. An enabled flag does not prove delivery to a speaker.

## Consequences

The local approximation needs no catalog of sound sources and can run
in standalone Ray. Its level is artistic and its contact estimate uses
optical density or immersion. Physical sound pressure, remote propagation,
a registered emitter module and audio in recorded movies remain open.

## Alternatives considered

A repeating rain recording would obscure the relationship between
encounters and speed. Rebuilding a complete scene waveform for every
camera update would put the slowest synthesis work on the interactive path.

## References

- [Study and controls](https://github.com/splativerse/studies/blob/bf0d6df/sonus/STUDY.md)
- [Path model](https://github.com/splativerse/studies/tree/bf0d6df/acoustics)
- [Observer optics](ADR-111-offer-optional-observer-optics.md)
