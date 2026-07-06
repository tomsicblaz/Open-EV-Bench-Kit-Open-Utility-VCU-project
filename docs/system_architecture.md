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

### Fake inverter

The fake inverter models motor speed, DC current, inverter and motor
temperatures, operating status, and faults. Later it will consume VCU commands
and publish inverter status over a selectable CAN transport.

### Dashboard and CAN logger

The dashboard will display VCU, BMS, and inverter values. The logger will record
decoded CAN traffic for diagnosis and teaching. Both begin as PC-side tools and
must remain usable with a simulated transport.

## First complete milestone

When ignition is enabled, the VCU checks simulated BMS and inverter status,
enters `READY`, requests torque when the pedal is pressed, receives simulated
inverter feedback, displays important values, and enters `FAULT` if a critical
fault is triggered.

