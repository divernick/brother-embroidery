# Brother Embroidery Machine

A Home Assistant custom integration for Brother embroidery/sewing machines that
expose their status over the local network - live stitch progress, design info, and
the in-progress stitch-out image, all with zero authentication.

Confirmed working against a **Brother PR1055X** ("Phoebe"). The protocol was found
by packet-capturing Brother's own **My Stitch Monitor** app rather than any published
documentation - see [`docs/api-reference.md`](docs/api-reference.md) for the full
endpoint reference, including what's still unknown (notably: no error/stop status
code - thread break, wiper error, etc. - has been observed yet).

Likely also works on other machines compatible with My Stitch Monitor (Brother's
Innov-is XP/XE/PR/BP series and similar), since the integration talks the same open
API that app does - not yet confirmed on a second machine.

## What this gives you

Per machine, as a single Home Assistant device:

- **Sensors:** current stitch, status, progress %, time remaining, total stitches,
  total time, total colors, hoop width/height, storage free
- **Binary sensor:** running (on while a design is loaded and not finished -
  this is the entity to build a "machine stopped" automation on top of)
- **Cameras:** the full design image, and the live in-progress stitch-out image

This integration only exposes entities - it deliberately has no built-in
notification/alerting logic. Build a "machine stopped" alert (or anything else) as a
normal Home Assistant automation on top of the entities above.

## Installing

Not yet in the HACS default store. Add as a custom repository in HACS:

1. HACS -> Integrations -> the three-dot menu -> Custom repositories
2. Add this repo's URL, category "Integration"
3. Install "Brother Embroidery Machine", restart Home Assistant
4. Settings -> Devices & Services -> Add Integration -> search "Brother Embroidery
   Machine", enter the machine's IP address

No account, password, or discovery is needed yet - just the machine's IP. (Brother's
own app discovers machines via an SNMP broadcast; auto-discovery here is a planned
follow-up, see `CLAUDE.md`.)

## Status

Confirmed working end-to-end against real hardware - a Brother PR1055X ("Phoebe")
and a second, different combo sewing/embroidery model ("Evie") - including a real
job started from scratch through Home Assistant's Marketplace, and a real thread
break handled correctly. The `status` code enum is fully known, read directly out
of Brother's own My Stitch Monitor Android app rather than guessed at; see
`docs/api-reference.md` for the full table and how it was obtained.
