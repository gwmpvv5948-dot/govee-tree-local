from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from . import TreeEntity


class Status(TreeEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def available(self):
        return True

    @property
    def is_on(self):
        return self.coordinator.last_update_success and self.coordinator.data is not None

    @property
    def extra_state_attributes(self):
        return {"status_source": self.coordinator.matter or "devStatus"}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Status(entry.runtime_data, "connection", "Statusquelle")])
