"""Round-trip tests for all initial CAN messages."""

import unittest

from pc_tools.common import (
    BMSStatus,
    Direction,
    InverterStatus,
    SystemStatus,
    VCUCommand,
    VCUState,
    VCUStatus,
)


class CANMessageRoundTripTests(unittest.TestCase):
    def assert_round_trip(self, message: object) -> None:
        payload = message.encode()  # type: ignore[attr-defined]
        self.assertEqual(len(payload), 8)
        self.assertEqual(type(message).decode(payload), message)

    def test_vcu_command(self) -> None:
        self.assert_round_trip(VCUCommand(True, Direction.FORWARD, 42, VCUState.DRIVE))

    def test_inverter_status(self) -> None:
        self.assert_round_trip(InverterStatus(2400, 18.5, 41, 38, SystemStatus.OK, 0))

    def test_bms_status(self) -> None:
        self.assert_round_trip(BMSStatus(320.5, -12.3, 79, 26, SystemStatus.WARNING, 4))

    def test_vcu_status(self) -> None:
        self.assert_round_trip(VCUStatus(VCUState.READY, 0, False, Direction.FORWARD, 0))

    def test_rejects_wrong_payload_length(self) -> None:
        with self.assertRaises(ValueError):
            VCUCommand.decode(b"\x00" * 7)


if __name__ == "__main__":
    unittest.main()

