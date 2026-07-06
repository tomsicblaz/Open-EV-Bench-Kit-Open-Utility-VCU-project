"""Eight-byte CAN Classic payload definitions for the bench simulation.

All multi-byte values are little-endian. Percentages and temperatures use one
unit per bit. Voltage and current use 0.1 V/A per bit. Reserved bytes encode as
zero and are ignored while decoding.
"""

from dataclasses import dataclass
from struct import Struct
from typing import ClassVar

from .enums import Direction, SystemStatus, VCUState


PAYLOAD_LENGTH = 8


def _check_range(name: str, value: float, minimum: float, maximum: float) -> None:
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")


def _check_payload(data: bytes) -> None:
    if len(data) != PAYLOAD_LENGTH:
        raise ValueError(f"CAN payload must be exactly {PAYLOAD_LENGTH} bytes")


@dataclass(frozen=True)
class VCUCommand:
    """CAN 0x100: VCU command to the inverter."""

    CAN_ID: ClassVar[int] = 0x100
    _STRUCT: ClassVar[Struct] = Struct("<BBBB4x")

    inverter_enable: bool
    direction: Direction
    torque_request_percent: int
    drive_state: VCUState

    def encode(self) -> bytes:
        _check_range("torque_request_percent", self.torque_request_percent, 0, 100)
        return self._STRUCT.pack(
            int(self.inverter_enable),
            int(self.direction),
            self.torque_request_percent,
            int(self.drive_state),
        )

    @classmethod
    def decode(cls, data: bytes) -> "VCUCommand":
        _check_payload(data)
        enabled, direction, torque, state = cls._STRUCT.unpack(data)
        if enabled not in (0, 1):
            raise ValueError("inverter_enable must be encoded as 0 or 1")
        _check_range("torque_request_percent", torque, 0, 100)
        return cls(bool(enabled), Direction(direction), torque, VCUState(state))


@dataclass(frozen=True)
class InverterStatus:
    """CAN 0x200: inverter feedback.

    RPM is signed whole rpm. DC current is signed with 0.1 A resolution.
    Temperatures are signed whole degrees Celsius.
    """

    CAN_ID: ClassVar[int] = 0x200
    _STRUCT: ClassVar[Struct] = Struct("<hhbbBB")

    motor_rpm: int
    dc_current: float
    inverter_temp: int
    motor_temp: int
    status: SystemStatus
    fault_code: int = 0

    def encode(self) -> bytes:
        _check_range("motor_rpm", self.motor_rpm, -32768, 32767)
        _check_range("dc_current", self.dc_current, -3276.8, 3276.7)
        _check_range("inverter_temp", self.inverter_temp, -128, 127)
        _check_range("motor_temp", self.motor_temp, -128, 127)
        _check_range("fault_code", self.fault_code, 0, 255)
        return self._STRUCT.pack(
            self.motor_rpm,
            round(self.dc_current * 10),
            self.inverter_temp,
            self.motor_temp,
            int(self.status),
            self.fault_code,
        )

    @classmethod
    def decode(cls, data: bytes) -> "InverterStatus":
        _check_payload(data)
        rpm, current_raw, inverter_temp, motor_temp, status, fault = cls._STRUCT.unpack(data)
        return cls(rpm, current_raw / 10.0, inverter_temp, motor_temp, SystemStatus(status), fault)


@dataclass(frozen=True)
class BMSStatus:
    """CAN 0x300: battery status.

    Pack voltage is unsigned with 0.1 V resolution. Pack current is signed with
    0.1 A resolution; positive current represents battery discharge.
    """

    CAN_ID: ClassVar[int] = 0x300
    _STRUCT: ClassVar[Struct] = Struct("<HhBbBB")

    pack_voltage: float
    pack_current: float
    soc: int
    battery_temp: int
    status: SystemStatus
    fault_code: int = 0

    def encode(self) -> bytes:
        _check_range("pack_voltage", self.pack_voltage, 0.0, 6553.5)
        _check_range("pack_current", self.pack_current, -3276.8, 3276.7)
        _check_range("soc", self.soc, 0, 100)
        _check_range("battery_temp", self.battery_temp, -128, 127)
        _check_range("fault_code", self.fault_code, 0, 255)
        return self._STRUCT.pack(
            round(self.pack_voltage * 10),
            round(self.pack_current * 10),
            self.soc,
            self.battery_temp,
            int(self.status),
            self.fault_code,
        )

    @classmethod
    def decode(cls, data: bytes) -> "BMSStatus":
        _check_payload(data)
        voltage_raw, current_raw, soc, temperature, status, fault = cls._STRUCT.unpack(data)
        _check_range("soc", soc, 0, 100)
        return cls(voltage_raw / 10.0, current_raw / 10.0, soc, temperature, SystemStatus(status), fault)


@dataclass(frozen=True)
class VCUStatus:
    """CAN 0x400: VCU state and driver input summary."""

    CAN_ID: ClassVar[int] = 0x400
    _STRUCT: ClassVar[Struct] = Struct("<BBBBB3x")

    vcu_state: VCUState
    pedal_percent: int
    brake_active: bool
    direction: Direction
    fault_code: int = 0

    def encode(self) -> bytes:
        _check_range("pedal_percent", self.pedal_percent, 0, 100)
        _check_range("fault_code", self.fault_code, 0, 255)
        return self._STRUCT.pack(
            int(self.vcu_state),
            self.pedal_percent,
            int(self.brake_active),
            int(self.direction),
            self.fault_code,
        )

    @classmethod
    def decode(cls, data: bytes) -> "VCUStatus":
        _check_payload(data)
        state, pedal, brake, direction, fault = cls._STRUCT.unpack(data)
        _check_range("pedal_percent", pedal, 0, 100)
        if brake not in (0, 1):
            raise ValueError("brake_active must be encoded as 0 or 1")
        return cls(VCUState(state), pedal, bool(brake), Direction(direction), fault)

