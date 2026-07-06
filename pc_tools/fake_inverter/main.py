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
    NODE_NAME = "inverter"
    TX_PERIOD_SECONDS = 0.1

    def __init__(
        self,
        bus: VirtualCANBus,
        tx_period_seconds: float = TX_PERIOD_SECONDS,
    ) -> None:
        if tx_period_seconds <= 0:
            raise ValueError("tx_period_seconds must be positive")
        self.bus = bus
        self.tx_period_seconds = tx_period_seconds
        self._tx_elapsed = 0.0
        self.command: VCUCommand | None = None
        self.status = InverterStatus(
            motor_rpm=0,
            dc_current=0.0,
            inverter_temp=25,
            motor_temp=25,
            status=SystemStatus.OK,
        )

    def _read_commands(self) -> None:
        for frame in self.bus.receive_for_node(self.NODE_NAME):
            if frame.can_id == VCUCommand.CAN_ID:
                self.command = VCUCommand.decode(frame.data)

    def update(self, elapsed_seconds: float) -> None:
        """Apply a deliberately simple, deterministic motor model."""
        if elapsed_seconds < 0:
            raise ValueError("elapsed_seconds must not be negative")
        self._read_commands()
        command = self.command
        if self.status.status == SystemStatus.FAULT:
            self.status = replace(self.status, motor_rpm=0, dc_current=0.0)
        elif command is None or not command.inverter_enable:
            self.status = replace(self.status, motor_rpm=0, dc_current=0.0)
        else:
            sign = -1 if command.direction == Direction.REVERSE else 1
            self.status = replace(
                self.status,
                motor_rpm=sign * command.torque_request_percent * 30,
                dc_current=command.torque_request_percent * 0.5,
            )
        self._tx_elapsed += elapsed_seconds
        while self._tx_elapsed >= self.tx_period_seconds - 1e-12:
            self.bus.send(InverterStatus.CAN_ID, self.status.encode())
            self._tx_elapsed -= self.tx_period_seconds

    def inject_fault(self, fault_code: int = 1) -> None:
        self.status = replace(
            self.status,
            motor_rpm=0,
            dc_current=0.0,
            status=SystemStatus.FAULT,
            fault_code=fault_code,
        )

    def reset_fault(self) -> None:
        self.status = replace(
            self.status,
            status=SystemStatus.OK,
            fault_code=0,
        )


def main() -> None:
    bus = VirtualCANBus()
    inverter = FakeInverter(bus)
    inverter.update(0.1)
    print("Fake inverter sent:", inverter.status)


if __name__ == "__main__":
    main()
