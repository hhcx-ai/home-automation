"""乐视电视当前前台 App 传感器。"""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN, device_info


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LetvAppSensor(coord)])


class LetvAppSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "当前应用"
    _attr_icon = "mdi:television-play"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_app"
        self._attr_device_info = device_info()

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        return data.get("app") or None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        return {"screen": data.get("screen"), "wake": data.get("wake")}
