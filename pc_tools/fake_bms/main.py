"""Fake battery-management node for the virtual CAN simulation."""

from pc_tools.common import BMSStatus, SystemStatus, VirtualCANBus


class FakeBMS:
    def __init__(self) -> None:
        self.status = BMSStatus(
            pack_voltage=320.0,
            pack_current=0.0,
            soc=80,
            battery_temp=25,
            status=SystemStatus.OK,
        )

    def update(self, elapsed_seconds: float) -> None:
        """Advance the model; battery dynamics can be added later."""
        del elapsed_seconds

    def publish(self, bus: VirtualCANBus) -> None:
        bus.send(BMSStatus.CAN_ID, self.status.encode())


def main() -> None:
    bus = VirtualCANBus()
    bms = FakeBMS()
    bms.update(0.1)
    bms.publish(bus)
    print("Fake BMS sent:", bms.status)


if __name__ == "__main__":
    main()

