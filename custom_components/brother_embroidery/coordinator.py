"""DataUpdateCoordinator for a single Brother embroidery/sewing machine."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
import homeassistant.util.dt as dt_util

from .api import BrotherEmbroideryApiClient, BrotherEmbroideryApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, MANUFACTURER, STATUS_SCAN_INTERVAL
from .models import BrotherEmbroideryData, should_refetch_embinfo

_LOGGER = logging.getLogger(__name__)


class BrotherEmbroideryCoordinator(DataUpdateCoordinator[BrotherEmbroideryData]):
    """Polls /embstatus every update; /embinfo only when the design changes; /status every 60s."""

    def __init__(
        self, hass: HomeAssistant, client: BrotherEmbroideryApiClient, entry: ConfigEntry
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=entry.title,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self._client = client
        self._entry_unique_id = entry.unique_id
        self._entry_title = entry.title
        self._info: dict[str, Any] = entry.data.get("info", {})
        self._last_embinfoid: int | None = None
        self._embinfo_cache: dict[str, Any] = {}
        self._status_cache: dict[str, Any] = {}
        self._status_last_fetched = None

    @property
    def client(self) -> BrotherEmbroideryApiClient:
        return self._client

    @property
    def device_info(self) -> DeviceInfo:
        """Shared DeviceInfo for every entity backed by this coordinator."""
        info = self._info
        model = info.get("model")
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_unique_id)},
            manufacturer=MANUFACTURER,
            model=str(model) if model is not None else None,
            sw_version=info.get("version"),
            serial_number=info.get("serial"),
            name=info.get("name") or self._entry_title,
        )

    async def _async_update_data(self) -> BrotherEmbroideryData:
        try:
            embstatus = await self._client.async_get_embstatus()

            embinfoid = embstatus.get("embinfoid")
            if embinfoid is not None and should_refetch_embinfo(
                embinfoid, self._last_embinfoid, bool(self._embinfo_cache)
            ):
                self._embinfo_cache = await self._client.async_get_embinfo()
                self._last_embinfoid = embinfoid
            elif embinfoid is None:
                # No design loaded (embstatus was a 503) - nothing to cache.
                self._embinfo_cache = {}
                self._last_embinfoid = None

            now = dt_util.utcnow()
            if self._status_last_fetched is None or (
                now - self._status_last_fetched >= timedelta(seconds=STATUS_SCAN_INTERVAL)
            ):
                self._status_cache = await self._client.async_get_status()
                self._status_last_fetched = now
        except BrotherEmbroideryApiError as err:
            raise UpdateFailed(str(err)) from err

        return BrotherEmbroideryData(
            info=self._info,
            status=self._status_cache,
            embstatus=embstatus,
            embinfo=self._embinfo_cache,
        )
