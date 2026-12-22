# Lay-Z-Spa Cloud for Home Assistant

Unofficial integration for Lay-Z-Spa hot tubs controlled by the **Lay-Z-Spa WiFi app (version 2.x)**.
Tested with a Lay-Z-Spa Helsinki (AirJet pump, product key `T53NN8`).

It signs in the same way the app does (`app-api.lay-z-spa.co.uk`), then reads and controls the spa
through Bestway's smarthub service (`smarthub-eu.bestwaycorp.com`). Those are the only two servers it contacts.
Protocol notes: [kipz/lazy-spa-torronto](https://github.com/kipz/lazy-spa-torronto).

## What you get

| Entity | What it does |
|---|---|
| Thermostat | Water temperature, target temperature (20–40 °C), heating on/off |
| Power, Filter, Bubbles | Switches |
| Water temperature | Sensor (for history and graphs) |
| Heater status | Off / starting / heating / holding temperature / frost protection |
| Error code | E01–E31 from the pump, or "none" |
| At target temperature, Online | Binary sensors |

The state is checked every 30 seconds. After a command, it's confirmed about 8 seconds later.

## Install

1. In HACS, open the menu, choose **Custom repositories**, add this repository's URL with type **Integration**.
2. Download **Lay-Z-Spa Cloud**, then restart Home Assistant.
3. **Settings → Devices & services → Add integration → Lay-Z-Spa Cloud**, and enter your Lay-Z-Spa WiFi app email and password.

## About your login

- Your password is never stored. Like the app, the integration sends an MD5 hash of it, and it keeps only
  that hash and the access token in Home Assistant's config storage, so it can sign in again if the token expires.
- Nothing is written to the logs except error messages without tokens.
- It only signs in again when the token is rejected. Each sign-in can sign the phone app out.

## Not supported

- Spas that the Lay-Z-Spa account has moved to Bestway's newer SmartSpa backend (`gizwits_2026_devices` in the
  login reply). Setup tells you if that's the case.
- HydroJet, panel lock and the built-in timer aren't exposed yet.

Unofficial and not affiliated with Bestway or Lay-Z-Spa. Their cloud can change without notice.
