"""Fake battery-management node for the virtual CAN simulation."""

from dataclasses import replace

from pc_tools.common import BMSStatus, SystemStatus, VirtualCANBus


class FakeBMS:
    def __init__(self, bus: VirtualCANBus) -> None:
        self.bus = bus
        self.status = BMSStatus(
            pack_voltage=320.0,
            pack_current=0.0,
            soc=80,
            battery_temp=25,
            status=SystemStatus.OK,
        )

    def update(self, elapsed_seconds: float) -> None:
        """Advance the model and publish one BMS status frame."""
        del elapsed_seconds
        self.bus.send(BMSStatus.CAN_ID, self.status.encode())

    def inject_fault(self, fault_code: int = 1) -> None:
        self.status = replace(
            self.status,
            status=SystemStatus.FAULT,
            fault_code=fault_code,
        )


def main() -> None:
    bus = VirtualCANBus()
    bms = FakeBMS(bus)
    bms.update(0.1)
    print("Fake BMS sent:", bms.status)


if __name__ == "__main__":
    main()
