"""A minimal in-memory CAN bus used by the PC-only simulation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CANFrame:
    can_id: int
    data: bytes


class VirtualCANBus:
    """Store CAN frames in send order until explicitly cleared."""

    def __init__(self) -> None:
        self._frames: list[CANFrame] = []

    def send(self, can_id: int, data: bytes) -> None:
        if not 0 <= can_id <= 0x7FF:
            raise ValueError("virtual bus supports 11-bit CAN identifiers only")
        if len(data) != 8:
            raise ValueError("CAN Classic simulation requires an 8-byte payload")
        self._frames.append(CANFrame(can_id, bytes(data)))

    def receive_all(self) -> list[CANFrame]:
        """Return a snapshot; frames remain available to other simulated nodes."""
        return list(self._frames)

    def clear(self) -> None:
        self._frames.clear()

