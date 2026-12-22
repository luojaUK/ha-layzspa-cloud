from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.layzspa_cloud.api import LayZSpaAuthError, LoginResult, hash_password
from custom_components.layzspa_cloud.const import DOMAIN

STATE = {
    "ConnectType": "online", "is_online": True, "power_state": 1, "heater_state": 4,
    "wave_state": 0, "filter_state": 2, "temperature_setting": 39,
    "temperature_unit": 1, "water_temperature": 40, "warning": "1", "error_code": "",
}
LOGIN = LoginResult(token="tok1", did="DID123", product_key="T53NN8", device_name="My Lay-Z-Spa")
API = "custom_components.layzspa_cloud.api.LayZSpaApi"


def entry_data(token="tok1"):
    return {CONF_EMAIL: "a@b.c", "password_md5": hash_password("pw"), "mxchip_token": token,
            "did": "DID123", "product_key": "T53NN8", "device_name": "My Lay-Z-Spa"}


async def test_config_flow_success(hass):
    with patch(f"{API}.login", AsyncMock(return_value=LOGIN)) as login, \
         patch(f"{API}.get_state", AsyncMock(return_value=STATE)):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_EMAIL: "a@b.c", CONF_PASSWORD: "pw"})
        await hass.async_block_till_done()
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_PASSWORD not in r["data"]
    assert r["data"]["password_md5"] == hash_password("pw")
    assert login.call_args.args == ("a@b.c", hash_password("pw"))


async def test_config_flow_bad_login(hass):
    with patch(f"{API}.login", AsyncMock(side_effect=LayZSpaAuthError("x"))):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_EMAIL: "a@b.c", CONF_PASSWORD: "bad"})
    assert r["type"] is FlowResultType.FORM and r["errors"] == {"base": "invalid_auth"}


async def setup(hass, get_state, set_values=None, login=None):
    entry = MockConfigEntry(domain=DOMAIN, data=entry_data(), unique_id="DID123", title="My Lay-Z-Spa")
    entry.add_to_hass(hass)
    p = [patch(f"{API}.get_state", get_state),
         patch(f"{API}.set_values", set_values or AsyncMock()),
         patch(f"{API}.login", login or AsyncMock(return_value=LOGIN))]
    for x in p:
        x.start()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, p


async def test_entities_and_commands(hass):
    set_values = AsyncMock()
    entry, p = await setup(hass, AsyncMock(return_value=STATE), set_values)
    assert entry.state is ConfigEntryState.LOADED
    states = {s.entity_id: s for s in hass.states.async_all()}
    print(sorted(states))
    climate = states["climate.my_lay_z_spa"]
    assert climate.state == "heat" and climate.attributes["current_temperature"] == 40
    assert climate.attributes["temperature"] == 39 and climate.attributes["hvac_action"] == "idle"
    assert states["switch.my_lay_z_spa_filter"].state == "on"
    assert states["switch.my_lay_z_spa_bubbles"].state == "off"
    assert states["sensor.my_lay_z_spa_water_temperature"].state == "40"
    assert states["sensor.my_lay_z_spa_heater_status"].state == "holding"
    assert states["sensor.my_lay_z_spa_error_code"].state == "none"
    assert states["binary_sensor.my_lay_z_spa_at_target_temperature"].state == "on"
    assert states["binary_sensor.my_lay_z_spa_online"].state == "on"

    await hass.services.async_call("climate", "set_temperature", {"entity_id": "climate.my_lay_z_spa", "temperature": 38}, blocking=True)
    set_values.assert_awaited_with("tok1", "DID123", "T53NN8", {"temperature_setting": 38})
    assert hass.states.get("climate.my_lay_z_spa").attributes["temperature"] == 38

    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.my_lay_z_spa_bubbles"}, blocking=True)
    set_values.assert_awaited_with("tok1", "DID123", "T53NN8", {"wave_state": 1})
    assert hass.states.get("switch.my_lay_z_spa_bubbles").state == "on"

    await hass.services.async_call("climate", "set_hvac_mode", {"entity_id": "climate.my_lay_z_spa", "hvac_mode": "off"}, blocking=True)
    set_values.assert_awaited_with("tok1", "DID123", "T53NN8", {"heater_state": 0})
    assert await hass.config_entries.async_unload(entry.entry_id)
    for x in p:
        x.stop()


async def test_heat_on_starts_filter_first(hass):
    set_values = AsyncMock()
    off = {**STATE, "heater_state": 0, "filter_state": 0}
    entry, p = await setup(hass, AsyncMock(return_value=off), set_values)
    await hass.services.async_call("climate", "set_hvac_mode", {"entity_id": "climate.my_lay_z_spa", "hvac_mode": "heat"}, blocking=True)
    calls = [c.args[3] for c in set_values.await_args_list]
    assert calls == [{"filter_state": 1}, {"heater_state": 1}]
    await hass.config_entries.async_unload(entry.entry_id)
    for x in p:
        x.stop()


async def test_relogin_on_expired_token(hass):
    get_state = AsyncMock(side_effect=[LayZSpaAuthError("expired"), STATE])
    login = AsyncMock(return_value=LoginResult("tok2", "DID123", "T53NN8", "My Lay-Z-Spa"))
    entry, p = await setup(hass, get_state, login=login)
    assert entry.state is ConfigEntryState.LOADED
    assert entry.data["mxchip_token"] == "tok2"
    assert login.await_count == 1
    assert get_state.await_args_list[1].args[0] == "tok2"
    await hass.config_entries.async_unload(entry.entry_id)
    for x in p:
        x.stop()


async def test_reauth_when_login_rejected(hass):
    get_state = AsyncMock(side_effect=LayZSpaAuthError("expired"))
    entry = MockConfigEntry(domain=DOMAIN, data=entry_data(), unique_id="DID123")
    entry.add_to_hass(hass)
    with patch(f"{API}.get_state", get_state), \
         patch(f"{API}.login", AsyncMock(side_effect=LayZSpaAuthError("no"))):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert flows and flows[0]["context"]["source"] == "reauth"
