"""Fake battery-management node for the virtual CAN simulation."""

from dataclasses import replace

from pc_tools.common import BMSStatus, SystemStatus, VirtualCANBus


class FakeBMS:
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
        self.status = BMSStatus(
            pack_voltage=320.0,
            pack_current=0.0,
            soc=80,
            battery_temp=25,
            status=SystemStatus.OK,
        )

    def update(self, elapsed_seconds: float) -> None:
        """Advance the model and periodically publish BMS status."""
        if elapsed_seconds < 0:
            raise ValueError("elapsed_seconds must not be negative")
        self._tx_elapsed += elapsed_seconds
        while self._tx_elapsed >= self.tx_period_seconds - 1e-12:
            self.bus.send(BMSStatus.CAN_ID, self.status.encode())
            self._tx_elapsed -= self.tx_period_seconds

    def inject_fault(self, fault_code: int = 1) -> None:
        self.status = replace(
            self.status,
            status=SystemStatus.FAULT,
            fault_code=fault_code,
        )

    def reset_fault(self) -> None:
        self.status = replace(
            self.status,
            status=SystemStatus.OK,
            fault_code=0,
        )

    def set_traction_current(self, current_a: float) -> None:
        """Apply non-negative inverter DC current as battery discharge current."""
        self.status = replace(self.status, pack_current=max(0.0, current_a))


def main() -> None:
    bus = VirtualCANBus()
    bms = FakeBMS(bus)
    bms.update(0.1)
    print("Fake BMS sent:", bms.status)


if __name__ == "__main__":
    main()
