---
contract: adr/v1
kind: decision
verb: change
capability: scripting
basis:
  - precedent: ADR-104
  - precedent: ADR-105
  - precedent: ADR-107
agent:
  name: codex
  model: gpt-6
observable:
  - 'see: A saved prairie route dispatches the same four commands as interactive input.'
  - 'see: A registered tool result supplies a scalar to another command without generating command text.'
  - 'see: A missing module gives the same refusal in the prompt and in a saved program.'
status: proposed
date: 2026-12-30
deciders:
  - Splativerse maintainers
related: [ADR-104, ADR-105, ADR-107]
---

# ADR-112: Share one session scripting contract

## Summary

Use ordinary session commands for both interactive work and saved programs.
Let a command call a registered Python tool, inspect its structured answer
and pass a value to the next command. A route should survive a change of
window system, provider or renderer when the required capabilities remain
available.

## Context

The [programming guide](../../../programs/README.md#writing-a-program)
already describes named `.splat` files, waits, cancellation and deferred
cleanup. The [tool registry](../../../diagnostics/runner.py) already
advertises Python operations and returns JSON. Today a user can save
[prairie.splat](../../../programs/prairie.splat) as plain text and run it
with `run prairie`. [wind-study.splat](../../../programs/wind-study.splat)
combines travel, a readiness check and a tool call. Each tool currently
gets a snapshot, an output directory and an optional Ray path.

In-session saving, variables, a shared client for live services and
registration events below are proposals. Keep existing programs valid.

## Decision

The application owns the language and trusted registry. The session host
currently in Navigator owns dispatch and completion. Use the same parser,
permissions, acknowledgements and errors at the prompt and in a file.
Parse newlines and unquoted semicolons as command boundaries. Preserve
quoted and escaped text, source locations, waits and reverse cleanup.
Keep the existing single program limit. A command acknowledgement and a
settled view are different observations.

```mermaid
flowchart LR
  Prompt --> Host[Session dispatcher]
  Program[Saved .splat] --> Host
  Host --> Registry[Registered Python tool]
  Registry --> Client[Session capabilities]
  Host --> Client
  Client --> Graph[Graph and modules]
  Client --> Renderer[Renderer]
  Registry --> Result[Summary and structured details]
  Result --> Host
```

### Read and change a preference

Use `get KEY`, `set KEY VALUE` and `unset KEY` in a session or a
saved program. A read never prompts for input or changes the preference.
Unset removes only the named override. Keep keys discoverable through
`list settings` and completion. Existing profile names keep their spelling.
Qualify shared properties by owner, starting with `cache.limit`,
`cache.reserve` and `cache.target`. The owner validates and stores the
value. A profile edit cannot grant permission to set an arbitrary
process environment variable.

All three operations return the same [property record](../../../programs/README.md#read-and-change-settings)
in `details.property`, even when the requested value already holds.
Report the effective preference separately from the saved override.
A successful write acknowledges the preference. A running renderer
may still have a previous value until its next launch. Keep actions
such as eviction and physics reset separate from preference changes.

### Save a route

Offer an explicit selection of commands to save as a named user program.
Preview the text before writing. Save source commands and tool calls,
excluding replies, credentials and the save operation itself. Writes use
a dedicated per-user programs directory. Keep installed programs read-only.
Reject name collisions, traversal, links and non-regular files. Enforce the
existing name and 64 KiB limits on read and write. Commit a complete file
atomically. List the source of each program so the user can reproduce it.
Keep reports in their separate per-operation directories.

This boundary covers program and report paths. Trusted Python runs with
host privileges. A saved program cannot supply a Python filename, change
the registry, import a report or execute shell text. Commands that write
other outputs retain their own permission checks.

### Compose results

Keep the [existing request and response](../../../programs/README.md#how-to-register-another-diagnostic)
and its time, size and cancellation limits. A request supplies `name`,
`args` and `session`. Success supplies `summary` for people and `details`
for programs, with optional report and data references. Failure supplies
`error` and a failed status. Bind only successful replies. Automation
must never parse a formatted summary or HTML report.

Proposed syntax for a shoreline comparison, pending implementation

```text
let bearing = 65
let first = tool wind-fetch 9 $bearing
tool wind-fetch 4.5 $first.details.inputs.towardDeg
```

Start with literals, named results and scalar field lookup. Substitute
whole argument tokens after parsing. A string containing spaces, quotes,
a newline or a semicolon stays one argument through dispatch. Reject
unset names, absent fields and incompatible types before the next action.
Preserve zero and false. Scope bindings to a run or an interactive session.
Keep a program's bindings separate from concurrent input. Report the
failing line and run deferred cleanup. Leave loops and expressions for
demonstrated needs.

### Reach the running system

Give trusted Python tools a common client for direct graph queries, module
operations and renderer requests through advertised interfaces. Preserve
the session's selection, observer, frame and epoch. Declare required
capabilities and separate read access from explicit changes. A tool can
run headless when its requirements are satisfied. Pass cancellation and
deadlines through the client. Avoid re-entering a blocked command queue
from a tool that the session is waiting for. A lost session or missing
capability returns a specific error. Keep a snapshot-only route for tools
that need no further calls.

At startup show a short interactive summary of selection and registration.
Report actual load events when observed, including delayed loads. Use the
same facts for module inspection and verbose details. Keep machine output
parseable and avoid starting a renderer or probing every module to populate
the summary. See [module delivery](../../reference/module-delivery.md#module-cli).

## Consequences

A launch profile chooses binaries, modules and trusted resources. A
program describes the route. A Python tool performs analysis. Providers
supply physical values and Ray implements drawing and reports observed
state. A useful experiment can contribute to several of these owners.

## Alternatives considered

Keeping a launcher per route duplicates profile selection. Embedding
Python expressions in command files would give ordinary saved routes
the privileges of installed code. A second language in Ray would also
exclude headless graph work.

## Acceptance

1. Compare the four prairie commands pasted, saved, restarted and launched
   with `--run`. Check the two destination addresses in order.
2. Compare the wind tool from the prompt and a file at one fixed snapshot.
   Replay a scalar, zero, an unknown field and a string containing a
   command separator. Check the dispatch count and the structured result.
3. Reject an escaping path, a symlink, a conflicting installed name and an
   oversized save. Cancel a tool during a program and check cleanup once.
4. Compare a partial profile and a full one. Check a graph-only tool with
   Ray absent, a denied change, and a renderer query before and after load.
   Parse every JSON record with startup reporting enabled.
