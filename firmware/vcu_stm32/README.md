# STM32 VCU Firmware

This directory will contain the embedded C firmware for the STM32 Nucleo VCU.
The board is not currently available, so this phase must not depend on connected
hardware or generated board-specific configuration.

> **Safety notice:** This firmware is an educational prototype. It is not
> safety-certified and must not directly control a real vehicle or high-power EV
> system.

## Planned modules

```text
app.c / app.h
inputs.c / inputs.h
vcu_state_machine.c / vcu_state_machine.h
faults.c / faults.h
debug_uart.c / debug_uart.h
can_protocol.c / can_protocol.h
```

The first implementation should concentrate on hardware-independent logic for
the `OFF`, `PRECHARGE`, `READY`, `DRIVE`, and `FAULT` states. Input acquisition,
HAL bindings, UART, and CAN should sit behind small interfaces so the logic can
be tested on a development PC.

No firmware source is included in this initial scaffold. Board selection, pin
mapping, STM32Cube configuration, and HAL integration will be added when the
target board is known and available.

