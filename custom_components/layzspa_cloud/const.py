"""Constants for the Lay-Z-Spa Cloud integration."""

from datetime import timedelta

DOMAIN = "layzspa_cloud"

# Account gateway used by the Lay-Z-Spa WiFi app (2.x).
LOGIN_URL = "https://app-api.lay-z-spa.co.uk/v1/login"
# Bestway / MXCHIP data plane the app talks to for status and commands.
SMARTHUB_ROOT = "https://smarthub-eu.bestwaycorp.com"
SHADOW_PATH = "/api/device/thing_shadow/"
COMMAND_PATHS = ("/api/device/command", "/api/device/command/")

# Static app identifiers (same for every install, published by the community).
APP_ID = "AhFLL54HnChhrxcl9ZUJL6QNfolTIB"
APP_SECRET = "4ECvVs13enL5AiYSmscNjvlaisklQDz7vWPCCWXcEFjhWfTmLT"

CONF_PASSWORD_HASH = "password_md5"
CONF_TOKEN = "mxchip_token"
CONF_DID = "did"
CONF_PRODUCT_KEY = "product_key"
CONF_DEVICE_NAME = "device_name"

SCAN_INTERVAL = timedelta(seconds=30)
# Bestway takes a few seconds to reflect a command in the device shadow.
REFRESH_DELAY_AFTER_COMMAND = 8

MIN_TEMP_C = 20
MAX_TEMP_C = 40
MIN_TEMP_F = 68
MAX_TEMP_F = 104

HEATER_STATES = {
    0: "off",
    1: "starting",
    2: "heating",
    3: "heating",
    4: "holding",
    5: "holding",
    6: "holding",
    7: "frost_protection",
    8: "frost_protection",
}
