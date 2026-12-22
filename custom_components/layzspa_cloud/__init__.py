"""Lay-Z-Spa Cloud: control Lay-Z-Spa hot tubs that use the Lay-Z-Spa WiFi app (2.x)."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import LayZSpaApi
from .coordinator import LayZSpaConfigEntry, LayZSpaCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: LayZSpaConfigEntry) -> bool:
    """Set up from a config entry."""
    coordinator = LayZSpaCoordinator(
        hass, entry, LayZSpaApi(async_get_clientsession(hass))
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LayZSpaConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
