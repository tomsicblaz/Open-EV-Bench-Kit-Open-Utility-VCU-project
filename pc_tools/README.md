# PC Tools

These Python tools provide a hardware-independent simulation of the bench VCU,
BMS, inverter, and CAN traffic. They use only the Python standard library and do
not require a CAN adapter or `python-can`.

> **Safety notice:** This software is for education and prototyping only. It is
> not safety-certified or validated for real vehicle control.

## Components

- `common/`: shared enums, 8-byte CAN codecs, and the in-memory virtual bus
- `fake_bms/`: publishes simulated `BMS_Status`
- `fake_inverter/`: reads `VCU_Command` and publishes simulated feedback
- `fake_vcu/`: runs the basic VCU state machine and integrated simulation
- `can_logger/`: decodes and prints frames from the integrated simulation
- `dashboard/`: reserved for later work; no GUI is included yet

`VirtualCANBus` is intentionally process-local. The integrated example runs all
simulated nodes in one process so they share the same bus instance. A later
transport adapter can replace it without changing the message classes.

## Run the simulation

Run commands from the repository root:

```text
python -m pc_tools.fake_vcu.main
```

The demo simulates ignition on, waits through precharge, selects forward, then
applies 25% pedal. Its expected progression is:

```text
PRECHARGE -> PRECHARGE -> READY -> DRIVE -> DRIVE
```

To run the same simulation and print all decoded frames:

```text
python -m pc_tools.can_logger.main
```

Individual component smoke tests are also available:

```text
python -m pc_tools.fake_bms.main
python -m pc_tools.fake_inverter.main
```

## Run tests

```text
python -m unittest discover -s tests -v
```

The exact byte layouts and scaling are documented in
[`can/can_protocol.md`](../can/can_protocol.md).

