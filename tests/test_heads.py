import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from homeassistant.core import HomeAssistant
from custom_components.govee_tree_local.controller import Tree, EFFECTS


class HeadTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        hass = HomeAssistant("/tmp")
        entry = MagicMock(data={"host": "127.0.0.1", "matter": "light.test"}, entry_id="test")
        import asyncio
        self.t = Tree(hass, entry, asyncio.Lock())
        self.addCleanup(self.t.close)
        self.t.send = MagicMock()
        self.t.segment = MagicMock()
        self.t.store = MagicMock()
        self.t.query = AsyncMock(return_value=dict(on=True, kelvin=2702, rgb=(255,167,88)))
        self.t.data = await self.t._async_update_data()

    async def test_masks(self):
        for i, mask in enumerate([4,2,1]):
            await self.t.head(self.t.data,i,True,128,(255,0,0))
            self.t.segment.assert_called_with(mask,[128,0,0])

    async def test_first_head(self):
        await self.t.head({"on":False},0,True,255,(0,255,0))
        self.assertEqual([x.args[0] for x in self.t.segment.call_args_list],[3,4])

    async def test_matter_stale_and_change(self):
        t = self.t
        t.master(t.data, None, (255,255,255), None, None)
        await t.head(t.data,0,True,255,(255,0,0))
        t.data = await t._async_update_data()
        self.assertEqual(t.heads[0]['rgb'], (255,0,0))
        t.query.return_value = dict(on=True,kelvin=4000,rgb=None)
        await t._async_update_data()
        self.assertEqual(t.heads,[None]*3)

    async def test_animation(self):
        t = self.t
        t.effect = EFFECTS[0]
        t.animate()
        self.assertEqual(t.segment.call_args.args[0],4)

    async def test_storage(self):
        t = self.t
        t.store.async_load = AsyncMock(return_value={"heads":[1,2,3]})
        await t.restore()
        self.assertEqual(t.heads,[3,2,1])
        t.store.async_load.return_value = t.snapshot()
        await t.restore()
        self.assertEqual(t.heads,[3,2,1])
