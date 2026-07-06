"""Hardware-independent VCU state-machine node."""

from pc_tools.common import (
    BMSStatus,
    Direction,
    InverterStatus,
    SystemStatus,
    VCUCommand,
    VCUFaultCode,
    VCUState,
    VCUStatus,
    VirtualCANBus,
)


PRECHARGE_DURATION_SECONDS = 2.0
PEDAL_DRIVE_THRESHOLD_PERCENT = 5
CAN_TIMEOUT_SECONDS = 0.5
FAULT_SYSTEM = VCUFaultCode.SYSTEM_FAULT
FAULT_BRAKE_THROTTLE = VCUFaultCode.BRAKE_THROTTLE
CAN_TIMEOUT_BMS = VCUFaultCode.CAN_TIMEOUT_BMS
CAN_TIMEOUT_INVERTER = VCUFaultCode.CAN_TIMEOUT_INVERTER
FAULT_ESTOP = VCUFaultCode.ESTOP_ACTIVE


class FakeVCU:
    NODE_NAME = "vcu"
    COMMAND_TX_PERIOD_SECONDS = 0.1
    STATUS_TX_PERIOD_SECONDS = 0.1

    def __init__(
        self,
        bus: VirtualCANBus,
        command_tx_period_seconds: float = COMMAND_TX_PERIOD_SECONDS,
        status_tx_period_seconds: float = STATUS_TX_PERIOD_SECONDS,
    ) -> None:
        if command_tx_period_seconds <= 0 or status_tx_period_seconds <= 0:
            raise ValueError("transmit periods must be positive")
        self.bus = bus
        self.command_tx_period_seconds = command_tx_period_seconds
        self.status_tx_period_seconds = status_tx_period_seconds
        self.state = VCUState.OFF
        self.ignition_on = False
        self.pedal_percent = 0
        self.brake_active = False
        self.e_stop_active = False
        self.direction = Direction.NEUTRAL
        self.fault_code = VCUFaultCode.NONE
        self._precharge_elapsed = 0.0
        self._command_tx_elapsed = 0.0
        self._status_tx_elapsed = 0.0
        self._bms_rx_elapsed = 0.0
        self._inverter_rx_elapsed = 0.0
        self.bms_status: BMSStatus | None = None
        self.inverter_status: InverterStatus | None = None

    def _read_statuses(self) -> None:
        for frame in self.bus.receive_for_node(self.NODE_NAME):
            if frame.can_id == BMSStatus.CAN_ID:
                self.bms_status = BMSStatus.decode(frame.data)
                self._bms_rx_elapsed = 0.0
            elif frame.can_id == InverterStatus.CAN_ID:
                self.inverter_status = InverterStatus.decode(frame.data)
                self._inverter_rx_elapsed = 0.0

    def update(self, dt: float) -> None:
        """Read status frames, advance the state machine, and publish outputs."""
        if dt < 0:
            raise ValueError("dt must not be negative")
        self._bms_rx_elapsed += dt
        self._inverter_rx_elapsed += dt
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
        bms_timeout = self._bms_rx_elapsed > CAN_TIMEOUT_SECONDS + 1e-12
        inverter_timeout = self._inverter_rx_elapsed > CAN_TIMEOUT_SECONDS + 1e-12

        if self.e_stop_active:
            self.state = VCUState.FAULT
            self.fault_code = FAULT_ESTOP
        elif bms_timeout:
            self.state = VCUState.FAULT
            self.fault_code = CAN_TIMEOUT_BMS
        elif inverter_timeout:
            self.state = VCUState.FAULT
            self.fault_code = CAN_TIMEOUT_INVERTER
        elif critical_fault:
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

        self._publish(dt)

    def _publish(self, dt: float) -> None:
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
        self._command_tx_elapsed += dt
        self._status_tx_elapsed += dt
        while self._command_tx_elapsed >= self.command_tx_period_seconds - 1e-12:
            self.bus.send(VCUCommand.CAN_ID, command.encode())
            self._command_tx_elapsed -= self.command_tx_period_seconds
        while self._status_tx_elapsed >= self.status_tx_period_seconds - 1e-12:
            self.bus.send(VCUStatus.CAN_ID, status.encode())
            self._status_tx_elapsed -= self.status_tx_period_seconds

    def reset_fault(self) -> None:
        """Clear the latched VCU fault and return to OFF.

        Active fault inputs are evaluated again on the next update and can
        immediately return the VCU to FAULT.
        """
        self.state = VCUState.OFF
        self.fault_code = VCUFaultCode.NONE
        self._precharge_elapsed = 0.0
        self._bms_rx_elapsed = 0.0
        self._inverter_rx_elapsed = 0.0


def main() -> None:
    bus = VirtualCANBus()
    vcu = FakeVCU(bus)
    vcu.update(0.1)
    print("Fake VCU state:", vcu.state.name)


if __name__ == "__main__":
    main()
