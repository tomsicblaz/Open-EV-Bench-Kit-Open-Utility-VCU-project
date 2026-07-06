"""Run all simulated CAN nodes on one shared in-memory bus."""

from pc_tools.can_logger.main import CANLogger
from pc_tools.common import Direction, VirtualCANBus
from pc_tools.fake_bms.main import FakeBMS
from pc_tools.fake_inverter.main import FakeInverter
from pc_tools.fake_vcu.main import FakeVCU


DT_SECONDS = 0.1
SIMULATION_DURATION_SECONDS = 8.0


def _print_summary(time_seconds: float, vcu: FakeVCU) -> None:
    bms = vcu.bms_status
    inverter = vcu.inverter_status
    pack_voltage = bms.pack_voltage if bms else 0.0
    soc = bms.soc if bms else 0
    motor_rpm = inverter.motor_rpm if inverter else 0
    current = inverter.dc_current if inverter else 0.0
    print(
        f"{time_seconds:4.1f}s  "
        f"state={vcu.state.name:<9} "
        f"pedal={vcu.pedal_percent:3d}% "
        f"direction={vcu.direction.name:<7} "
        f"pack={pack_voltage:5.1f}V "
        f"soc={soc:3d}% "
        f"rpm={motor_rpm:5d} "
        f"current={current:5.1f}A "
        f"fault={vcu.fault_code}"
    )


def run_simulation() -> tuple[VirtualCANBus, FakeBMS, FakeInverter, FakeVCU, CANLogger]:
    bus = VirtualCANBus()
    bms = FakeBMS(bus)
    inverter = FakeInverter(bus)
    vcu = FakeVCU(bus)
    logger = CANLogger(bus)

    total_ticks = round(SIMULATION_DURATION_SECONDS / DT_SECONDS)
    for tick in range(total_ticks + 1):
        time_seconds = tick * DT_SECONDS

        if tick == 5:  # 0.5 s
            vcu.ignition_on = True
        if tick == 30:  # 3.0 s
            vcu.direction = Direction.FORWARD
            vcu.pedal_percent = 20
        if tick == 40:  # 4.0 s
            vcu.pedal_percent = 50

        inverter.update(DT_SECONDS)
        bms.set_traction_current(inverter.status.dc_current)
        bms.update(DT_SECONDS)
        vcu.update(DT_SECONDS)
        logger.update(DT_SECONDS)

        if tick % 5 == 0:
            _print_summary(time_seconds, vcu)

        # Inject after the 6.0 s update. BMS publishes the fault at 6.1 s.
        if tick == 60:
            bms.inject_fault(fault_code=1)

    return bus, bms, inverter, vcu, logger


def main() -> None:
    print(" time  VCU state and simulated system values")
    run_simulation()


if __name__ == "__main__":
    main()
