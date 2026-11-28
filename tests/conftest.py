"""Shared fixtures: load the real captured JSON samples for use in tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    with open(FIXTURES_DIR / f"{name}.json") as f:
        return json.load(f)


@pytest.fixture
def info_fixture() -> dict:
    return _load("info")


@pytest.fixture
def status_fixture() -> dict:
    return _load("status")


@pytest.fixture
def status_idle_fixture() -> dict:
    return _load("status_idle")


@pytest.fixture
def embstatus_fixture() -> dict:
    return _load("embstatus")


@pytest.fixture
def embinfo_fixture() -> dict:
    return _load("embinfo")
