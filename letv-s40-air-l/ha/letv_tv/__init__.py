"""乐视电视 S40 Air L (192.168.2.108:18760) 自定义集成：config entry + 设备卡片。"""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

_LOGGER = logging.getLogger(__name__)

DOMAIN = "letv_tv"
DEFAULT_HOST = "192.168.2.108"
DEFAULT_PORT = 18760
DEVICE_ID = "s40airl"
PLATFORMS: list[Platform] = [Platform.MEDIA_PLAYER, Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON]


def base_url(entry: ConfigEntry) -> str:
    host = entry.data.get(CONF_HOST, DEFAULT_HOST)
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)
    return f"http://{host}:{port}"


async def _fetch(session: aiohttp.ClientSession, base: str) -> dict:
    try:
        async with session.get(f"{base}/cgi-bin/state", timeout=aiohttp.ClientTimeout(total=4)) as r:
            if r.status != 200:
                raise UpdateFailed(f"HTTP {r.status}")
            data = await r.json(content_type=None)
            return data if isinstance(data, dict) else {}
    except UpdateFailed:
        raise
    except Exception as err:  # noqa: BLE001
        raise UpdateFailed(str(err)) from err


async def async_send(hass: HomeAssistant, entry: ConfigEntry, path: str) -> str | None:
    session = async_get_clientsession(hass)
    try:
        async with session.get(f"{base_url(entry)}{path}", timeout=aiohttp.ClientTimeout(total=15)) as r:
            return await r.text()
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("乐视电视请求 %s 失败: %s", path, err)
        return None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    session = async_get_clientsession(hass)
    base = base_url(entry)
    coord = DataUpdateCoordinator(
        hass,
        _LOGGER,
        config_entry=entry,
        name="letv_tv",
        update_method=lambda: _fetch(session, base),
        update_interval=timedelta(seconds=10),
    )
    await coord.async_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coord
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok


def device_info() -> dict:
    return {
        "identifiers": {(DOMAIN, DEVICE_ID)},
        "name": "乐视电视 S40 Air L",
        "manufacturer": "Letv",
        "model": "S40 Air L (MStar 918 / Android 4.3)",
        "sw_version": "EUI 6.0.069S",
    }
