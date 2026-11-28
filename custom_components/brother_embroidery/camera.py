"""Camera platform for the Brother Embroidery Machine integration."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import BrotherEmbroideryApiError
from .const import DOMAIN
from .coordinator import BrotherEmbroideryCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: BrotherEmbroideryCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            BrotherEmbroideryCamera(
                coordinator, entry, "design_image", coordinator.client.async_get_design_image
            ),
            BrotherEmbroideryCamera(
                coordinator,
                entry,
                "progress_image",
                coordinator.client.async_get_progress_image,
            ),
        ]
    )


class BrotherEmbroideryCamera(CoordinatorEntity[BrotherEmbroideryCoordinator], Camera):
    """A still image fetched on demand from the machine, not polled on a timer.

    Deliberately not a `generic` camera pointed at a raw still_image_url - using the
    same API client as everything else means it shares the coordinator's session/
    verify_ssl handling instead of opening a second, uncoordinated polling path.
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BrotherEmbroideryCoordinator,
        entry: ConfigEntry,
        key: str,
        fetch: Callable[[], Awaitable[bytes]],
    ) -> None:
        CoordinatorEntity.__init__(self, coordinator)
        Camera.__init__(self)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = coordinator.device_info
        self._fetch = fetch

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        try:
            return await self._fetch()
        except BrotherEmbroideryApiError:
            return None
