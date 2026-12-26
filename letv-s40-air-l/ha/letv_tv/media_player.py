"""乐视电视媒体播放器实体：开关机/音量/切源。"""
from __future__ import annotations

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN, async_send, device_info

SOURCES: dict[str, str] = {
    "主页": "/cgi-bin/key?code=HOME",
    "Kodi": "/cgi-bin/app?pkg=org.xbmc.kodi",
    "腾讯视频": "/cgi-bin/app?pkg=com.ktcp.video",
    "CIBN": "/cgi-bin/app?pkg=com.cibn.tv",
    "com.gitvdemo.video": "/cgi-bin/app?pkg=com.gitvdemo.video",
    "com.xiaodianshi.tv.yst": "/cgi-bin/app?pkg=com.xiaodianshi.tv.yst",
}
APP_TO_SOURCE = {
    "com.stv.launcher": "主页",
    "org.xbmc.kodi": "Kodi",
    "com.ktcp.video": "腾讯视频",
    "com.cibn.tv": "CIBN",
    "com.gitvdemo.video": "com.gitvdemo.video",
    "com.xiaodianshi.tv.yst": "com.xiaodianshi.tv.yst",
}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LetvMediaPlayer(coord, entry)])


class LetvMediaPlayer(CoordinatorEntity, MediaPlayerEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_features = (
        MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.SELECT_SOURCE
    )

    def __init__(self, coordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{DOMAIN}_media_player"
        self._attr_device_info = device_info()
        self._attr_source_list = list(SOURCES)
        self._muted: bool | None = None

    @property
    def state(self) -> MediaPlayerState:
        data = self.coordinator.data or {}
        return MediaPlayerState.ON if str(data.get("screen", "")).lower() == "true" else MediaPlayerState.OFF

    @property
    def source(self) -> str | None:
        data = self.coordinator.data or {}
        app = str(data.get("app", ""))
        if not app:
            return None
        pkg = app.split("/")[0]
        return APP_TO_SOURCE.get(pkg, pkg)

    @property
    def is_volume_muted(self) -> bool | None:
        return self._muted

    async def async_turn_on(self) -> None:
        data = self.coordinator.data or {}
        if str(data.get("screen", "")).lower() != "true":
            await async_send(self.hass, self._entry, "/cgi-bin/key?code=POWER")
            await self.coordinator.async_request_refresh()

    async def async_turn_off(self) -> None:
        # 物理遥控器的电源键=待机（会断网，只能遥控器再开）
        await async_send(self.hass, self._entry, "/cgi-bin/key?code=POWER")
        await self.coordinator.async_request_refresh()

    async def async_volume_up(self) -> None:
        await async_send(self.hass, self._entry, "/cgi-bin/vol?v=up")

    async def async_volume_down(self) -> None:
        await async_send(self.hass, self._entry, "/cgi-bin/vol?v=down")

    async def async_mute_volume(self, mute: bool) -> None:
        if mute != self._muted:
            await async_send(self.hass, self._entry, "/cgi-bin/vol?v=mute")
            self._muted = mute
            self.async_write_ha_state()

    async def async_select_source(self, source: str) -> None:
        path = SOURCES.get(source)
        if path:
            await async_send(self.hass, self._entry, path)
            await self.coordinator.async_request_refresh()
