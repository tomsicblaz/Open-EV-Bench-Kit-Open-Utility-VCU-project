"""A minimal in-memory CAN bus used by the PC-only simulation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CANFrame:
    can_id: int
    data: bytes


class VirtualCANBus:
    """Broadcast CAN frames to receivers with independent read cursors."""

    def __init__(self) -> None:
        self._frames: list[CANFrame] = []
        self._receive_cursors: dict[str, int] = {}

    def send(self, can_id: int, data: bytes) -> None:
        if not 0 <= can_id <= 0x7FF:
            raise ValueError("virtual bus supports 11-bit CAN identifiers only")
        if len(data) != 8:
            raise ValueError("CAN Classic simulation requires an 8-byte payload")
        self._frames.append(CANFrame(can_id, bytes(data)))

    def receive_all(self) -> list[CANFrame]:
        """Return the complete history without changing any node cursor."""
        return list(self._frames)

    def receive_for_node(self, node_name: str) -> list[CANFrame]:
        """Return frames not yet read by this node.

        Reading advances only this node's cursor. Other receivers can still read
        the same frames, matching the broadcast behavior of a physical CAN bus.
        """
        if not node_name:
            raise ValueError("node_name must not be empty")
        start_index = self._receive_cursors.get(node_name, 0)
        frames = self._frames[start_index:]
        self._receive_cursors[node_name] = len(self._frames)
        return list(frames)

    def clear(self) -> None:
        self._frames.clear()
        self._receive_cursors.clear()
