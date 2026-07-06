"""Common enumerations used by the simulated CAN nodes."""

from enum import IntEnum


class VCUState(IntEnum):
    OFF = 0
    PRECHARGE = 1
    READY = 2
    DRIVE = 3
    FAULT = 4


class Direction(IntEnum):
    NEUTRAL = 0
    FORWARD = 1
    REVERSE = 2


class SystemStatus(IntEnum):
    OK = 0
    WARNING = 1
    FAULT = 2

