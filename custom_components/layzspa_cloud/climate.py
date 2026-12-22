"""Thermostat for Lay-Z-Spa Cloud."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, PRECISION_WHOLE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import MAX_TEMP_C, MAX_TEMP_F, MIN_TEMP_C, MIN_TEMP_F
from .coordinator import LayZSpaConfigEntry
from .entity import LayZSpaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LayZSpaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([LayZSpaClimate(entry.runtime_data, "thermostat")])


class LayZSpaClimate(LayZSpaEntity, ClimateEntity):
    """Water heater as a thermostat: Heat = heater on, Off = heater off."""

    _attr_name = None  # main feature of the device
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_target_temperature_step = 1
    _attr_precision = PRECISION_WHOLE

    @property
    def _celsius(self) -> bool:
        return self._int("temperature_unit") != 0

    @property
    def native_temperature_unit(self) -> str:
        return UnitOfTemperature.CELSIUS if self._celsius else UnitOfTemperature.FAHRENHEIT

    @property
    def min_temp(self) -> float:
        return MIN_TEMP_C if self._celsius else MIN_TEMP_F

    @property
    def max_temp(self) -> float:
        return MAX_TEMP_C if self._celsius else MAX_TEMP_F

    @property
    def native_current_temperature(self) -> float | None:
        return self._int("water_temperature")

    @property
    def native_target_temperature(self) -> float | None:
        return self._int("temperature_setting")

    @property
    def hvac_mode(self) -> HVACMode:
        heater = self._int("heater_state") or 0
        return HVACMode.HEAT if heater > 0 and self._int("power_state") else HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction:
        heater = self._int("heater_state") or 0
        if heater in (1, 2, 3):
            return HVACAction.HEATING
        if heater > 0:
            return HVACAction.IDLE
        return HVACAction.OFF

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode == HVACMode.HEAT:
            values: dict[str, int] = {}
            # The heater needs the pump powered and water flowing.
            if not self._int("power_state"):
                values["power_state"] = 1
            if not self._int("filter_state"):
                values["filter_state"] = 1
            if values:
                await self.coordinator.async_set(**values)
            await self.coordinator.async_set(heater_state=1)
        else:
            await self.coordinator.async_set(heater_state=0)

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if (temp := kwargs.get(ATTR_TEMPERATURE)) is None:
            return
        temp = int(round(max(self.min_temp, min(self.max_temp, float(temp)))))
        await self.coordinator.async_set(temperature_setting=temp)
