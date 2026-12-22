"""Switches for Lay-Z-Spa Cloud."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LayZSpaConfigEntry
from .entity import LayZSpaEntity

# (translation key / unique id suffix, datapoint, icon)
SWITCHES = (
    ("power", "power_state", "mdi:power"),
    ("filter", "filter_state", "mdi:air-filter"),
    ("bubbles", "wave_state", "mdi:chart-bubble"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LayZSpaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        LayZSpaSwitch(coordinator, key, datapoint, icon)
        for key, datapoint, icon in SWITCHES
    )


class LayZSpaSwitch(LayZSpaEntity, SwitchEntity):
    """A simple on/off datapoint."""

    def __init__(self, coordinator, key: str, datapoint: str, icon: str) -> None:
        super().__init__(coordinator, key)
        self._datapoint = datapoint
        self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        value = self._int(self._datapoint)
        return None if value is None else value > 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set(**{self._datapoint: 1})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set(**{self._datapoint: 0})
