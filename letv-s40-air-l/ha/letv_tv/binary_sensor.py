"""乐视电视屏幕亮/灭二元传感器。"""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN, device_info


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LetvScreenBinary(coord)])


class LetvScreenBinary(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_name = "屏幕"
    _attr_device_class = BinarySensorDeviceClass.POWER

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_screen"
        self._attr_device_info = device_info()

    @property
    def is_on(self):
        data = self.coordinator.data or {}
        return str(data.get("screen", "")).lower() == "true"
