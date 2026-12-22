import hashlib

import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.layzspa_cloud.api import (
    LayZSpaApi, LayZSpaAuthError, LayZSpaUnsupported, hash_password)
from custom_components.layzspa_cloud.const import APP_ID, APP_SECRET, LOGIN_URL, SMARTHUB_ROOT

OK_LOGIN = {"message": "Authorisation Successful!", "data": {
    "api_token": "lara", "mxchip_device": {"did": "D1", "product_key": "T53NN8", "device_name": "Spa"},
    "mxchip_user_account": {"token": "mx"}, "gizwits_device": None, "gizwits_2026_devices": []}}


async def test_login_and_state(hass, aioclient_mock):
    aioclient_mock.post(LOGIN_URL, json=OK_LOGIN)
    aioclient_mock.post(SMARTHUB_ROOT + "/api/device/thing_shadow/", json={"code": 0, "data": {"water_temperature": 40}})
    api = LayZSpaApi(async_get_clientsession(hass))
    r = await api.login("a@b.c", hash_password("pw"))
    assert (r.token, r.did, r.product_key) == ("mx", "D1", "T53NN8")
    _, _, body, _ = aioclient_mock.mock_calls[0][:4] if len(aioclient_mock.mock_calls[0]) >= 4 else (*aioclient_mock.mock_calls[0], None)
    assert body == {"email": "a@b.c", "password": hashlib.md5(b"pw").hexdigest()}
    state = await api.get_state("mx", "D1", "T53NN8")
    assert state["water_temperature"] == 40
    method, url, body, headers = aioclient_mock.mock_calls[1]
    assert body == {"device_id": "D1", "product_id": "T53NN8"}
    assert headers["Authorization"] == "token mx"
    expected = hashlib.md5((APP_ID + APP_SECRET + headers["nonce"] + headers["ts"]).encode()).hexdigest().upper()
    assert headers["sign"] == expected and len(headers["nonce"]) == 32


async def test_login_rejected(hass, aioclient_mock):
    aioclient_mock.post(LOGIN_URL, status=422, json={"errors": {"password": "Your password is incorrect"}})
    with pytest.raises(LayZSpaAuthError):
        await LayZSpaApi(async_get_clientsession(hass)).login("a@b.c", "x")


async def test_login_unsupported_backend(hass, aioclient_mock):
    aioclient_mock.post(LOGIN_URL, json={"data": {"api_token": "t", "mxchip_device": None, "gizwits_2026_devices": [{}]}})
    with pytest.raises(LayZSpaUnsupported):
        await LayZSpaApi(async_get_clientsession(hass)).login("a@b.c", "x")


async def test_token_rejected(hass, aioclient_mock):
    aioclient_mock.post(SMARTHUB_ROOT + "/api/device/thing_shadow/", json={"code": 10001, "message": "Token is not authorized"})
    with pytest.raises(LayZSpaAuthError):
        await LayZSpaApi(async_get_clientsession(hass)).get_state("old", "D1", "T53NN8")


async def test_command_payload(hass, aioclient_mock):
    aioclient_mock.post(SMARTHUB_ROOT + "/api/device/command", json={"code": 0, "message": "SUCCESS"})
    await LayZSpaApi(async_get_clientsession(hass)).set_values("mx", "D1", "T53NN8", {"wave_state": 1})
    assert aioclient_mock.mock_calls[0][2] == {"desired": {"state": {"desired": {"wave_state": 1}}}, "device_id": "D1", "product_id": "T53NN8"}
