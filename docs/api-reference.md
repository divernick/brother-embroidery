# Brother embroidery/sewing machine - local API reference

This is the API this integration talks to. It isn't published anywhere by Brother -
found by packet-capturing Brother's own **My Stitch Monitor** app: `rvictl` mirrored
an iPhone/iPad's USB traffic to a Mac, which showed the discovery step in cleartext
(plain SNMP); a temporary mitmproxy certificate trusted on the phone then decrypted
the HTTPS status/image traffic, removed again afterward. (Full narrative, specific to
the first machine this was tried against - a Brother PR1055X named "Phoebe" - lives
in the `home-assistant` repo's `docs/embroidery-machine-api.md` and `CLAUDE.md` item
43; this document is the implementation-facing version that evolves with the code.)

There are **two unrelated interfaces** on these machines. This integration only uses
the first.

## 1. The open status/image API (port 443, no authentication at all)

Every request below was sent and answered with **no `Authorization` header, no
cookie, no token** - just a self-signed TLS cert, hence `verify_ssl` defaults to off
in the config flow.

**TLS cipher quirk (found 2026-11-28, against real hardware):** the embedded
server's TLS 1.2 handshake only works with Home Assistant's `intermediate` cipher
list (`homeassistant.util.ssl.SSLCipherList.INTERMEDIATE`), not the Python/aiohttp
default. With the default cipher list, `aiohttp` fails with
`ClientConnectorSSLError: [SSL: TLS_ALERT_HANDSHAKE_FAILURE]` even with
`verify_ssl=False` - disabling certificate verification doesn't touch cipher
negotiation, and the machine's cert (2048-bit RSA, `sha1WithRSAEncryption`
signature, issued with a `Not After` of 2049) points at an old embedded httpd that
likely only offers legacy, non-ECDHE cipher suites Python's default list excludes.
Confirmed via a direct `openssl s_client` handshake (TLSv1.2,
`AES256-GCM-SHA384` - a static-RSA suite, no forward secrecy) and reproduced/fixed
with a standalone aiohttp script before patching the integration. Both
`__init__.py` and `config_flow.py` now pass `ssl_cipher=SSLCipherList.INTERMEDIATE`
to `aiohttp_client.async_get_clientsession()`. `insecure` also works but is broader
than needed; `modern` does not work (ECDHE-only, which this device doesn't offer).

### Discovery (not implemented yet - see "What's not built yet" below)

My Stitch Monitor finds machines with a plain **SNMP** broadcast, not anything
Brother-specific:

```
GetRequest  <phone>:50805 -> <broadcast>:161   (standard SNMP port)
  OIDs requested: .1.3.6.1.2.1.1.5.0  .1.3.6.1.2.1.1.6.0  .1.3.6.1.2.1.2.2.1.6.1
                  .1.3.6.1.2.1.25.3.2.1.3.1  .1.3.6.1.4.1.2435.2.4.3.1240.5.2.3.0

GetResponse <machine>:161 -> <phone>:50805
  .1.3.6.1.2.1.1.5.0                    = "52;2;1;1.80"        (sysName)
  .1.3.6.1.2.1.1.6.0                    = "Phoebe"             (sysLocation - the machine's own name)
  .1.3.6.1.2.1.2.2.1.6.1                 = <MAC address>
  .1.3.6.1.2.1.25.3.2.1.3.1              = "brother sewing"    (hrDeviceDescr)
  .1.3.6.1.4.1.2435.2.4.3.1240.5.2.3.0   = <machine's own IP>  (Brother's own enterprise OID)
```

### `GET /info` - machine identity (static; fetched once at setup, never polled again)

```json
{ "model": 52, "type": 2, "oem": 1, "version": "1.80", "machine-id": "5251602801",
  "serial": "L1B534869", "name": "Phoebe",
  "apis": { "pedxml": { "version": 1 }, "monitoring": { "version": 0, "previewresolution": 2088 },
            "monitoringpr": { "version": 1, "previewresolution": 2088 },
            "camera": { "version": 0, "hoopresolution": 2203 }, "streaming": { "version": 1 } },
  "link": { "version": 1 },
  "features": { "embwidth": 3600, "embheight": 2000, "needles": 10, "postsize": 5000000 } }
```

`serial` is used as the config entry's `unique_id`. The `apis` block advertises a
`camera` API and a `streaming` API separate from the still-image endpoints below -
possibly a live feed. Not explored or used by this integration yet.

### `GET /status` - machine-level state (polled every 60s)

```json
{ "emb": 2, "linkstatus": 0,
  "storage": { "capacity": 209559552, "free": 198508544 },
  "hoop": { "type": 143, "width": 3600, "height": 600 },
  "status": 13 }
```

Two values confirmed so far: `30` while a job captured this API, and **`13` while
the machine is powered on with no design loaded** (found 2026-11-28, see the
`/embstatus` 503 behavior below) - labeled `"idle"` in `STATUS_CODES`, inferred from
context rather than Brother documentation.

### `GET /embstatus` - live job progress (polled every 10s)

```json
{ "id": 1027204410, "embinfoid": 1027204410, "status": 30,
  "currentstitch": 11286, "currenttime": 37, "stoptime": 7,
  "reservestop": false, "color": 46, "x": 112, "y": 140 }
```

- `currentstitch` drives `sensor.*_current_stitch`, `sensor.*_progress_percent`, and
  `binary_sensor.*_running`.
- `status` drives `sensor.*_status` via the `STATUS_CODES` map in `const.py`,
  falling back to `/status.status` when no job is loaded (see below); codes `30`
  ("stitching") and `13` ("idle") are known so far.
- `currenttime` is treated as elapsed minutes (best guess, used for
  `sensor.*_time_remaining` alongside `embinfo.totaltime`); not confirmed against the
  app's own UI.
- `embinfoid` is what the coordinator watches to decide whether to refetch `/embinfo`.

**No design loaded (found 2026-11-28, against real hardware):** with the machine
powered on but nothing stitching, `/embstatus` and `/embinfo` both return a plain
HTTP **503 "Service Temporarily Unavailable"** (an httpd-generated error page, not
JSON), while `/info` and `/status` keep answering 200 the whole time. The
integration's `api.py` treats a 503 on these two endpoints specifically as "no
active job" and returns `{}` rather than raising - the first version of this
integration treated it as a connectivity failure and got stuck in a setup-retry
loop against real hardware until this was found. `models.py`'s `status_code` falls
back to `/status.status` in this state so the status sensor doesn't just go blank
between jobs.

### `GET /embinfo` - full design metadata (~9.6 KB; only refetched when `embinfoid` changes)

```json
{ "totaltime": 44, "totalstitches": 13807, "totalcolors": 5, "spm": 550,
  "colors": [ { "code": 900, "name": "BLACK", "stitches": 4969, "pause": false, ... }, ... ] }
```

`colors[].pause` was `false` on every entry seen so far (a 5-color design fit
entirely within the machine's 10 needle bars, so it never needed a manual rethread).
A design with more colors than needle bars would presumably set this `true` on the
colors that need one - not confirmed, not surfaced as an entity yet.

### `GET /embimage` / `GET /embprogimage` - JPEG images

Full design preview and the live in-progress stitch-out. Backs `camera.*_design` and
`camera.*_progress_image`, fetched on demand (not polled on the coordinator's timer).

### `POST /pushnotify`

A local heartbeat/push-registration call the app makes alongside `/embstatus`. Not
used by this integration.

## 2. The separate debug console (not used, don't bother)

The same host also answers on `/cgi-bin/` and `/cgi/`, gated by HTTP Digest auth
(realm `"HttpdDebug"`, server `debut/1.20` - a Brother embedded httpd shared across
many printer/scanner/label-maker lines). It's unrelated to anything My Stitch Monitor
does and isn't needed for this integration - the open API above already has
everything, with no authentication required.

## What's not built yet

- **The `status` code enum - partially filled in (2026-11-28).** Four codes
  confirmed so far: `30` "stitching", `13` "idle" (no design loaded, inferred from
  context), and - confirmed directly against Brother's own My Stitch Monitor app on
  a real thread break - `62` "broken thread" and `12` "ready" (design still loaded,
  paused, waiting for the operator to press start again; distinct from `13`'s "no
  design at all"). Still unknown: bobbin-out, color-change-wait, a "finished"
  code, and `11`, seen once on Evie while idle with no job loaded (likely that
  model's equivalent of `13`, but not yet confirmed against its own app the way
  `12`/`62` were, so it's deliberately left out of `STATUS_CODES` rather than
  guessed in). **If you hit a new one:** check `sensor.*_status`'s state at that
  moment (it'll show `Unknown (code N)` for anything not yet in `STATUS_CODES`),
  check what Brother's own app calls it if you can, and open an issue - that's how
  this dict grows.
- **SNMP auto-discovery.** The config flow is manual-IP-entry only for now. Adding a
  discovery step that broadcasts the SNMP query above and lists found machines is a
  planned follow-up, not blocking current use.
- **A second machine ("Evie", model `62` - coincidentally the same number as the
  "broken thread" status code, unrelated) is confirmed compatible** (2026-11-28).
  Only needed waking up from a sleep mode; no protocol differences found.
