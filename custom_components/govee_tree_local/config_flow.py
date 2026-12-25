"""Configure by reserved IPv4 address. No device writes during configuration."""
import asyncio
from ipaddress import IPv4Address, IPv4Network
import socket
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig
from . import DOMAIN


class TreeFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input:
            try:
                address = IPv4Address(user_input["host"])
                if not any(address in IPv4Network(n) for n in
                           ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
                    raise ValueError
            except ValueError:
                errors["host"] = "invalid_host"
            else:
                await self.async_set_unique_id(str(address))
                self._abort_if_unique_id_configured()
                if not user_input.get("matter"):
                    lock = self.hass.data.setdefault(DOMAIN, asyncio.Lock())
                    async with lock:
                        try:
                            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                                sock.bind(("", 4002))
                        except OSError:
                            errors["base"] = "port_busy"
                if not errors:
                    return self.async_create_entry(title=f"Govee Tree {address}", data=user_input)
        return self.async_show_form(step_id="user", errors=errors, data_schema=vol.Schema({
            vol.Required("host"): str,
            vol.Optional("matter"): EntitySelector(EntitySelectorConfig(
                domain="light", integration="matter")),
        }))
