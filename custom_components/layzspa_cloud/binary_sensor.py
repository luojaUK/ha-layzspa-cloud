"""Binary sensors for Lay-Z-Spa Cloud."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LayZSpaConfigEntry
from .entity import LayZSpaEntity, spa_online


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LayZSpaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            OnlineSensor(coordinator, "online"),
            AtTemperatureSensor(coordinator, "at_temperature"),
        ]
    )


class OnlineSensor(LayZSpaEntity, BinarySensorEntity):
    """Whether the spa is connected to the cloud (stays available when it isn't)."""

    _requires_online = False
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool:
        return spa_online(self.coordinator.data)


class AtTemperatureSensor(LayZSpaEntity, BinarySensorEntity):
    """On when the water has reached the target temperature."""

    _attr_icon = "mdi:thermometer-check"

    @property
    def is_on(self) -> bool:
        return str(self._value("warning")) == "1"
