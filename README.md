# Brother Embroidery Machine

A Home Assistant custom integration for Brother embroidery/sewing machines that
expose their status over the local network - live stitch progress, design info, and
the in-progress stitch-out image, all with zero authentication.

## What machines this works with

Brother doesn't publish this API - it was found by packet-capturing Brother's own
**My Stitch Monitor** app (the official companion app for monitoring a job's
progress from your phone), not from any written documentation. That app is the
best way to guess compatibility yourself: **if your machine works with My Stitch
Monitor, it should work with this integration** too, since they both talk to the
same open local endpoint on the machine.

Confirmed working against real hardware:

- **Brother Entrepreneur Pro (PR1055X)** - a 10-needle embroidery-only machine
- **Brother Luminaire** - a combo sewing/embroidery/quilting machine (a genuinely
  different model/firmware family from the Entrepreneur Pro, confirmed compatible
  without any protocol changes)

Likely also works on other machines in Brother's My Stitch Monitor-compatible
lineup (the Innov-is XP/XE/PR/BP series and similar) - not yet confirmed beyond
the two machines above, but there's no reason to expect otherwise since the
protocol itself hasn't needed to change between two quite different machines.

See [`docs/api-reference.md`](docs/api-reference.md) for the full endpoint
reference and how it was reverse-engineered.

## What this gives you

Per machine, as a single Home Assistant device:

### Sensors

| Entity | Meaning |
| --- | --- |
| **Current stitch** | How many stitches into the current design the machine has sewn so far. Climbs live while stitching; the raw counter the machine itself tracks. |
| **Status** | The machine's current human-readable status - see the full table below. This is the entity to trigger automations off of for a *specific* condition (e.g. only "broken thread", not any stoppage). |
| **Progress %** | `current stitch / total stitches`, as a percentage. Only available while a design with known totals is loaded (see note under Total stitches). |
| **Time remaining** | Estimated minutes left in the current job (`total time - elapsed time`), from the design's own stitch-per-minute rate. Only available under the same conditions as Progress %. |
| **Total stitches** | Total stitch count for the currently loaded design. **Not every machine/workflow reports this** - on at least one combo machine (manual thread-change workflow) this stays unavailable even with a job actively running; if it's missing on your machine, Progress % and Time remaining will be too, but Current stitch still works. |
| **Total time** | Estimated total time (minutes) for the currently loaded design, at the machine's stitching speed. Same availability caveat as Total stitches. |
| **Total colors** | Number of distinct thread colors in the currently loaded design. Same availability caveat as Total stitches. |
| **Hoop width / Hoop height** | The currently mounted hoop/frame's dimensions, in inches. |
| **Storage free** | Free space (bytes) on the machine's internal storage/media. |

### Binary sensor

| Entity | Meaning |
| --- | --- |
| **Running** | On while a design is loaded and the stitch count hasn't yet reached the total - i.e. a job is actively in progress. Goes off the moment the machine stops advancing for *any* reason (finished, thread break, bobbin out, a manual color-change pause, powered off, etc.) without needing to know which status code caused it. This is the entity to build a general "machine stopped, go check on it" automation on; use the Status sensor instead if you want to react to one specific cause. |

### Cameras

| Entity | Meaning |
| --- | --- |
| **Design** | A snapshot of the full design that's loaded, as a reference image. |
| **Progress image** | A live snapshot of the in-progress stitch-out, updated as the machine sews. |

Both are fetched on demand (not continuously streamed/polled), and both go
missing/blank whenever no design is currently loaded - that's expected, not a bug.

This integration only exposes entities - it deliberately has no built-in
notification/alerting logic. Build a "machine stopped" alert (or anything else) as a
normal Home Assistant automation on top of the entities above.

## Status values

The Status sensor's text comes from Brother's own status code table (recovered by
decompiling My Stitch Monitor's Android app - see
[`docs/api-reference.md`](docs/api-reference.md) for exactly how, and which of
these are only decoded from that table vs. also confirmed live against real
hardware). Useful for triggering an automation off a specific condition instead of
just "stopped":

| Status text | Meaning |
| --- | --- |
| `ready` | Powered on, no job running, ready to start. |
| `connected` | Powered on and connected, machine idle (the default/fallback state). |
| `stitching` | Actively embroidering. |
| `waiting for thread change` | Paused for a manual thread/color change. |
| `paused` | Job paused (not a thread-change pause). |
| `finished` | Current design completed. |
| `broken thread` | Thread break detected - the machine has stopped and needs attention. |
| `machine error` | A general machine error occurred. |
| `settings screen` | The machine's own panel is in a menu/settings screen, not sewing. |
| `Unknown (code N)` | A status code not yet seen/decoded - please open an issue with the code number if you hit one of these. |

## Installing

Not yet in Home Assistant's default Marketplace/HACS store. Add it as a custom
repository:

- **HA 2026.11 and later (built-in Marketplace, replaced HACS):** Settings ->
  Marketplace -> the three-dot menu -> "Add from link" -> paste this repo's GitHub
  URL. Marketplace only reads **public** GitHub repos, not GitLab or private repos.
- **Older HA with HACS:** HACS -> Integrations -> the three-dot menu -> Custom
  repositories -> add this repo's URL, category "Integration".

Then either way:

1. Install "Brother Embroidery Machine", restart Home Assistant (a plain
   integration reload isn't enough after an update - Python's own module cache
   needs a real restart to pick up changed code).
2. Settings -> Devices & Services -> Add Integration -> search "Brother Embroidery
   Machine", enter the machine's IP address.

No account, password, or discovery is needed yet - just the machine's IP. (Brother's
own app discovers machines via an SNMP broadcast; auto-discovery here is a planned
follow-up, see `CLAUDE.md`.)

## Status

Confirmed working end-to-end against real hardware - a Brother Entrepreneur Pro
(PR1055X, "Phoebe") and a Brother Luminaire ("Evie") - including a real job started
from scratch through Home Assistant, and a real thread break handled correctly.
The `status` code enum above is fully known, read directly out of Brother's own My
Stitch Monitor Android app rather than guessed at; see `docs/api-reference.md` for
the full table and how it was obtained.
