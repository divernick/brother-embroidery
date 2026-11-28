"""Thin async client for a Brother embroidery/sewing machine's local REST API.

No authentication of any kind - the machine's API was found to be completely open
(see docs/api-reference.md). Only a self-signed TLS certificate stands between a
plain GET and a real response. The caller is expected to hand in a ClientSession
already configured with the right verify_ssl setting (Home Assistant's shared
per-verify_ssl session, via aiohttp_client.async_get_clientsession) rather than this
client managing SSL verification itself.
"""

from __future__ import annotations

from typing import Any

from aiohttp import ClientError, ClientSession
from aiohttp.client_exceptions import ClientResponseError


class BrotherEmbroideryApiError(Exception):
    """Raised when a call to the machine's API fails or returns something unexpected."""


class BrotherEmbroideryApiClient:
    """Talks to one machine's local REST API."""

    def __init__(self, session: ClientSession, host: str) -> None:
        self._session = session
        self._host = host

    def _url(self, path: str) -> str:
        return f"https://{self._host}{path}"

    async def _get_json(self, path: str) -> dict[str, Any]:
        try:
            async with self._session.get(self._url(path), timeout=10) as resp:
                resp.raise_for_status()
                return await resp.json(content_type=None)
        except (ClientError, ClientResponseError, ValueError) as err:
            raise BrotherEmbroideryApiError(f"GET {path} failed: {err}") from err

    async def _get_bytes(self, path: str) -> bytes:
        try:
            async with self._session.get(self._url(path), timeout=10) as resp:
                resp.raise_for_status()
                return await resp.read()
        except (ClientError, ClientResponseError) as err:
            raise BrotherEmbroideryApiError(f"GET {path} failed: {err}") from err

    async def _get_json_or_no_job(self, path: str) -> dict[str, Any]:
        """Like _get_json, but a 503 means "no design loaded", not a failure.

        Confirmed against real hardware (2026-11-28): /embstatus and /embinfo both
        return a plain HTTP 503 "Service Temporarily Unavailable" page whenever no
        job is loaded, while /info and /status answer normally (200) the whole
        time. A 503 here is the machine's own "nothing to report" signal, not a
        connectivity problem - so it maps to an empty dict rather than raising.
        """
        try:
            async with self._session.get(self._url(path), timeout=10) as resp:
                if resp.status == 503:
                    return {}
                resp.raise_for_status()
                return await resp.json(content_type=None)
        except (ClientError, ClientResponseError, ValueError) as err:
            raise BrotherEmbroideryApiError(f"GET {path} failed: {err}") from err

    async def async_get_info(self) -> dict[str, Any]:
        """Static machine identity: model, serial, name, features."""
        return await self._get_json("/info")

    async def async_get_status(self) -> dict[str, Any]:
        """Machine-level state: storage, hoop, status code."""
        return await self._get_json("/status")

    async def async_get_embstatus(self) -> dict[str, Any]:
        """Live job progress: current stitch, status code, position.

        Returns {} when the machine has no design loaded (see _get_json_or_no_job).
        """
        return await self._get_json_or_no_job("/embstatus")

    async def async_get_embinfo(self) -> dict[str, Any]:
        """Current design's totals (stitches/time/colors).

        Returns {} when the machine has no design loaded (see _get_json_or_no_job).
        """
        return await self._get_json_or_no_job("/embinfo")

    async def async_get_design_image(self) -> bytes:
        """JPEG of the full design preview."""
        return await self._get_bytes("/embimage")

    async def async_get_progress_image(self) -> bytes:
        """JPEG of the live in-progress stitch-out."""
        return await self._get_bytes("/embprogimage")
