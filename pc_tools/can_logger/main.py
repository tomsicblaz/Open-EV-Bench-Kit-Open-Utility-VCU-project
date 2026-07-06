"""Logger node for frames on the in-memory virtual CAN bus."""

from pc_tools.common import BMSStatus, InverterStatus, VCUCommand, VCUStatus, VirtualCANBus


MESSAGE_TYPES = {
    VCUCommand.CAN_ID: VCUCommand,
    InverterStatus.CAN_ID: InverterStatus,
    BMSStatus.CAN_ID: BMSStatus,
    VCUStatus.CAN_ID: VCUStatus,
}


class CANLogger:
    """Decode each newly observed frame and retain readable log lines."""

    def __init__(self, bus: VirtualCANBus, print_frames: bool = False) -> None:
        self.bus = bus
        self.print_frames = print_frames
        self.lines: list[str] = []
        self._next_frame_index = 0

    def update(self, dt: float) -> None:
        del dt
        frames = self.bus.receive_all()
        for frame in frames[self._next_frame_index :]:
            message_type = MESSAGE_TYPES.get(frame.can_id)
            decoded = message_type.decode(frame.data) if message_type else "unknown message"
            line = f"0x{frame.can_id:03X}  {frame.data.hex(' ')}  {decoded}"
            self.lines.append(line)
            if self.print_frames:
                print(line)
        self._next_frame_index = len(frames)


def main() -> None:
    bus = VirtualCANBus()
    logger = CANLogger(bus, print_frames=True)
    logger.update(0.0)
    print("CAN logger ready; run pc_tools.simulation.main for shared-bus traffic")


if __name__ == "__main__":
    main()

