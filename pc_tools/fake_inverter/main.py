"""Fake inverter node for the virtual CAN simulation."""

from dataclasses import replace

from pc_tools.common import (
    Direction,
    InverterStatus,
    SystemStatus,
    VCUCommand,
    VirtualCANBus,
)


class FakeInverter:
    def __init__(self) -> None:
        self.command: VCUCommand | None = None
        self.status = InverterStatus(
            motor_rpm=0,
            dc_current=0.0,
            inverter_temp=25,
            motor_temp=25,
            status=SystemStatus.OK,
        )

    def read_commands(self, bus: VirtualCANBus) -> None:
        for frame in bus.receive_all():
            if frame.can_id == VCUCommand.CAN_ID:
                self.command = VCUCommand.decode(frame.data)

    def update(self, elapsed_seconds: float) -> None:
        """Apply a deliberately simple, deterministic motor model."""
        del elapsed_seconds
        command = self.command
        if command is None or not command.inverter_enable:
            self.status = replace(self.status, motor_rpm=0, dc_current=0.0)
            return

        sign = -1 if command.direction == Direction.REVERSE else 1
        self.status = replace(
            self.status,
            motor_rpm=sign * command.torque_request_percent * 30,
            dc_current=command.torque_request_percent * 0.5,
        )

    def publish(self, bus: VirtualCANBus) -> None:
        bus.send(InverterStatus.CAN_ID, self.status.encode())


def main() -> None:
    bus = VirtualCANBus()
    inverter = FakeInverter()
    inverter.read_commands(bus)
    inverter.update(0.1)
    inverter.publish(bus)
    print("Fake inverter sent:", inverter.status)


if __name__ == "__main__":
    main()
