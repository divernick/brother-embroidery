"""Constants for the Brother Embroidery Machine integration."""

from __future__ import annotations

DOMAIN = "brother_embroidery"
MANUFACTURER = "Brother"

DEFAULT_SCAN_INTERVAL = 10  # seconds - how often /embstatus is polled
STATUS_SCAN_INTERVAL = 60  # seconds - how often /status is refreshed

# Brother's `embstatus.status` / `status.status` code -> human-readable meaning.
# Two codes confirmed so far (see docs/api-reference.md, "What's still missing"):
# 30 (a clean, uninterrupted stitch run) and 13 (machine on, no design loaded -
# /embstatus and /embinfo both 503 in this state; label is inferred from that
# context, not from any Brother documentation). Thread-break, wiper-error,
# bobbin-out, color-change-wait, and "finished" codes are all still unknown. Add to
# this dict as real codes get observed; never guess one in. Anything not in this
# dict is reported with the numeric fallback below.
STATUS_CODES: dict[int, str] = {
    13: "idle",
    30: "stitching",
}

UNKNOWN_STATUS_TEMPLATE = "Unknown (code {code})"
