"""Constants for the Brother Embroidery Machine integration."""

from __future__ import annotations

DOMAIN = "brother_embroidery"
MANUFACTURER = "Brother"

DEFAULT_SCAN_INTERVAL = 10  # seconds - how often /embstatus is polled
STATUS_SCAN_INTERVAL = 60  # seconds - how often /status is refreshed

# Brother's `embstatus.status` / `status.status` code -> human-readable meaning.
# Confirmed so far (see docs/api-reference.md, "What's still missing"):
# - 30 "stitching" - a clean, uninterrupted stitch run.
# - 13 "idle" - machine on, no design loaded (/embstatus and /embinfo both 503 in
#   this state); inferred from that context, not from Brother documentation.
# - 62 "broken thread" and 12 "ready" - confirmed directly against Brother's own
#   My Stitch Monitor app (2026-11-28): Nick watched the app and this integration's
#   dashboard side by side on a real thread break. The app showed "Broken Thread"
#   while the code was 62; once Nick cleared the jam (but before pressing start
#   again) the app showed "Ready" and the code was 12 - so 12 means paused/ready to
#   resume with a design still loaded, not the same as the no-job "idle" (13).
# Bobbin-out, color-change-wait, and "finished" codes are all still unknown. Add to
# this dict as real codes get observed; never guess one in. Anything not in this
# dict is reported with the numeric fallback below.
STATUS_CODES: dict[int, str] = {
    12: "ready",
    13: "idle",
    30: "stitching",
    62: "broken thread",
}

UNKNOWN_STATUS_TEMPLATE = "Unknown (code {code})"
