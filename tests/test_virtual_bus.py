"""Broadcast behavior tests for the in-memory virtual CAN bus."""

import unittest

from pc_tools.common import VirtualCANBus


class VirtualCANBusBroadcastTests(unittest.TestCase):
    def test_receivers_read_same_frame_independently(self) -> None:
        bus = VirtualCANBus()
        bus.send(0x300, bytes(range(8)))

        vcu_frames = bus.receive_for_node("vcu")
        logger_frames = bus.receive_for_node("logger")

        self.assertEqual(vcu_frames, logger_frames)
        self.assertEqual(len(vcu_frames), 1)

    def test_reading_one_receiver_does_not_consume_for_another(self) -> None:
        bus = VirtualCANBus()
        bus.send(0x200, b"\x00" * 8)

        self.assertEqual(len(bus.receive_for_node("vcu")), 1)
        self.assertEqual(bus.receive_for_node("vcu"), [])
        self.assertEqual(len(bus.receive_for_node("logger")), 1)


if __name__ == "__main__":
    unittest.main()

