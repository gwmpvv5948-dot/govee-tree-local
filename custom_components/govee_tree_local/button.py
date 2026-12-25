from homeassistant.components.button import ButtonEntity
from . import TreeEntity
from .effects import IDLE


class Refresh(TreeEntity, ButtonEntity):
    @property
    def available(self):
        return True

    async def async_press(self):
        await self.coordinator.async_refresh()


class Stop(TreeEntity, ButtonEntity):
    async def async_press(self):
        if self.status.get("on"):
            await self.coordinator.command(effect=IDLE)


async def async_setup_entry(hass, entry, async_add_entities):
    tree = entry.runtime_data
    async_add_entities([Refresh(tree, "refresh", "Status aktualisieren"),
                        Stop(tree, "stop", "Effekt stoppen")])
