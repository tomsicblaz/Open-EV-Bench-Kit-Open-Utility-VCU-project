"""Readable logger for frames on the in-memory virtual CAN bus."""

from pc_tools.common import BMSStatus, InverterStatus, VCUCommand, VCUStatus, VirtualCANBus


MESSAGE_TYPES = {
    VCUCommand.CAN_ID: VCUCommand,
    InverterStatus.CAN_ID: InverterStatus,
    BMSStatus.CAN_ID: BMSStatus,
    VCUStatus.CAN_ID: VCUStatus,
}


def print_frames(bus: VirtualCANBus) -> None:
    for frame in bus.receive_all():
        message_type = MESSAGE_TYPES.get(frame.can_id)
        decoded = message_type.decode(frame.data) if message_type else "unknown message"
        print(f"0x{frame.can_id:03X}  {frame.data.hex(' ')}  {decoded}")


def main() -> None:
    # Run the process-local demo first so the logger has shared frames to read.
    from pc_tools.fake_vcu.main import run_simulation

    print_frames(run_simulation(verbose=False))


if __name__ == "__main__":
    main()
