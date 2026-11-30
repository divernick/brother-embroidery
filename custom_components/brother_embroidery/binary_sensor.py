"""Binary sensor platform for the Brother Embroidery Machine integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BrotherEmbroideryCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: BrotherEmbroideryCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BrotherEmbroideryRunningSensor(coordinator, entry)])


class BrotherEmbroideryRunningSensor(
    CoordinatorEntity[BrotherEmbroideryCoordinator], BinarySensorEntity
):
    """On while a design is loaded and not yet finished.

    This is the entity to build a "machine stopped" automation on - it goes off
    whenever the stitch count stops advancing before the job is complete, for any
    reason (thread break, bobbin-out, a manual color-change pause, etc.), regardless
    of which specific status code caused it. See STATUS_CODES in const.py for the
    full code-to-text table if you want to react to a specific reason instead.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "running"

    def __init__(self, coordinator: BrotherEmbroideryCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.unique_id}_running"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.running
