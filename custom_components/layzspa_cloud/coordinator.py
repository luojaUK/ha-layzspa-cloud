"""Polling coordinator for the Lay-Z-Spa Cloud integration."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import LayZSpaApi, LayZSpaAuthError, LayZSpaError
from .const import (
    CONF_DID,
    CONF_PASSWORD_HASH,
    CONF_PRODUCT_KEY,
    CONF_TOKEN,
    DOMAIN,
    REFRESH_DELAY_AFTER_COMMAND,
    SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type LayZSpaConfigEntry = ConfigEntry[LayZSpaCoordinator]


class LayZSpaCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches the spa's state and sends commands."""

    config_entry: LayZSpaConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: LayZSpaConfigEntry, api: LayZSpaApi
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.api = api
        self._lock = asyncio.Lock()
        self._refresh_task: asyncio.Task | None = None

    @property
    def did(self) -> str:
        return self.config_entry.data[CONF_DID]

    @property
    def product_key(self) -> str:
        return self.config_entry.data[CONF_PRODUCT_KEY]

    async def _relogin(self) -> None:
        """Get a fresh token. Only used when the cached one is rejected,
        because each login can sign the phone app out."""
        data = self.config_entry.data
        try:
            result = await self.api.login(data[CONF_EMAIL], data[CONF_PASSWORD_HASH])
        except LayZSpaAuthError as err:
            raise ConfigEntryAuthFailed("Lay-Z-Spa login no longer accepted") from err
        _LOGGER.debug("Lay-Z-Spa token refreshed")
        self.hass.config_entries.async_update_entry(
            self.config_entry, data={**data, CONF_TOKEN: result.token}
        )

    async def _call(self, func, *args):
        """Run an API call with the cached token, re-logging in once if needed."""
        async with self._lock:
            try:
                return await func(self.config_entry.data[CONF_TOKEN], *args)
            except LayZSpaAuthError:
                await self._relogin()
                return await func(self.config_entry.data[CONF_TOKEN], *args)

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self._call(self.api.get_state, self.did, self.product_key)
        except LayZSpaAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except LayZSpaError as err:
            raise UpdateFailed(str(err)) from err

    async def async_set(self, **values: int) -> None:
        """Send datapoints, update the UI straight away, confirm shortly after."""
        try:
            await self._call(self.api.set_values, self.did, self.product_key, values)
        except LayZSpaError as err:
            raise HomeAssistantError(f"Lay-Z-Spa command failed: {err}") from err

        if self.data is not None:
            optimistic = dict(self.data)
            optimistic.update(values)
            if "filter_state" in values and values["filter_state"]:
                optimistic["filter_state"] = 2
            self.async_set_updated_data(optimistic)

        if self._refresh_task and not self._refresh_task.done():
            self._refresh_task.cancel()
        self._refresh_task = self.config_entry.async_create_background_task(
            self.hass, self._delayed_refresh(), "layzspa_cloud_confirm"
        )

    async def _delayed_refresh(self) -> None:
        await asyncio.sleep(REFRESH_DELAY_AFTER_COMMAND)
        await self.async_request_refresh()
