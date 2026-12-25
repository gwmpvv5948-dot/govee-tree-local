from homeassistant.components.text import TextEntity
from . import TreeEntity
from .effects import palette


class Pair(TreeEntity, TextEntity):
    _attr_native_min = 15
    _attr_native_max = 15
    _attr_pattern = "^#[0-9a-fA-F]{6},#[0-9a-fA-F]{6}$"

    @property
    def native_value(self):
        return self.coordinator.pair

    async def async_set_value(self, value):
        palette(value)
        self.coordinator.pair = value.upper()
        self.coordinator.save()
        self.async_write_ha_state()


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Pair(entry.runtime_data, "pair", "Farbpaar")])
