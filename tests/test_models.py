"""Unit tests for the pure logic in custom_components/brother_embroidery/models.py.

No Home Assistant test harness needed - these exercise plain Python against the
real captured JSON samples in tests/fixtures/.
"""

from __future__ import annotations

from _isolated_import import load_pure_module

_models = load_pure_module("models")
BrotherEmbroideryData = _models.BrotherEmbroideryData
should_refetch_embinfo = _models.should_refetch_embinfo
status_text = _models.status_text


def test_progress_percent_and_time_remaining(info_fixture, status_fixture, embstatus_fixture, embinfo_fixture):
    data = BrotherEmbroideryData(
        info=info_fixture,
        status=status_fixture,
        embstatus=embstatus_fixture,
        embinfo=embinfo_fixture,
    )
    # 11286 / 13807 * 100 = 81.7...
    assert data.progress_percent == 81.7
    # 44 - 37 = 7 minutes remaining
    assert data.time_remaining_min == 7
    assert data.current_stitch == 11286
    assert data.total_stitches == 13807
    assert data.running is True


def test_running_is_false_when_job_finished(info_fixture, embinfo_fixture):
    finished = BrotherEmbroideryData(
        info=info_fixture,
        embstatus={"currentstitch": 13807},
        embinfo=embinfo_fixture,
    )
    assert finished.running is False


def test_running_is_false_with_no_design_loaded(info_fixture):
    empty = BrotherEmbroideryData(info=info_fixture, embstatus={}, embinfo={})
    assert empty.running is False
    assert empty.progress_percent is None
    assert empty.time_remaining_min is None


def test_hoop_and_storage_from_status(info_fixture, status_fixture):
    data = BrotherEmbroideryData(info=info_fixture, status=status_fixture)
    assert data.hoop_width == 14.17
    assert data.hoop_height == 2.36
    assert data.storage_free == 198508544


def test_hoop_dimensions_none_when_no_hoop_reported(info_fixture):
    data = BrotherEmbroideryData(info=info_fixture, status={})
    assert data.hoop_width is None
    assert data.hoop_height is None


def test_status_text_known_code():
    assert status_text(30) == "stitching"


def test_status_text_ready_and_broken_thread():
    # Confirmed 2026-11-28 against Brother's own My Stitch Monitor app on a real
    # thread break: 62 while the app showed "Broken Thread", 12 once Nick cleared
    # it (app showed "Ready") but before pressing start again.
    assert status_text(62) == "broken thread"
    assert status_text(12) == "ready"


def test_status_text_codes_from_decompiled_app():
    # The full table from decompiling My Stitch Monitor's own status-code switch
    # (CommonUtilKt.getStatusModeWithStatus) - see the STATUS_CODES comment in
    # const.py. Not all of these have been seen on real hardware yet, but they are
    # not a guess either - they're read straight from the vendor's own code.
    assert status_text(40) == "waiting for thread change"
    assert status_text(50) == "finished"
    assert status_text(98) == "settings screen"
    assert status_text(70) == "machine error"
    assert status_text(99) == "machine error"


def test_status_text_unknown_code_falls_back_to_numeric():
    # A code genuinely absent from the decompiled table (not just one we haven't
    # personally observed yet) must never silently look like a known state.
    assert status_text(12345) == "Unknown (code 12345)"


def test_status_text_none_when_no_code():
    assert status_text(None) is None


def test_status_code_prefers_job_status_over_machine_status(info_fixture, status_fixture, embstatus_fixture):
    data = BrotherEmbroideryData(info=info_fixture, status=status_fixture, embstatus=embstatus_fixture)
    assert data.status_code == 30


def test_status_code_falls_back_to_machine_status_when_idle(info_fixture, status_idle_fixture):
    # No design loaded: /embstatus was a 503, so embstatus is {}. The sensor should
    # still show the machine-level status (13, "connected") instead of going blank.
    # "connected" per the decompiled app table, not "idle" - this integration's own
    # earlier guess before that table was known.
    idle = BrotherEmbroideryData(info=info_fixture, status=status_idle_fixture, embstatus={})
    assert idle.status_code == 13
    assert status_text(idle.status_code) == "connected"


def test_should_refetch_embinfo_first_fetch_always_true():
    assert should_refetch_embinfo(current_embinfoid=123, last_embinfoid=None, has_cache=False) is True


def test_should_refetch_embinfo_same_design_skips_refetch():
    assert (
        should_refetch_embinfo(current_embinfoid=123, last_embinfoid=123, has_cache=True)
        is False
    )


def test_should_refetch_embinfo_new_design_triggers_refetch():
    assert (
        should_refetch_embinfo(current_embinfoid=456, last_embinfoid=123, has_cache=True)
        is True
    )
