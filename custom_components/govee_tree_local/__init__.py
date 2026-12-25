"""Govee Tree Local for the H60B2."""
import asyncio
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .controller import DOMAIN, Tree

PLATFORMS = ["light", "select", "text", "binary_sensor", "button"]


async def async_setup_entry(hass, entry):
    lock = hass.data.setdefault(DOMAIN, asyncio.Lock())
    tree = entry.runtime_data = Tree(hass, entry, lock)
    entry.async_on_unload(tree.close)
    await tree.restore()
    await tree.async_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if tree.matter:
        async def changed(event):
            await tree.async_request_refresh()
        entry.async_on_unload(async_track_state_change_event(hass, [tree.matter], changed))
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


class TreeEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, tree, key, name):
        super().__init__(tree)
        self._attr_name = name
        self._attr_unique_id = f"{tree.host}_{key}"
        self._attr_device_info = dict(
            identifiers={(DOMAIN, tree.host)}, name="Govee Tree Local",
            manufacturer="Govee", model="Tree Floor Lamp H60B2",
        )

    @property
    def status(self):
        return self.coordinator.data or {}
