# brother-embroidery project context

A Home Assistant custom integration for Brother embroidery/sewing machines, started
2026-11-27 as a restructuring of a quick YAML package originally built in Nick's
private `home-assistant` config repo (see that repo's `CLAUDE.md` item 43/44 and
`docs/embroidery-machine-api.md` for the discovery narrative). Nick wants this
genuinely useful to other Brother-machine owners eventually, not just his own
dashboard - hence its own standalone, HACS-installable repo rather than living inside
his private config.

## Repo

GitLab project id 16 (`divernick/brother-embroidery`, https://gitlab.longofam.net/divernick/brother-embroidery), push mirror id 17 to `ssh.github.com:443`, authenticated by a write deploy key on the GitHub repo (`divernick/brother-embroidery`, **public**, so the Home Assistant Marketplace can install from it; confirmed with `gh` 2026-11-28). Push to GitLab only; GitHub is a read-only mirror. **Everything committed here, this file included, is published: no secrets, and nothing about the home network or accounts that should stay private.** Mirror confirmed working 2026-11-27 (`gh api repos/divernick/brother-embroidery/branches` showed the first commit landed).

## Decisions made

- **New standalone repo, not bundled into the home-assistant config repo** (Nick,
  2026-11-27) - needs to be independently installable (HACS custom repository) to
  ever be useful to others.
- **v1 ships with manual IP entry only, no auto-discovery** (Nick, 2026-11-27).
  Brother's own My Stitch Monitor app finds machines via a plain SNMP broadcast (see
  `docs/api-reference.md`), which isn't one of Home Assistant's built-in discovery
  protocols (zeroconf/SSDP/dhcp) - writing that is real, deliberately deferred work.
- **Multi-machine support from day one** (Nick, 2026-11-27) - each machine is its own
  config entry/device, keyed by the machine's `/info.serial` as the HA unique_id.
  Nick owns two Brother machines: "Phoebe" (PR1055X, embroidery-only, confirmed
  working) and a second combo sewing/embroidery machine also compatible with My
  Stitch Monitor (not yet tested against this integration).
- **No notification/alerting logic lives in the integration** - it only exposes
  entities (sensor/binary_sensor/camera per device). A "machine stopped" alert is a
  regular Home Assistant automation built on `binary_sensor.*_running`, same
  architecture as the original YAML package's `embroidery_machine_stalled`
  automation, just pointed at this integration's entities instead.
- **Domain:** `brother_embroidery`. Named descriptively rather than model-locked
  (`brother_pr1055x` etc.) since a second machine already exists. One naming
  caution for if this is ever submitted to the official HACS default store (not just
  kept as a custom repository): using "Brother" in a technical slug is unlikely to
  be an issue in practice (see precedent: `tplink`, `samsungtv`, `lennoxs30` already
  in this same household's HA instance) but hasn't been tested against HACS's actual
  submission review.
- **Pure logic split out into `models.py`, with zero Home Assistant imports**
  (2026-11-27) - specifically so the progress/time-remaining/caching computations
  could be unit-tested without installing the full `homeassistant` package or
  `pytest-homeassistant-custom-component`. `tests/_isolated_import.py` loads it
  directly via `importlib`, registering fake parent packages in `sys.modules` first,
  so importing it doesn't execute `custom_components/brother_embroidery/__init__.py`
  (which does need real Home Assistant).
- **Coordinator fetches `/embstatus` every 10s, `/embinfo` only when its `embinfoid`
  changes, and `/status` every 60s** - all merged into one `BrotherEmbroideryData`
  snapshot per update, computed once rather than duplicated per-entity (the original
  YAML package had the same `if unavailable/unknown` guard copy-pasted across three
  separate template sensors).
- **Cameras fetch on demand, not on the coordinator's timer** - `camera.py`'s two
  entities call `/embimage`/`/embprogimage` directly through the same API client
  rather than using HA's `generic` camera platform pointed at a raw URL, so they
  share the coordinator's session/verify_ssl handling instead of opening a second,
  uncoordinated polling path.
- **LICENSE: MIT** - Nick's default assumption when asked, not an explicit request;
  easy to change later if he wants something else.

## Build/test quirks

- **Testing without full Home Assistant:** `tests/test_models.py` covers
  `models.py`'s pure logic (progress %, time remaining, the `embinfoid`-change
  caching decision, the status-code fallback) with plain `pytest` - no Home
  Assistant install needed for these, they run in milliseconds.
- **Confirmed the real integration code actually imports correctly** (2026-11-27):
  installed the real `homeassistant` PyPI package (plus `numpy` and `PyTurboJPEG`,
  both pulled in transitively by `homeassistant.components.camera`) into a local
  `.venv` and successfully imported every module (`const`, `models`, `api`,
  `coordinator`, `config_flow`, `sensor`, `binary_sensor`, `camera`) against real Home
  Assistant classes - catches import-path/API-signature mistakes that plain syntax
  checking can't. A harmless `RuntimeError`/warning about a missing native
  `libturbojpeg` library prints during this but doesn't block the import; real
  HAOS installs don't need `PyTurboJPEG`'s native lib for this integration's own
  code to work, it's purely a transitive import-time dependency of HA's own camera
  component.
- **Not yet runnable: `pytest-homeassistant-custom-component`-based config_flow/
  coordinator integration tests** (e.g. actually exercising
  `BrotherEmbroideryConfigFlow.async_step_user`'s abort-on-duplicate-serial
  behavior end-to-end, or `BrotherEmbroideryCoordinator._async_update_data` against
  a mocked `aiohttp` session). That package pins its own Home Assistant version and
  pulls in a much larger test-only dependency set; not installed in this pass given
  time/size tradeoffs. The config flow and coordinator were reviewed by hand and the
  modules import cleanly against real HA (see above), but their actual runtime
  behavior (the unique_id/abort flow, the live update loop) is unverified by
  automated tests - flagging this honestly rather than pretending otherwise.
- **First real-hardware test (2026-11-28) found and fixed a real bug:** adding
  Phoebe through the Marketplace-installed integration failed with "Couldn't reach
  the machine at that address, or it didn't respond the way this integration
  expects" (the `cannot_connect` string). The machine itself was reachable (`curl -k`
  to `/info` from a Mac on the same LAN worked fine) - the bug was Home Assistant's
  default aiohttp cipher list, not the device or the network. Reproduced directly
  with a standalone aiohttp script using `homeassistant.util.ssl.client_context_no_verify`:
  `PYTHON_DEFAULT` cipher list → `ClientConnectorSSLError: [SSL: TLS_ALERT_HANDSHAKE_FAILURE]`;
  `SSLCipherList.INTERMEDIATE` → works. See `docs/api-reference.md` for the TLS
  details (2048-bit RSA cert, SHA-1 signature, static-RSA cipher suite - an old
  embedded httpd Python's default cipher list excludes). **Fixed** by passing
  `ssl_cipher=SSLCipherList.INTERMEDIATE` to `aiohttp_client.async_get_clientsession()`
  in both `__init__.py` and `config_flow.py`. All 10 existing `models.py` tests still
  pass and all 8 modules still import cleanly against real HA; not yet re-tested
  against the actual machine through the Marketplace UI (that's Nick's next step).
- **Second real-hardware bug, same session (2026-11-28):** after the TLS fix, the
  config flow succeeded but setup then retried forever with "GET /embstatus failed:
  503, message='Service Temporarily Unavailable'". Confirmed via direct `curl -k`
  that `/embstatus` and `/embinfo` both 503 (plain httpd error page, not JSON)
  whenever the machine has no design loaded, while `/info` and `/status` stay 200 -
  a real, previously-unknown API behavior, not a bug in the machine or the network.
  Also found `/status.status` reports **13 while idle** (distinct from the known
  `30` "stitching"), which `STATUS_CODES` now includes. **Fixed:** `api.py`'s
  `_get_json_or_no_job()` maps a 503 on those two endpoints to `{}` instead of
  raising; `coordinator.py` skips the `/embinfo` refetch attempt entirely when
  there's no `embinfoid`; `models.py`'s `status_code` falls back to
  `/status.status` when `/embstatus` is empty so the sensor doesn't go blank
  between jobs. 12/12 tests pass (2 new, covering the idle fallback), all 8 modules
  still import cleanly, and the fixed `api.py` was re-run end-to-end against the
  real machine in its idle state (confirmed `{}` with no exception). See
  `docs/api-reference.md` for the full endpoint-by-state writeup.
- **Confirmed working end-to-end against real hardware (2026-11-28):** Nick started
  a real job on Phoebe through the Marketplace-installed integration and all
  entities populated correctly: `sensor.phoebe` (Current stitch) `581`,
  `sensor.phoebe_2` (Status) `stitching`, `sensor.phoebe_3` (Progress) `4.0%`,
  `sensor.phoebe_4` (Time remaining) `44 min`, `sensor.phoebe_5` (Total stitches)
  `14406`, `sensor.phoebe_7` (Total colors) `5`, `binary_sensor.phoebe` (Running)
  `on`. Both real-hardware bugs (TLS cipher, idle-state 503s) and the entity-naming
  bug are fully resolved. A `v0.2.0` git tag exists, but **nothing is released yet**: there
  is no GitHub Release (Nick, 2026-11-28).
- **Second machine ("Evie") confirmed compatible (2026-11-28):** added successfully
  after Nick woke it up - it was asleep/in a power-saving mode, which is why the
  config flow failed with the same generic "cannot_connect" error as Phoebe's
  original TLS bug (a sleeping machine doesn't answer `/info` at all; this wasn't
  the TLS cipher issue or a protocol difference). Confirms the integration is
  genuinely generic, not hardcoded to the PR1055X: Evie reports `model: 62` (vs.
  Phoebe's `52`), a real different model, and all entities (current stitch, hoop
  width/height, progress, design image, etc.) came up correctly named under its own
  device, area "Sewing Studio". **New prerequisite for the config flow, worth
  documenting for others:** the machine must be awake, not just powered on - check
  this before assuming a `cannot_connect` is a bug.
- **Two more status codes confirmed, directly against Brother's own app
  (2026-11-28):** Nick had a real thread break on Phoebe mid-job and watched My
  Stitch Monitor and this integration's dashboard side by side as he worked through
  it. The app showed "Broken Thread" while `sensor.phoebe_2` read `Unknown (code
  62)`; once he cleared the jam (but before pressing start again) the app showed
  "Ready" and the code was `12`. Added both to `STATUS_CODES` (`62`: "broken
  thread", `12`: "ready" - a paused-with-design-loaded state, distinct from `13`'s
  "idle, no design at all"). Also saw `11` on Evie the whole time it sat idle with
  no job loaded - likely that model's version of `13`, but left out of
  `STATUS_CODES` since it wasn't cross-checked against the app the way `12`/`62`
  were; never guess one in. No code change was needed to *handle* the break
  correctly - `binary_sensor.phoebe` (Running) already went `off` exactly as
  designed the moment the stitch count stopped advancing, regardless of the status
  code, which is the whole reason that entity (not the status text) is the one to
  automate on. `v0.2.0` stays unreleased for now at Nick's request - he wanted a
  real captured status code in the release notes before cutting it, and now there
  are two.
- **The full `status` code enum obtained by decompiling Brother's own app
  (2026-11-28).** Nick's idea: Claude Desktop suggested the Android app's code
  almost certainly has a code-to-text lookup table bundled in it, since the app has
  to turn each code into a message somehow. Confirmed: pulled the My Stitch
  Monitor APK off the Office tablet with `adb` (`adb shell pm path
  com.brother.ph.brmystitchmonitor`, then `adb pull`; required getting the tablet
  out of Kiosk Satellite's lock first - the "5 or 7 fast taps" exit gesture worked)
  and decompiled it with `jadx` (`brew install jadx`). Found the exact mapping in
  `com.brother.ph.monitor.common.CommonUtilKt.getStatusModeWithStatus(int)` - see
  `docs/api-reference.md` and the `STATUS_CODES` comment in `const.py` for the full
  table and what's cross-checked live (`12`/`62`) versus read from the decompiled
  table only (everything else). This also means the earlier "idle" guess for `13`
  was wrong - it's really the switch's default case, labeled "connected" in the
  app's own strings, not an explicit code. No further status-code archaeology is
  needed unless a future app/firmware update changes the table.
  **Live-confirmed on HA itself the same day:** Nick forced the Marketplace update
  (bypassing the usual Release-detection gap, see below) and restarted HA, then let
  Phoebe hit a real second broken thread - `sensor.phoebe_2` correctly read "broken
  thread"; after he canceled the stitch, it correctly switched to "connected" (the
  corrected label replacing the old wrong "idle" guess). Both the cross-checked and
  the decompiled-only labels are now validated live, not just in theory.

47. **Icon added, and a wrong assumption corrected along the way (2026-11-28).**
    Built a simple original flat-SVG icon (machine arm, spool + thread, needle
    piercing an embroidery hoop - deliberately not imitating Brother's own
    branding/colors, same trademark caution as the domain-naming note above) with
    `rsvg-convert` (`brew install librsvg`), committed as `icon.svg`/`icon.png` at
    the repo root for HACS/Marketplace's own catalog listing. Initially told Nick
    the *device tile* icon (Settings > Devices & Services) would need a PR to the
    separate community `home-assistant/brands` repo - **wrong**, corrected after
    Nick reported no icon change post-update: since HA 2026.3, a custom integration
    can ship its own brand images directly inside its own folder,
    `custom_components/brother_embroidery/brand/{icon.png,icon@2x.png,...}` (also
    supports `logo.png`/`dark_icon.png`/`dark_logo.png`/`@2x` variants, none added
    yet), no manifest change needed, local images take priority over the CDN.
    Added `brand/icon.png` (256) and `brand/icon@2x.png` (512) there. Not yet
    confirmed whether this needs a full HA restart to show (code-folder changes
    generally do, per the Python-import discussion elsewhere in this file) -
    Nick's next update+restart will confirm.

48. **Hoop width/height were off by 10x - machine reports tenths of a millimeter,
    not whole millimeters (2026-11-29, v0.2.1).** Found while fixing Nick's Sewing
    Studio dashboard to show hoop dimensions in inches: naively converting the raw
    `mm`-labeled sensor value to inches gave an absurd ~117in-wide hoop for Evie.
    Cross-checked `/info.features.embwidth`/`embheight` (3600/2000 for Phoebe)
    against the PR1055X's real published max embroidery field, 14.17in x 7.87in
    (360mm x 200mm) - `3600/254 = 14.17`, `2000/254 = 7.87` (254 = 10 *
    25.4mm-per-inch) - confirming the raw numbers are deci-millimeters everywhere
    in this API (`/status.hoop.width`/`height` too, same device/firmware family).
    Fixed `models.py`'s `hoop_width`/`hoop_height` properties to convert raw/254
    straight to inches, and changed `sensor.py`'s `native_unit_of_measurement`
    from `"mm"` to `"in"` for both (deliberately no `device_class: distance` - that
    would make HA auto-convert using the instance's unit system, which for
    imperial picks miles for a `distance` device class, not inches). Tests updated
    (`test_hoop_and_storage_from_status` now expects 14.17/2.36 instead of
    3600/600); `docs/api-reference.md` documents the conversion. Not yet confirmed
    against the second machine's actual physical hoop with a tape measure - only
    cross-checked against Brother's spec sheet and internal consistency between
    `/info` and `/status`.

## Open items

1. ~~Install this on Nick's HAOS instance... confirm entities populate correctly.~~
   Done 2026-11-28 - confirmed working against a real running job (see "Build/test
   quirks" above). Installed via the built-in Marketplace (HA 2026.11 replaced HACS)
   using the public GitHub mirror, not GitLab directly - Marketplace only reads
   public GitHub repos.
2. Back in the `home-assistant` repo: extract `embroidery_machine_stalled` out of
   `config/packages/embroidery_machine.yaml` into its own automation file pointed at
   this integration's real entity_ids (`sensor.phoebe` etc. - see above), update the
   four stale references in `config/dashboards/sewing-studio.json`, delete that YAML
   package, and update that repo's `CLAUDE.md` item 43 to point here instead.
3. ~~Test against the second (combo sewing/embroidery) machine~~ Done 2026-11-28 -
   confirmed working ("Evie", model 62). See "Build/test quirks" above.
4. SNMP auto-discovery fast-follow, now that the manual-entry flow is confirmed
   working for real.
5. `pytest-homeassistant-custom-component`-based tests for config_flow.py/
   coordinator.py, if/when this gets closer to a real HACS submission.
6. ~~Not released yet~~ First formal release cut 2026-11-29 (Nick: "produce a
   formal release"), after Nick asked to share the repo and the README was cleaned
   up for public consumption (compatibility claim and full entity/status-code
   tables kept, the packet-capture/decompile backstory and docs/CLAUDE.md pointers
   removed - readers need to know it works, not how that was found). Released via
   `gh release create v0.2.1` targeting `main` directly (bypasses the GitLab
   push-mirror's known tag-sync gap, see repo item/README git history) -
   https://github.com/divernick/brother-embroidery/releases/tag/v0.2.1. Tag the
   next real fix the same way (bump `manifest.json`'s `version`, `gh release
   create`) - Marketplace appears to key update detection off Releases rather than
   bare commits to `main`.
