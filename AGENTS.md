# AGENTS.md

## Project context

This repository contains the Open EV Bench Kit / Open Utility VCU project.

The goal is to build an open educational and prototyping platform for electric vehicle and off-highway EV architecture. The system should simulate a small EV control architecture on a bench:

```text
[Pedal + switches + buttons]
          ↓
[STM32 Nucleo as VCU]
          ↓ CAN
[PC: dashboard + fake BMS + fake inverter + CAN logger]
```

The project is not intended for direct use in a real vehicle. It is not a safety-certified controller. Treat it as an educational, research, and prototyping platform.

## Current project phase

The STM32 Nucleo board is not available yet.

For now, work on:

* repository structure,
* documentation,
* CAN protocol definition,
* firmware architecture skeleton,
* PC-side Python simulator skeleton,
* fake BMS logic,
* fake inverter logic,
* dashboard concept,
* testable state-machine logic where possible.

Do not assume that physical hardware is connected yet.

## Main development goal

The first complete milestone is:

```text
When ignition is enabled, the VCU checks fake BMS and fake inverter status,
enters READY, sends torque request over CAN when the pedal is pressed,
fake inverter returns rpm/current/temperature,
dashboard displays all important values,
and if a fault is triggered, the VCU enters FAULT.
```

## Main VCU states

Use these states for the first version:

```text
OFF
PRECHARGE
READY
DRIVE
FAULT
```

Future states may include:

```text
INIT
LIMITED_POWER
CHARGING
SERVICE
```

## First firmware phase

The first firmware phase is VCU logic without CAN.

Inputs:

```text
pedal potentiometer
ignition switch
brake switch
forward switch
reverse switch
emergency stop
```

Outputs:

```text
READY LED
DRIVE LED
FAULT LED
UART debug output
```

The first state machine should implement:

```text
OFF → PRECHARGE:
- ignition is ON
- e-stop is OK
- pedal is 0 %

PRECHARGE → READY:
- simulated precharge timer is complete
- no fault is active

READY → DRIVE:
- direction is selected
- pedal is valid and above threshold
- brake is not active
- no fault is active

Any state → FAULT:
- e-stop active
- pedal fault
- brake + throttle conflict
- critical system fault
```

## CAN protocol draft

Use the following CAN messages as the initial protocol draft:

```text
0x100 VCU_Command
- inverter_enable
- direction
- torque_request
- drive_state
```

```text
0x200 Inverter_Status
- motor_rpm
- dc_current
- inverter_temp
- motor_temp
- status
- fault_code
```

```text
0x300 BMS_Status
- pack_voltage
- pack_current
- SOC
- battery_temp
- status
- fault_code
```

```text
0x400 VCU_Status
- VCU_state
- pedal_percent
- brake
- direction
- fault_code
```

## Preferred repository structure

Use this structure unless there is a good reason to change it:

```text
open-ev-bench-kit/
├── README.md
├── AGENTS.md
├── docs/
├── firmware/
│   └── vcu_stm32/
├── pc_tools/
│   ├── fake_bms/
│   ├── fake_inverter/
│   ├── dashboard/
│   └── can_logger/
├── can/
│   └── can_protocol.md
├── hardware/
└── tests/
```

## Firmware architecture guidance

The firmware should be written in embedded C for STM32.

Keep the architecture modular:

```text
app.c / app.h
inputs.c / inputs.h
vcu_state_machine.c / vcu_state_machine.h
faults.c / faults.h
debug_uart.c / debug_uart.h
can_protocol.c / can_protocol.h
```

Use clear enums for:

```text
VCU states
direction
fault codes
BMS status
inverter status
```

Avoid writing all logic directly in `main.c`.

The main loop should eventually look conceptually like this:

```c
while (1)
{
    Inputs_Update();
    Faults_Update();
    VCU_StateMachine_Update();
    CAN_Update();
    DebugUART_Update();

    HAL_Delay(10);
}
```

For the first version without CAN, `CAN_Update()` can be omitted or stubbed.

## PC software guidance

Use Python for PC-side tools.

Planned PC tools:

```text
fake_bms
fake_inverter
dashboard
can_logger
fault_injection
```

Start with simple command-line tools before building a GUI.

Use clean data structures for messages and statuses. Keep CAN packing/unpacking separate from simulation logic.

## Coding style

* Prefer simple, readable code.
* Use descriptive names.
* Keep safety-relevant logic explicit.
* Avoid hidden magic numbers.
* Put constants in one place.
* Add comments where the logic represents EV behavior.
* Do not overcomplicate the first version.
* Prefer small working milestones over large unfinished architectures.

## Safety notes

Always include a clear disclaimer in documentation that this project is not safety-certified and must not be used directly in a real high-power EV without proper engineering, validation, redundancy, and certification.

Do not write documentation that implies the controller is ready for real vehicle use.

## Development priority

The next useful task is to create the initial repository structure and documentation files:

1. `README.md`
2. `AGENTS.md`
3. `can/can_protocol.md`
4. `docs/system_architecture.md`
5. `firmware/vcu_stm32/README.md`
6. `pc_tools/README.md`

After that, create the first PC-side Python skeleton for fake BMS and fake inverter.
