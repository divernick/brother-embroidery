"""Sensor platform for the Brother Embroidery Machine integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfInformation, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BrotherEmbroideryCoordinator
from .models import BrotherEmbroideryData


@dataclass(frozen=True, kw_only=True)
class BrotherEmbroiderySensorEntityDescription(SensorEntityDescription):
    """Describes one sensor computed from a BrotherEmbroideryData snapshot."""

    value_fn: Callable[[BrotherEmbroideryData], object]


SENSOR_DESCRIPTIONS: tuple[BrotherEmbroiderySensorEntityDescription, ...] = (
    BrotherEmbroiderySensorEntityDescription(
        key="current_stitch",
        translation_key="current_stitch",
        native_unit_of_measurement="stitches",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.current_stitch,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="status",
        translation_key="status",
        value_fn=lambda data: data.status_text,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="progress_percent",
        translation_key="progress_percent",
        native_unit_of_measurement="%",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.progress_percent,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="time_remaining",
        translation_key="time_remaining",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.time_remaining_min,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="total_stitches",
        translation_key="total_stitches",
        native_unit_of_measurement="stitches",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.total_stitches,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="total_time",
        translation_key="total_time",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.embinfo.get("totaltime"),
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="total_colors",
        translation_key="total_colors",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.embinfo.get("totalcolors"),
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="hoop_width",
        translation_key="hoop_width",
        native_unit_of_measurement="in",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.hoop_width,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="hoop_height",
        translation_key="hoop_height",
        native_unit_of_measurement="in",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.hoop_height,
    ),
    BrotherEmbroiderySensorEntityDescription(
        key="storage_free",
        translation_key="storage_free",
        native_unit_of_measurement=UnitOfInformation.BYTES,
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.storage_free,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: BrotherEmbroideryCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        BrotherEmbroiderySensor(coordinator, entry, description)
        for description in SENSOR_DESCRIPTIONS
    )


class BrotherEmbroiderySensor(CoordinatorEntity[BrotherEmbroideryCoordinator], SensorEntity):
    """A single computed value from the machine's live snapshot."""

    entity_description: BrotherEmbroiderySensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BrotherEmbroideryCoordinator,
        entry: ConfigEntry,
        description: BrotherEmbroiderySensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.unique_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def native_value(self):
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
