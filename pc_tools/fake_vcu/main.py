"""Hardware-independent VCU state-machine simulation."""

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
from pc_tools.fake_bms.main import FakeBMS
from pc_tools.fake_inverter.main import FakeInverter


PRECHARGE_TICKS = 2
PEDAL_DRIVE_THRESHOLD_PERCENT = 5


class FakeVCU:
    def __init__(self) -> None:
        self.state = VCUState.OFF
        self.ignition_on = False
        self.pedal_percent = 0
        self.brake_active = False
        self.direction = Direction.NEUTRAL
        self.fault_code = 0
        self._precharge_ticks = 0
        self._bms_status: BMSStatus | None = None
        self._inverter_status: InverterStatus | None = None

    def read_statuses(self, bus: VirtualCANBus) -> None:
        for frame in bus.receive_all():
            if frame.can_id == BMSStatus.CAN_ID:
                self._bms_status = BMSStatus.decode(frame.data)
            elif frame.can_id == InverterStatus.CAN_ID:
                self._inverter_status = InverterStatus.decode(frame.data)

    def update(self) -> None:
        systems_available = self._bms_status is not None and self._inverter_status is not None
        critical_fault = systems_available and (
            self._bms_status.status == SystemStatus.FAULT
            or self._inverter_status.status == SystemStatus.FAULT
        )
        input_fault = self.brake_active and self.pedal_percent > PEDAL_DRIVE_THRESHOLD_PERCENT

        if critical_fault or input_fault:
            self.state = VCUState.FAULT
            self.fault_code = 1
        elif self.state == VCUState.OFF:
            if self.ignition_on and self.pedal_percent == 0 and systems_available:
                self.state = VCUState.PRECHARGE
                self._precharge_ticks = 0
        elif self.state == VCUState.PRECHARGE:
            if not self.ignition_on:
                self.state = VCUState.OFF
            else:
                self._precharge_ticks += 1
                if self._precharge_ticks >= PRECHARGE_TICKS:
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

    def publish(self, bus: VirtualCANBus) -> None:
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
        bus.send(VCUCommand.CAN_ID, command.encode())
        bus.send(VCUStatus.CAN_ID, status.encode())


def run_simulation(verbose: bool = True) -> VirtualCANBus:
    bus = VirtualCANBus()
    bms = FakeBMS()
    inverter = FakeInverter()
    vcu = FakeVCU()

    # Pedal remains zero through precharge, then rises to request drive torque.
    for tick in range(5):
        vcu.ignition_on = True
        vcu.direction = Direction.FORWARD
        vcu.pedal_percent = 25 if tick >= 3 else 0

        bms.update(0.1)
        bms.publish(bus)
        inverter.read_commands(bus)
        inverter.update(0.1)
        inverter.publish(bus)
        vcu.read_statuses(bus)
        vcu.update()
        vcu.publish(bus)

        if verbose:
            print(f"tick={tick} state={vcu.state.name} pedal={vcu.pedal_percent}%")

    return bus


def main() -> None:
    bus = run_simulation()
    print(f"Simulation produced {len(bus.receive_all())} CAN frames")


if __name__ == "__main__":
    main()
