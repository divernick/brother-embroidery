"""Constants for the Brother Embroidery Machine integration."""

from __future__ import annotations

DOMAIN = "brother_embroidery"
MANUFACTURER = "Brother"

DEFAULT_SCAN_INTERVAL = 10  # seconds - how often /embstatus is polled
STATUS_SCAN_INTERVAL = 60  # seconds - how often /status is refreshed

# Brother's `embstatus.status` / `status.status` code -> human-readable meaning.
#
# This full table (2026-11-28) comes from decompiling Brother's own My Stitch
# Monitor Android app (package com.brother.ph.brmystitchmonitor, version 2.1.5,
# versionCode 34 - pulled from a device via `adb` and read with `jadx`, done for
# interoperability with the machine's own already-open local API, same spirit as
# the rest of this integration). The exact logic lives in
# `com.brother.ph.monitor.common.CommonUtilKt.getStatusModeWithStatus(int)`: a
# nested switch mapping each raw code to a `SewingStatusMode` enum, each of which
# names a string resource. This is as authoritative as it gets short of Brother's
# own written docs (which don't exist publicly) - it's the literal algorithm the
# official app runs, not an inference from behavior.
#
# 12 and 62 were ALSO cross-checked live: Nick watched the app and this
# integration's dashboard side by side during a real thread break on Phoebe - the
# app showed "Broken Thread" at 62, then "Ready" at 12 once he cleared the jam but
# before pressing start again. 11 and 13 were each observed once (Evie idle, Phoebe
# idle) and match what the decompiled table predicts. The rest (10, 40, 41, 42, 50,
# 60, 61, 70, 98, 99) come from the table only - not yet seen on real hardware, but
# not a guess either.
#
# Notably, 13 isn't an explicit case in the switch at all - any code the switch
# doesn't recognize falls through to its default, `WAITING`, whose string is
# "Connected" (not "idle" - that was this integration's own earlier guess before
# the table was known, and this corrects it). A future app/firmware update could
# change this table; if a code here stops matching reality, trust the real device
# over this comment.
STATUS_CODES: dict[int, str] = {
    10: "ready",  # READY_XP_EMB
    11: "ready",  # READY_XP_EMB - seen on Evie while idle
    12: "ready",  # READY_PR - seen on Phoebe, cross-checked against the app
    13: "connected",  # WAITING (the switch's default case) - seen on Phoebe while idle
    30: "stitching",  # MONITORING_EMB (app calls it "Embroidering")
    40: "waiting for thread change",  # WAITING_FOR_THREAD - likely the color-change pause
    41: "paused",  # MONITORING_PAUSE
    42: "paused",  # MONITORING_STOP
    50: "finished",  # FINISHED
    60: "broken thread",  # THREAD_ERROR
    61: "broken thread",  # THREAD_ERROR
    62: "broken thread",  # THREAD_BROKEN_ERROR - seen on Phoebe, cross-checked against the app
    70: "machine error",  # OTHER_ERROR
    98: "settings screen",  # SETTING_PAGE - the machine's own panel is in its menu, not sewing
    99: "machine error",  # OTHER_ERROR
}

UNKNOWN_STATUS_TEMPLATE = "Unknown (code {code})"
