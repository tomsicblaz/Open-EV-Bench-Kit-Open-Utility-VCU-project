# System Architecture

## Purpose

Open EV Bench Kit / Open Utility VCU is an educational and prototyping platform
for exploring electric-vehicle and off-highway control architecture on a bench.

> **Safety notice:** This project is not safety-certified and must not be used
> directly in a real vehicle or high-power EV system. Real applications require
> appropriate engineering, validation, redundancy, protection, and certification.

## System overview

```text
[Pedal + switches + buttons]
              |
              v
      [STM32 Nucleo VCU]
              |
              v CAN
[Dashboard | Fake BMS | Fake inverter | CAN logger]
```

The STM32 Nucleo board is not available during the current phase. Development
therefore focuses on documentation, testable control logic, protocol design, and
PC-side simulation without requiring physical CAN hardware.

## Virtual CAN behavior

The PC simulation creates one `VirtualCANBus` shared by every simulated node in
the same Python process. Like a physical CAN network, it is broadcast-based:
every frame is placed in a global history, while the VCU, inverter, and logger
each maintain an independent receive cursor. Reading a frame at one node never
removes it for another node.

The VCU, BMS, and inverter transmit their initial messages every 100 ms. The VCU
also supervises communication freshness. Missing BMS or inverter status for
more than 500 ms is treated as a critical CAN timeout and moves the VCU to
`FAULT`. This makes stopped-node behavior testable without physical hardware.

## Components

### VCU firmware

The VCU will read driver inputs, detect faults, manage the vehicle state, and
eventually exchange commands and status over CAN. Its first state model is:

```text
OFF -> PRECHARGE -> READY -> DRIVE
 |         |          |       |
 +---------+----------+-------+----> FAULT
```

The firmware should keep input handling, faults, state-machine logic, debug
output, and CAN handling in separate modules. The first firmware milestone does
not require CAN or connected hardware.

### Fake BMS

The fake BMS models pack voltage, pack current, state of charge, temperature,
operating status, and faults. It initially runs as a standalone Python program.
Its status is broadcast every 100 ms in the integrated simulation.

### Fake inverter

The fake inverter models motor speed, DC current, inverter and motor
temperatures, operating status, and faults. Later it will consume VCU commands
and publish inverter status over a selectable CAN transport.
The virtual inverter reads commands through its own bus cursor and broadcasts
status every 100 ms.

### Dashboard and CAN logger

The Tkinter dashboard displays live VCU, BMS, and inverter values and also acts
as the virtual hardware input panel. It supplies ignition, pedal, brake,
direction, and emergency-stop inputs to the same `FakeVCU` used by the console
simulation. It can inject BMS and inverter faults and reset latched faults.

The dashboard process owns one shared `VirtualCANBus` and updates the fake BMS,
fake inverter, fake VCU, display, and optional logger every 100 ms through
Tkinter's event scheduler. The logger records decoded CAN traffic for diagnosis
and teaching. No GUI operation requires physical CAN or STM32 hardware.

For the current simplified energy model, inverter DC current is fed back to the
fake BMS as positive pack discharge current. The dashboard derives battery
power using `pack_voltage * pack_current / 1000`. Regenerative operation and a
detailed battery model remain future work.

Dashboard state colors and decoded fault names make state-machine behavior easy
to follow. Its rolling 20-line event log records VCU state transitions, injected
faults, resets, and communication timeout faults.

Run the interactive virtual bench from the repository root:

```powershell
python -m pc_tools.dashboard.main
```

## First complete milestone

When ignition is enabled, the VCU checks simulated BMS and inverter status,
enters `READY`, requests torque when the pedal is pressed, receives simulated
inverter feedback, displays important values, and enters `FAULT` if a critical
fault is triggered.
