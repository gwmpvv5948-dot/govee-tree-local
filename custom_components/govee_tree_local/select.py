from homeassistant.components.select import SelectEntity
from . import TreeEntity
from .effects import ALL_EFFECTS, SPEEDS


class Effect(TreeEntity, SelectEntity):
    _attr_options = ALL_EFFECTS

    @property
    def current_option(self):
        return self.coordinator.effect

    async def async_select_option(self, option):
        await self.coordinator.command(effect=option)


class Speed(TreeEntity, SelectEntity):
    _attr_options = list(SPEEDS)

    @property
    def current_option(self):
        return self.coordinator.speed

    async def async_select_option(self, option):
        self.coordinator.speed = option
        self.coordinator.save()
        self.async_write_ha_state()


async def async_setup_entry(hass, entry, async_add_entities):
    tree = entry.runtime_data
    async_add_entities([Effect(tree, "effect", "Effekt"), Speed(tree, "speed", "Tempo")])
