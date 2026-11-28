"""Pure data/logic for the Brother Embroidery Machine integration.

Deliberately has no Home Assistant imports. Everything here is plain Python so it can
be unit-tested directly, without needing a Home Assistant test harness installed -
the actual network calls and HA wiring live in api.py/coordinator.py instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .const import STATUS_CODES, UNKNOWN_STATUS_TEMPLATE


def should_refetch_embinfo(
    current_embinfoid: int | None, last_embinfoid: int | None, has_cache: bool
) -> bool:
    """Decide whether /embinfo (the ~9.6KB design payload) needs refetching.

    Only true when the design actually changed (embinfoid differs) or nothing has
    been fetched yet - avoids re-pulling the same payload on every 10s /embstatus poll.
    """
    return not has_cache or current_embinfoid != last_embinfoid


def status_text(code: int | None) -> str | None:
    """Translate a raw status code using the known-so-far STATUS_CODES map."""
    if code is None:
        return None
    return STATUS_CODES.get(code, UNKNOWN_STATUS_TEMPLATE.format(code=code))


@dataclass
class BrotherEmbroideryData:
    """One coherent snapshot of everything the entity platforms need."""

    info: dict[str, Any]
    status: dict[str, Any] = field(default_factory=dict)
    embstatus: dict[str, Any] = field(default_factory=dict)
    embinfo: dict[str, Any] = field(default_factory=dict)

    @property
    def current_stitch(self) -> int | None:
        return self.embstatus.get("currentstitch")

    @property
    def total_stitches(self) -> int | None:
        return self.embinfo.get("totalstitches")

    @property
    def status_code(self) -> int | None:
        """Job status when a design is loaded, else the machine-level status.

        /embstatus.status (job-level, e.g. 30 "stitching") takes priority; when no
        design is loaded /embstatus is empty, so this falls back to /status.status
        (machine-level, e.g. 13 "connected") so the sensor doesn't just go blank
        between jobs.
        """
        code = self.embstatus.get("status")
        if code is None:
            code = self.status.get("status")
        return code

    @property
    def status_text(self) -> str | None:
        return status_text(self.status_code)

    @property
    def running(self) -> bool:
        """True once a design is loaded and not yet finished.

        Finishing a job normally also stops the stitch count from advancing, so this
        guards against treating a completed job as a stall.
        """
        cur = self.current_stitch
        tot = self.total_stitches
        return cur is not None and tot is not None and tot > 0 and 0 <= cur < tot

    @property
    def progress_percent(self) -> float | None:
        cur = self.current_stitch
        tot = self.total_stitches
        if cur is None or not tot:
            return None
        return round(cur / tot * 100, 1)

    @property
    def time_remaining_min(self) -> int | None:
        total_time = self.embinfo.get("totaltime")
        elapsed = self.embstatus.get("currenttime")
        if total_time is None or elapsed is None:
            return None
        return max(round(total_time - elapsed), 0)

    @property
    def hoop_width(self) -> int | None:
        return (self.status.get("hoop") or {}).get("width")

    @property
    def hoop_height(self) -> int | None:
        return (self.status.get("hoop") or {}).get("height")

    @property
    def storage_free(self) -> int | None:
        return (self.status.get("storage") or {}).get("free")
