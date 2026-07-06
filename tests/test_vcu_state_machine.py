"""Tests for the hardware-independent fake VCU state machine."""

import unittest

from pc_tools.common import (
    BMSStatus,
    Direction,
    InverterStatus,
    SystemStatus,
    VCUState,
    VirtualCANBus,
)
from pc_tools.fake_vcu.main import (
    CAN_TIMEOUT_BMS,
    CAN_TIMEOUT_INVERTER,
    FAULT_BRAKE_THROTTLE,
    FAULT_SYSTEM,
    FakeVCU,
    PRECHARGE_DURATION_SECONDS,
)


def publish_system_statuses(
    bus: VirtualCANBus,
    bms_status: SystemStatus = SystemStatus.OK,
) -> None:
    bms = BMSStatus(320.0, 0.0, 80, 25, bms_status, int(bms_status == SystemStatus.FAULT))
    inverter = InverterStatus(0, 0.0, 25, 25, SystemStatus.OK, 0)
    bus.send(BMSStatus.CAN_ID, bms.encode())
    bus.send(InverterStatus.CAN_ID, inverter.encode())


class FakeVCUStateMachineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bus = VirtualCANBus()
        self.vcu = FakeVCU(self.bus)
        publish_system_statuses(self.bus)

    def enter_precharge(self) -> None:
        self.vcu.ignition_on = True
        self.vcu.update(0.1)
        self.assertEqual(self.vcu.state, VCUState.PRECHARGE)

    def enter_ready(self) -> None:
        self.enter_precharge()
        steps = round(PRECHARGE_DURATION_SECONDS / 0.1)
        for _ in range(steps):
            publish_system_statuses(self.bus)
            self.vcu.update(0.1)
        self.assertEqual(self.vcu.state, VCUState.READY)

    def test_off_to_precharge(self) -> None:
        self.enter_precharge()

    def test_precharge_to_ready(self) -> None:
        self.enter_ready()

    def test_ready_to_drive(self) -> None:
        self.enter_ready()
        self.vcu.direction = Direction.FORWARD
        self.vcu.pedal_percent = 20
        publish_system_statuses(self.bus)
        self.vcu.update(0.1)
        self.assertEqual(self.vcu.state, VCUState.DRIVE)

    def test_bms_fault_forces_fault_from_any_operating_state(self) -> None:
        for starting_state in (
            VCUState.OFF,
            VCUState.PRECHARGE,
            VCUState.READY,
            VCUState.DRIVE,
        ):
            with self.subTest(starting_state=starting_state):
                bus = VirtualCANBus()
                vcu = FakeVCU(bus)
                vcu.state = starting_state
                publish_system_statuses(bus, bms_status=SystemStatus.FAULT)
                vcu.update(0.1)
                self.assertEqual(vcu.state, VCUState.FAULT)
                self.assertEqual(vcu.fault_code, FAULT_SYSTEM)

    def test_brake_throttle_conflict_causes_fault(self) -> None:
        self.enter_ready()
        self.vcu.pedal_percent = 20
        self.vcu.brake_active = True
        publish_system_statuses(self.bus)
        self.vcu.update(0.1)
        self.assertEqual(self.vcu.state, VCUState.FAULT)
        self.assertEqual(self.vcu.fault_code, FAULT_BRAKE_THROTTLE)

    def test_bms_timeout_causes_fault(self) -> None:
        self.vcu.update(0.1)  # Consume the initial healthy status frames.
        for _ in range(6):
            inverter = InverterStatus(0, 0.0, 25, 25, SystemStatus.OK, 0)
            self.bus.send(InverterStatus.CAN_ID, inverter.encode())
            self.vcu.update(0.1)
        self.assertEqual(self.vcu.state, VCUState.FAULT)
        self.assertEqual(self.vcu.fault_code, CAN_TIMEOUT_BMS)

    def test_inverter_timeout_causes_fault(self) -> None:
        self.vcu.update(0.1)  # Consume the initial healthy status frames.
        for _ in range(6):
            bms = BMSStatus(320.0, 0.0, 80, 25, SystemStatus.OK, 0)
            self.bus.send(BMSStatus.CAN_ID, bms.encode())
            self.vcu.update(0.1)
        self.assertEqual(self.vcu.state, VCUState.FAULT)
        self.assertEqual(self.vcu.fault_code, CAN_TIMEOUT_INVERTER)


if __name__ == "__main__":
    unittest.main()
