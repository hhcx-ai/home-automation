"""乐视电视遥控按键按钮。"""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN, async_send, device_info

BUTTONS: list[tuple[str, str, str]] = [
    ("home", "主页", "/cgi-bin/key?code=HOME"),
    ("back", "返回", "/cgi-bin/key?code=BACK"),
    ("up", "上", "/cgi-bin/key?code=UP"),
    ("down", "下", "/cgi-bin/key?code=DOWN"),
    ("left", "左", "/cgi-bin/key?code=LEFT"),
    ("right", "右", "/cgi-bin/key?code=RIGHT"),
    ("ok", "确定", "/cgi-bin/key?code=OK"),
    ("vol_up", "音量+", "/cgi-bin/vol?v=up"),
    ("vol_down", "音量-", "/cgi-bin/vol?v=down"),
    ("mute", "静音", "/cgi-bin/vol?v=mute"),
    ("shutdown", "关机", "/cgi-bin/shutdown"),
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LetvButton(coord, entry, bid, name, path) for bid, name, path in BUTTONS])


class LetvButton(CoordinatorEntity, ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry: ConfigEntry, bid: str, name: str, path: str):
        super().__init__(coordinator)
        self._entry = entry
        self._path = path
        self._attr_name = name
        self._attr_unique_id = f"{DOMAIN}_btn_{bid}"
        self._attr_icon = "mdi:remote"
        self._attr_device_info = device_info()

    async def async_press(self) -> None:
        await async_send(self.hass, self._entry, self._path)
        if "/key" in self._path or "/app" in self._path:
            await self.coordinator.async_request_refresh()
