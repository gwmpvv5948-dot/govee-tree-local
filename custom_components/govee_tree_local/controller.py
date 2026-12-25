"""One local controller per lamp. No state writes via the Matter entity."""
import asyncio
from contextlib import suppress
from datetime import timedelta
import json
import logging
import socket

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .effects import DEFAULT, EFFECTS, IDLE, PERIOD, SCENES, SPEEDS, packet, palette, pixel, scene

DOMAIN = "govee_tree_local"
_LOG = logging.getLogger(__name__)
WHITE = (255, 255, 255)
# Physical H60B2 mask order, verified visually from top to bottom.
MASKS = (4, 2, 1)


class Tree(DataUpdateCoordinator):
    def __init__(self, hass, entry, query_lock):
        super().__init__(hass, _LOG, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(seconds=15))
        self.host = entry.data["host"]
        self.matter = entry.data.get("matter")
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.query_lock = query_lock
        self.observed = None
        self.lock = asyncio.Lock()
        self.heads = [None] * 3
        self.origin = ["unbekannt"] * 3
        self.effect = None
        self.speed = "Normal"
        self.pair = DEFAULT
        self.timer = None
        self.tick = 0
        self.tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.tx.setblocking(False)

    async def restore(self):
        saved = await self.store.async_load() or {}
        self.heads = saved.get("heads", self.heads)
        if "masks" not in saved:
            # v0.1.0 stored head values in ascending mask order.
            self.heads = list(reversed(self.heads))
        self.origin = ["wiederhergestellt" if h else "unbekannt" for h in self.heads]
        self.speed = saved.get("speed", self.speed)
        self.pair = saved.get("pair", self.pair)
        self.effect = saved.get("effect")
        if self.effect in EFFECTS:
            self.effect = None
            self.heads = [None] * 3
            self.origin = ["unbekannt"] * 3

    def snapshot(self):
        return dict(masks=list(MASKS), heads=self.heads, speed=self.speed, pair=self.pair, effect=self.effect)

    def save(self):
        self.store.async_delay_save(self.snapshot, 1)

    def close(self):
        self.cancel()
        self.tx.close()

    def cancel(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None

    def send(self, cmd, data):
        msg = json.dumps({"msg": {"cmd": cmd, "data": data}}).encode()
        self.tx.sendto(msg, (self.host, 4003))

    def segment(self, mask, rgb):
        self.send("ptReal", packet([51, 5, 21, 1, *rgb, 0, 0, 0, 0, 0, mask]))

    async def query(self):
        if self.matter:
            state = self.hass.states.get(self.matter)
            if not state or state.state not in ("on", "off"):
                raise UpdateFailed("Matter-Status nicht verfügbar")
            attrs = state.attributes
            return dict(on=state.state == "on", brightness=attrs.get("brightness"),
                        rgb=attrs.get("rgb_color"), kelvin=attrs.get("color_temp_kelvin")
                        if attrs.get("color_mode") == "color_temp" else None)
        async with self.query_lock:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx:
                rx.setblocking(False)
                rx.bind(("", 4002))
                for _ in range(2):
                    self.send("devStatus", {})
                    with suppress(TimeoutError):
                        async with asyncio.timeout(1.8):
                            while True:
                                raw, peer = await self.hass.loop.sock_recvfrom(rx, 4096)
                                if peer[0] != self.host:
                                    continue
                                msg = json.loads(raw)["msg"]
                                if msg["cmd"] != "devStatus":
                                    continue
                                d = msg["data"]
                                return dict(on=bool(d["onOff"]),
                                            brightness=round(d["brightness"] * 255 / 100),
                                            rgb=tuple(d["color"][k] for k in "rgb"),
                                            kelvin=d.get("colorTemInKelvin") or None)
        raise UpdateFailed("Keine LAN-Antwort")

    async def _async_update_data(self):
        async with self.lock:
            try:
                current = await self.query()
            except (OSError, KeyError, ValueError, TypeError) as err:
                raise UpdateFailed(str(err)) from err
            # Compare two physical observations. self.data may contain a
            # pending local color while Matter still reports a previous CCT.
            old = self.observed
            self.observed = current.copy()
            if not current["on"]:
                self.cancel()
                if self.effect in EFFECTS:
                    self.effect = None
                    self.save()
            changed_color = old and (
                old.get("kelvin") != current["kelvin"]
                or (not current["kelvin"] and
                    tuple(old.get("rgb") or ()) != tuple(current["rgb"] or ()))
            )
            if old and current["on"] and (
                (not old["on"] and not (self.data or {}).get("on"))
                or (old["on"] and self.effect not in EFFECTS and changed_color)
            ):
                self.cancel()
                self.effect = None
                self.heads = [None] * 3
                self.origin = ["unbekannt"] * 3
                self.save()
            return current.copy()

    def async_set_update_error(self, err):
        self.cancel()
        if self.effect in EFFECTS:
            self.effect = None
            self.save()
        super().async_set_update_error(err)

    def animate(self):
        if self.effect not in EFFECTS:
            return
        step, slot = divmod(self.tick, 3)
        i = (step - slot) % 3 if self.effect in (EFFECTS[4], EFFECTS[6]) else slot
        try:
            self.segment(MASKS[i], pixel(self.effect, step, i, palette(self.pair)))
        except OSError as err:
            self.timer = None
            self.effect = None
            self.save()
            self.async_set_update_error(UpdateFailed(str(err)))
            return
        self.tick += 1
        self.timer = self.hass.loop.call_later(PERIOD * SPEEDS[self.speed], self.animate)

    async def command(self, *, index=None, on=True, brightness=None, rgb=None,
                      kelvin=None, effect=None):
        async with self.lock:
            data = dict(self.data or {})
            if index is None and on and not data.get("on") and not (rgb or kelvin or effect):
                self.heads = [None] * 3
                self.origin = ["unbekannt"] * 3
                self.effect = None
            try:
                if index is None and not on:
                    self.cancel()
                    self.send("turn", {"value": 0})
                    data["on"] = False
                    if self.effect in EFFECTS:
                        self.effect = None
                else:
                    if not data.get("on") and on:
                        self.send("turn", {"value": 1})
                        await asyncio.sleep(.2)
                    if index is not None:
                        await self.head(data, index, on, brightness, rgb)
                    else:
                        self.master(data, brightness, rgb, kelvin, effect)
            except OSError as exc:
                raise HomeAssistantError(str(exc)) from exc
            self.save()
            self.async_set_updated_data(data)

    async def head(self, data, i, on, brightness, rgb):
        self.cancel()
        previous = self.heads[i] or {}
        rgb = tuple(rgb or previous.get("rgb", WHITE))
        level = brightness if brightness is not None else previous.get("brightness", 255)
        enabled = bool(on and level and any(rgb))
        if not data.get("on") and enabled:
            self.segment(7 ^ MASKS[i], (0, 0, 0))
            await asyncio.sleep(.12)
            self.heads = [dict(on=False, rgb=WHITE, brightness=255) for _ in range(3)]
            self.origin = ["angenommen"] * 3
        if data.get("on") or enabled:
            self.segment(MASKS[i], [round(c * level / 255) if enabled else 0 for c in rgb])
        self.heads[i] = dict(on=enabled, brightness=level or 255, rgb=rgb if any(rgb) else WHITE)
        self.origin[i] = "angenommen"
        self.effect = IDLE
        if enabled:
            data["on"] = True
        elif all(h and not h["on"] for h in self.heads):
            self.send("turn", {"value": 0})
            data["on"] = False

    def master(self, data, brightness, rgb, kelvin, effect):
        data["on"] = True
        if brightness is not None:
            value = max(1, round(100 * brightness / 255))
            self.send("brightness", {"value": value})
            data["brightness"] = round(value * 255 / 100)
        if effect == IDLE:
            kelvin = 4200
        if effect in SCENES or effect in EFFECTS:
            self.cancel()
            self.effect = effect
            self.heads = [None] * 3
            self.origin = ["Effekt"] * 3
            if effect in SCENES:
                self.send("ptReal", scene(*SCENES[effect]))
            else:
                self.tick = 0
                self.animate()
        elif rgb is not None or kelvin:
            self.cancel()
            color = (0, 0, 0) if kelvin else tuple(rgb)
            self.send("colorwc", dict(color=dict(zip("rgb", color)), colorTemInKelvin=kelvin or 0))
            data.update(rgb=color, kelvin=kelvin or None)
            self.effect = IDLE
            self.heads = [dict(on=True, brightness=255, rgb=WHITE if kelvin else color)
                          for _ in range(3)]
            self.origin = ["angenommen"] * 3
