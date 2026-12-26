"""配置流：在 HA 界面里填电视桥接地址即可添加。"""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import DEFAULT_HOST, DEFAULT_PORT, DOMAIN


class LetvTvConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input.get(CONF_PORT, DEFAULT_PORT))
            session = async_get_clientsession(self.hass)
            try:
                async with session.get(f"http://{host}:{port}/cgi-bin/state", timeout=4) as r:
                    if r.status != 200:
                        raise ValueError(f"HTTP {r.status}")
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id("s40airl")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="乐视电视 S40 Air L", data={CONF_HOST: host, CONF_PORT: port})
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_HOST, default=DEFAULT_HOST): str, vol.Required(CONF_PORT, default=DEFAULT_PORT): int}
            ),
            errors=errors,
        )
