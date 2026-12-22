"""Config flow for Lay-Z-Spa Cloud."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    LayZSpaApi,
    LayZSpaAuthError,
    LayZSpaError,
    LayZSpaUnsupported,
    LoginResult,
    hash_password,
)
from .const import (
    CONF_DEVICE_NAME,
    CONF_DID,
    CONF_PASSWORD_HASH,
    CONF_PRODUCT_KEY,
    CONF_TOKEN,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {vol.Required(CONF_EMAIL): str, vol.Required(CONF_PASSWORD): str}
)
REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): str})


class LayZSpaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Log in with the Lay-Z-Spa WiFi app account."""

    VERSION = 1

    async def _try_login(
        self, email: str, password: str
    ) -> tuple[LoginResult | None, str, dict[str, str]]:
        """Return (result, password_hash, errors)."""
        errors: dict[str, str] = {}
        pw_hash = hash_password(password)
        api = LayZSpaApi(async_get_clientsession(self.hass))
        try:
            return await api.login(email, pw_hash), pw_hash, errors
        except LayZSpaAuthError:
            errors["base"] = "invalid_auth"
        except LayZSpaUnsupported:
            errors["base"] = "unsupported"
        except LayZSpaError:
            errors["base"] = "cannot_connect"
        except Exception:
            _LOGGER.exception("Unexpected error logging in to Lay-Z-Spa")
            errors["base"] = "unknown"
        return None, pw_hash, errors

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL].strip()
            result, pw_hash, errors = await self._try_login(
                email, user_input[CONF_PASSWORD]
            )
            if result:
                await self.async_set_unique_id(result.did)
                self._abort_if_unique_id_configured()
                # The password itself is never stored, only the MD5 the app sends.
                return self.async_create_entry(
                    title=result.device_name,
                    data={
                        CONF_EMAIL: email,
                        CONF_PASSWORD_HASH: pw_hash,
                        CONF_TOKEN: result.token,
                        CONF_DID: result.did,
                        CONF_PRODUCT_KEY: result.product_key,
                        CONF_DEVICE_NAME: result.device_name,
                    },
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            result, pw_hash, errors = await self._try_login(
                entry.data[CONF_EMAIL], user_input[CONF_PASSWORD]
            )
            if result:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_PASSWORD_HASH: pw_hash,
                        CONF_TOKEN: result.token,
                    },
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            description_placeholders={"email": entry.data[CONF_EMAIL]},
            errors=errors,
        )
