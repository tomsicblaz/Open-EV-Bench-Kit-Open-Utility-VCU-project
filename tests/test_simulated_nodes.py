"""Small consistency tests across simulated node models."""

import unittest

from pc_tools.common import BMSStatus, VirtualCANBus
from pc_tools.fake_bms.main import FakeBMS


class FakeBMSTests(unittest.TestCase):
    def test_pack_current_follows_positive_traction_current(self) -> None:
        bus = VirtualCANBus()
        bms = FakeBMS(bus)
        bms.set_traction_current(25.0)
        bms.update(0.1)

        frame = bus.receive_for_node("test")[0]
        status = BMSStatus.decode(frame.data)
        self.assertEqual(status.pack_current, 25.0)

    def test_negative_regen_current_is_not_modeled(self) -> None:
        bus = VirtualCANBus()
        bms = FakeBMS(bus)
        bms.set_traction_current(-10.0)
        self.assertEqual(bms.status.pack_current, 0.0)


if __name__ == "__main__":
    unittest.main()

