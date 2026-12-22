"""Sensors for Lay-Z-Spa Cloud."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import HEATER_STATES
from .coordinator import LayZSpaConfigEntry
from .entity import LayZSpaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LayZSpaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            WaterTemperatureSensor(coordinator, "water_temperature"),
            HeaterStatusSensor(coordinator, "heater_status"),
            ErrorCodeSensor(coordinator, "error_code"),
        ]
    )


class WaterTemperatureSensor(LayZSpaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_unit_of_measurement(self) -> str:
        if self._int("temperature_unit") == 0:
            return UnitOfTemperature.FAHRENHEIT
        return UnitOfTemperature.CELSIUS

    @property
    def native_value(self) -> int | None:
        return self._int("water_temperature")


class HeaterStatusSensor(LayZSpaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = sorted(set(HEATER_STATES.values()))
    _attr_icon = "mdi:fire"

    @property
    def native_value(self) -> str | None:
        value = self._int("heater_state")
        return None if value is None else HEATER_STATES.get(value)


class ErrorCodeSensor(LayZSpaEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:alert-circle-outline"

    @property
    def native_value(self) -> str:
        raw = self._value("error_code")
        if raw in (None, "", 0, "0"):
            return "none"
        try:
            return f"E{int(raw):02d}"
        except (TypeError, ValueError):
            return str(raw)
