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
- `can_logger/`: reusable node that decodes frames from its shared bus
- `simulation/`: creates all nodes with one bus and runs the complete scenario
- `dashboard/`: reserved for later work; no GUI is included yet

`VirtualCANBus` is intentionally process-local. The integrated example runs all
simulated nodes in one process so they share the same bus instance. A later
transport adapter can replace it without changing the message classes.

## Run the integrated simulation

Run commands from the repository root:

```text
python -m pc_tools.simulation.main
```

The runner advances in 100 ms steps for 8 seconds. It switches ignition on at
0.5 s, completes precharge at 2.5 s, requests forward drive at 3.0 s, increases
the pedal at 4.0 s, and injects a BMS fault after the 6.0 s cycle. The BMS
publishes that fault and the VCU enters `FAULT` at 6.1 s. A system summary is
printed every 0.5 s.

```text
OFF -> PRECHARGE -> READY -> DRIVE -> FAULT
```

All nodes, including `CANLogger`, receive the same `VirtualCANBus` instance.
The logger retains decoded lines for inspection without printing every 100 ms
frame in the default summary view.

Individual component smoke tests are also available:

```text
python -m pc_tools.fake_bms.main
python -m pc_tools.fake_inverter.main
python -m pc_tools.fake_vcu.main
python -m pc_tools.can_logger.main
```

## Run tests

```text
python -m unittest discover -s tests -v
```

The exact byte layouts and scaling are documented in
[`can/can_protocol.md`](../can/can_protocol.md).
