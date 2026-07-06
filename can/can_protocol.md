# CAN Protocol Draft

## Scope

This is the initial application protocol for the PC-only Open EV Bench Kit
simulation. It uses 11-bit identifiers and fixed 8-byte CAN Classic payloads.
All multi-byte integers are little-endian. Reserved bytes are transmitted as
zero and ignored by decoders.

> **Safety notice:** This educational protocol is not safety-certified and must
> not be used directly in a real vehicle or high-power EV system.

## Enumerations

| Value | VCU state | Direction | System status |
| ---: | --- | --- | --- |
| 0 | `OFF` | `NEUTRAL` | `OK` |
| 1 | `PRECHARGE` | `FORWARD` | `WARNING` |
| 2 | `READY` | `REVERSE` | `FAULT` |
| 3 | `DRIVE` | - | - |
| 4 | `FAULT` | - | - |

## Message summary

| CAN ID | Message | Producer | Consumer(s) |
| --- | --- | --- | --- |
| `0x100` | `VCU_Command` | VCU | Inverter, dashboard, logger |
| `0x200` | `Inverter_Status` | Inverter | VCU, dashboard, logger |
| `0x300` | `BMS_Status` | BMS | VCU, dashboard, logger |
| `0x400` | `VCU_Status` | VCU | Dashboard, logger |

All four messages currently have a nominal transmission period of 100 ms. The
periods are configurable in the PC nodes so timing can evolve without changing
the payload definitions.

## `0x100` VCU_Command

| Byte(s) | Field | Encoding |
| --- | --- | --- |
| 0 | `inverter_enable` | `0` disabled, `1` enabled |
| 1 | `direction` | Direction enum |
| 2 | `torque_request_percent` | Unsigned, 1%/bit, range 0-100% |
| 3 | `drive_state` | VCU state enum |
| 4-7 | Reserved | Zero |

## `0x200` Inverter_Status

| Byte(s) | Field | Encoding |
| --- | --- | --- |
| 0-1 | `motor_rpm` | Signed 16-bit, 1 rpm/bit |
| 2-3 | `dc_current` | Signed 16-bit, 0.1 A/bit |
| 4 | `inverter_temp` | Signed 8-bit, 1 deg C/bit |
| 5 | `motor_temp` | Signed 8-bit, 1 deg C/bit |
| 6 | `status` | System status enum |
| 7 | `fault_code` | Unsigned 8-bit; zero means no fault |

## `0x300` BMS_Status

Positive pack current represents discharge.

| Byte(s) | Field | Encoding |
| --- | --- | --- |
| 0-1 | `pack_voltage` | Unsigned 16-bit, 0.1 V/bit |
| 2-3 | `pack_current` | Signed 16-bit, 0.1 A/bit |
| 4 | `soc` | Unsigned, 1%/bit, range 0-100% |
| 5 | `battery_temp` | Signed 8-bit, 1 deg C/bit |
| 6 | `status` | System status enum |
| 7 | `fault_code` | Unsigned 8-bit; zero means no fault |

## `0x400` VCU_Status

| Byte(s) | Field | Encoding |
| --- | --- | --- |
| 0 | `vcu_state` | VCU state enum |
| 1 | `pedal_percent` | Unsigned, 1%/bit, range 0-100% |
| 2 | `brake_active` | `0` inactive, `1` active |
| 3 | `direction` | Direction enum |
| 4 | `fault_code` | Unsigned 8-bit; zero means no fault |
| 5-7 | Reserved | Zero |

### Initial VCU fault codes

| Code | Name | Meaning |
| ---: | --- | --- |
| 0 | `NONE` | No active VCU fault |
| 1 | `SYSTEM_FAULT` | BMS or inverter reports `FAULT` |
| 2 | `BRAKE_THROTTLE` | Brake and accelerator are active together |
| 3 | `CAN_TIMEOUT_BMS` | No new `BMS_Status` for more than 500 ms |
| 4 | `CAN_TIMEOUT_INVERTER` | No new `Inverter_Status` for more than 500 ms |
| 5 | `ESTOP_ACTIVE` | Virtual or physical emergency stop is active |

## Receive timeout behavior

The VCU resets a receive timer only when it receives a new status frame. If the
`0x300` or `0x200` timer exceeds 500 ms, the VCU enters `FAULT`, disables the
inverter command, requests zero torque, and reports the corresponding timeout
fault code in `VCU_Status`.

## Future protocol work

- Validate transmission periods and receive timeouts against future hardware
- Assign detailed subsystem fault codes
- Add alive counters and integrity checks
- Decide how invalid and unavailable measurements are represented
- Validate the protocol before any hardware integration
