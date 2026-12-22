"""Base entity for Lay-Z-Spa Cloud."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DEVICE_NAME, DOMAIN
from .coordinator import LayZSpaCoordinator


def spa_online(data: dict[str, Any] | None) -> bool:
    """Whether the spa itself is connected to the cloud."""
    if not data:
        return False
    online = data.get("is_online")
    if isinstance(online, bool) and not online:
        return False
    if isinstance(online, str) and online.lower() in ("false", "0", "offline"):
        return False
    return str(data.get("ConnectType", "online")).lower() != "offline"


class LayZSpaEntity(CoordinatorEntity[LayZSpaCoordinator]):
    """Common device info and availability."""

    _attr_has_entity_name = True
    _requires_online = True

    def __init__(self, coordinator: LayZSpaCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.did}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.did)},
            name=coordinator.config_entry.data.get(CONF_DEVICE_NAME) or "Lay-Z-Spa",
            manufacturer="Bestway / Lay-Z-Spa",
            model=f"Spa pump ({coordinator.product_key})",
        )

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        return spa_online(self.coordinator.data) if self._requires_online else True

    def _value(self, key: str) -> Any:
        return (self.coordinator.data or {}).get(key)

    def _int(self, key: str) -> int | None:
        try:
            return int(self._value(key))
        except (TypeError, ValueError):
            return None
