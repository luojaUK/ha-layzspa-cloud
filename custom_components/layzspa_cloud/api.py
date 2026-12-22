"""Client for the Lay-Z-Spa WiFi app's cloud (account gateway + Bestway smarthub)."""

from __future__ import annotations

import hashlib
import logging
import secrets
import string
import time
from dataclasses import dataclass
from typing import Any

import aiohttp

from .const import (
    APP_ID,
    APP_SECRET,
    COMMAND_PATHS,
    LOGIN_URL,
    SHADOW_PATH,
    SMARTHUB_ROOT,
)

_LOGGER = logging.getLogger(__name__)
_TIMEOUT = aiohttp.ClientTimeout(total=20)
_NONCE_CHARS = string.ascii_lowercase + string.digits
_AUTH_MARKERS = (
    "not authorized",
    "unauthorized",
    "10001",
    "please login",
    "login expired",
    "token invalid",
    "invalid token",
)


class LayZSpaError(Exception):
    """Generic API failure (network, server, device)."""


class LayZSpaAuthError(LayZSpaError):
    """Credentials or token rejected."""


class LayZSpaUnsupported(LayZSpaError):
    """Login worked but the account uses a backend this integration doesn't handle."""


@dataclass
class LoginResult:
    """What a successful login gives us."""

    token: str
    did: str
    product_key: str
    device_name: str


def hash_password(password: str) -> str:
    """The app sends MD5(password) as lowercase hex instead of the password."""
    return hashlib.md5(password.encode("utf-8")).hexdigest()  # noqa: S324


class LayZSpaApi:
    """Thin async client. Never logs tokens or the password hash."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def login(self, email: str, password_md5: str) -> LoginResult:
        """Log in at the account gateway and return the spa binding."""
        try:
            async with self._session.post(
                LOGIN_URL,
                json={"email": email, "password": password_md5},
                headers={
                    "Accept": "application/json",
                    "X-Requested-With": "com.wiltonbradley.layzspa",
                },
                timeout=_TIMEOUT,
            ) as resp:
                status = resp.status
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise LayZSpaError(f"Login request failed: {type(err).__name__}") from err

        data = (body or {}).get("data") if isinstance(body, dict) else None
        if status in (401, 403, 422) or not isinstance(data, dict) or not data.get(
            "api_token"
        ):
            if status >= 500:
                raise LayZSpaError(f"Login server error (HTTP {status})")
            raise LayZSpaAuthError("Email or password not accepted")

        device = data.get("mxchip_device")
        account = data.get("mxchip_user_account")
        if not (
            isinstance(device, dict)
            and isinstance(account, dict)
            and account.get("token")
            and device.get("did")
            and device.get("product_key")
        ):
            raise LayZSpaUnsupported(
                "No Bestway smarthub spa on this account "
                f"(newer backend devices: {len(data.get('gizwits_2026_devices') or [])})"
            )
        return LoginResult(
            token=account["token"],
            did=str(device["did"]),
            product_key=str(device["product_key"]),
            device_name=device.get("device_name") or "Lay-Z-Spa",
        )

    @staticmethod
    def _signed_headers(token: str) -> dict[str, str]:
        nonce = "".join(secrets.choice(_NONCE_CHARS) for _ in range(32))
        ts = str(int(time.time()))
        sign = hashlib.md5(  # noqa: S324 - required by the API
            (APP_ID + APP_SECRET + nonce + ts).encode("utf-8")
        ).hexdigest().upper()
        return {
            "appid": APP_ID,
            "nonce": nonce,
            "ts": ts,
            "sign": sign,
            "Authorization": f"token {token}",
            "pushtype": "Android",
            "accept-language": "en",
            "Content-Type": "application/json; charset=UTF-8",
        }

    async def _post(self, token: str, path: str, payload: dict[str, Any]) -> dict:
        try:
            async with self._session.post(
                SMARTHUB_ROOT + path,
                json=payload,
                headers=self._signed_headers(token),
                timeout=_TIMEOUT,
            ) as resp:
                status = resp.status
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise LayZSpaError(f"Request failed: {type(err).__name__}") from err

        if not isinstance(body, dict):
            raise LayZSpaError(f"Unexpected response (HTTP {status})")
        if body.get("code") in (0, "0"):
            return body
        message = str(body.get("message") or body.get("msg") or "")
        if status in (401, 403) or any(m in message.lower() for m in _AUTH_MARKERS):
            raise LayZSpaAuthError(f"Token rejected (code {body.get('code')})")
        raise LayZSpaError(f"API error code {body.get('code')}: {message[:100]}")

    async def get_state(self, token: str, did: str, product_key: str) -> dict[str, Any]:
        """Read the device shadow (current state)."""
        body = await self._post(
            token, SHADOW_PATH, {"device_id": did, "product_id": product_key}
        )
        data = body.get("data")
        if not isinstance(data, dict):
            raise LayZSpaError("Status response had no data")
        return data

    async def set_values(
        self, token: str, did: str, product_key: str, values: dict[str, int]
    ) -> None:
        """Write one or more datapoints."""
        payload = {
            "desired": {"state": {"desired": values}},
            "device_id": did,
            "product_id": product_key,
        }
        last: LayZSpaError | None = None
        for path in COMMAND_PATHS:
            try:
                await self._post(token, path, payload)
            except LayZSpaAuthError:
                raise
            except LayZSpaError as err:
                last = err
                continue
            return
        raise last or LayZSpaError("Command failed")
