"""Hardware-independent VCU state-machine node."""

from pc_tools.common import (
    BMSStatus,
    Direction,
    InverterStatus,
    SystemStatus,
    VCUCommand,
    VCUState,
    VCUStatus,
    VirtualCANBus,
)


PRECHARGE_DURATION_SECONDS = 2.0
PEDAL_DRIVE_THRESHOLD_PERCENT = 5
FAULT_SYSTEM = 1
FAULT_BRAKE_THROTTLE = 2


class FakeVCU:
    def __init__(self, bus: VirtualCANBus) -> None:
        self.bus = bus
        self.state = VCUState.OFF
        self.ignition_on = False
        self.pedal_percent = 0
        self.brake_active = False
        self.direction = Direction.NEUTRAL
        self.fault_code = 0
        self._precharge_elapsed = 0.0
        self.bms_status: BMSStatus | None = None
        self.inverter_status: InverterStatus | None = None

    def _read_statuses(self) -> None:
        for frame in self.bus.receive_all():
            if frame.can_id == BMSStatus.CAN_ID:
                self.bms_status = BMSStatus.decode(frame.data)
            elif frame.can_id == InverterStatus.CAN_ID:
                self.inverter_status = InverterStatus.decode(frame.data)

    def update(self, dt: float) -> None:
        """Read status frames, advance the state machine, and publish outputs."""
        if dt < 0:
            raise ValueError("dt must not be negative")
        self._read_statuses()

        systems_available = self.bms_status is not None and self.inverter_status is not None
        critical_fault = systems_available and (
            self.bms_status.status == SystemStatus.FAULT
            or self.inverter_status.status == SystemStatus.FAULT
        )
        brake_throttle_fault = (
            self.brake_active
            and self.pedal_percent > PEDAL_DRIVE_THRESHOLD_PERCENT
        )

        if critical_fault:
            self.state = VCUState.FAULT
            self.fault_code = FAULT_SYSTEM
        elif brake_throttle_fault:
            self.state = VCUState.FAULT
            self.fault_code = FAULT_BRAKE_THROTTLE
        elif self.state == VCUState.OFF:
            if self.ignition_on and self.pedal_percent == 0 and systems_available:
                self.state = VCUState.PRECHARGE
                self._precharge_elapsed = 0.0
        elif self.state == VCUState.PRECHARGE:
            if not self.ignition_on:
                self.state = VCUState.OFF
            else:
                self._precharge_elapsed += dt
                if self._precharge_elapsed >= PRECHARGE_DURATION_SECONDS - 1e-9:
                    self.state = VCUState.READY
        elif self.state == VCUState.READY:
            if not self.ignition_on:
                self.state = VCUState.OFF
            elif (
                self.direction != Direction.NEUTRAL
                and self.pedal_percent > PEDAL_DRIVE_THRESHOLD_PERCENT
                and not self.brake_active
            ):
                self.state = VCUState.DRIVE
        elif self.state == VCUState.DRIVE and not self.ignition_on:
            self.state = VCUState.OFF

        self._publish()

    def _publish(self) -> None:
        inverter_enable = self.state in (VCUState.READY, VCUState.DRIVE)
        torque = self.pedal_percent if self.state == VCUState.DRIVE else 0
        command = VCUCommand(inverter_enable, self.direction, torque, self.state)
        status = VCUStatus(
            self.state,
            self.pedal_percent,
            self.brake_active,
            self.direction,
            self.fault_code,
        )
        self.bus.send(VCUCommand.CAN_ID, command.encode())
        self.bus.send(VCUStatus.CAN_ID, status.encode())


def main() -> None:
    bus = VirtualCANBus()
    vcu = FakeVCU(bus)
    vcu.update(0.1)
    print("Fake VCU state:", vcu.state.name)


if __name__ == "__main__":
    main()

