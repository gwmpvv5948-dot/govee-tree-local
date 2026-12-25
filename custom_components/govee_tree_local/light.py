"""One global light and three locally estimated RGB heads."""
from homeassistant.components.light import ColorMode, LightEntity, LightEntityFeature
from . import TreeEntity
from .effects import ALL_EFFECTS, HEADS, IDLE


class Lamp(TreeEntity, LightEntity):
    _attr_supported_color_modes = {ColorMode.RGB, ColorMode.COLOR_TEMP}
    _attr_min_color_temp_kelvin = 2000
    _attr_max_color_temp_kelvin = 9000
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = ALL_EFFECTS

    @property
    def is_on(self):
        return self.status.get("on")

    @property
    def color_mode(self):
        return ColorMode.COLOR_TEMP if self.status.get("kelvin") else ColorMode.RGB

    @property
    def color_temp_kelvin(self):
        return self.status.get("kelvin")

    @property
    def rgb_color(self):
        return self.status.get("rgb") if not self.color_temp_kelvin else None

    @property
    def brightness(self):
        return self.status.get("brightness")

    @property
    def effect(self):
        return self.coordinator.effect

    @property
    def extra_state_attributes(self):
        return {"status_source": self.coordinator.matter or "devStatus",
                "last_requested_effect": self.effect, "effect_verified": False}

    async def async_turn_on(self, **kwargs):
        await self.coordinator.command(brightness=kwargs.get("brightness"),
            rgb=kwargs.get("rgb_color"), kelvin=kwargs.get("color_temp_kelvin"),
            effect=kwargs.get("effect"))

    async def async_turn_off(self, **kwargs):
        await self.coordinator.command(on=False)


class Head(TreeEntity, LightEntity):
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB
    _attr_assumed_state = True

    def __init__(self, tree, index):
        super().__init__(tree, f"head_{index}", HEADS[index])
        self.index = index

    @property
    def values(self):
        return self.coordinator.heads[self.index] or {}

    @property
    def is_on(self):
        if not self.status.get("on"):
            return False
        return self.values.get("on", True)

    @property
    def brightness(self):
        return self.values.get("brightness")

    @property
    def rgb_color(self):
        return self.values.get("rgb")

    @property
    def extra_state_attributes(self):
        tree = self.coordinator
        return {"status_source": tree.origin[self.index] if self.values else
                ("Effekt" if tree.effect not in (None, IDLE) else "Gesamtzustand angenommen"),
                "individually_verified": False}

    async def async_turn_on(self, **kwargs):
        await self.coordinator.command(index=self.index, brightness=kwargs.get("brightness"),
                                       rgb=kwargs.get("rgb_color"))

    async def async_turn_off(self, **kwargs):
        await self.coordinator.command(index=self.index, on=False)


async def async_setup_entry(hass, entry, async_add_entities):
    tree = entry.runtime_data
    async_add_entities([Lamp(tree, "master", None), *(Head(tree, i) for i in range(3))])
