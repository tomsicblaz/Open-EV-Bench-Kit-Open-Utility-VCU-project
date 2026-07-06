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
- `dashboard/`: Tkinter dashboard and virtual driver-input panel

`VirtualCANBus` is intentionally process-local. The integrated example runs all
simulated nodes in one process so they share the same bus instance. The bus is
broadcast-based: it retains a global frame history and maintains an independent
read cursor for each named receiver. A VCU read therefore does not consume a
frame for the inverter or logger. A later transport adapter can replace this bus
without changing the message classes.

## Message timing and timeouts

The initial transmit periods are configurable constants on each node:

| Message | Period |
| --- | ---: |
| `VCU_Command` (`0x100`) | 100 ms |
| `VCU_Status` (`0x400`) | 100 ms |
| `Inverter_Status` (`0x200`) | 100 ms |
| `BMS_Status` (`0x300`) | 100 ms |

The VCU measures time since each newly received status frame. If no fresh BMS
or inverter status arrives for more than 500 ms, it enters `FAULT`. Retained bus
history does not reset these timers because each frame is delivered to each
node only once.

| VCU fault code | Meaning |
| ---: | --- |
| 1 | BMS or inverter reports a system fault |
| 2 | Brake and throttle conflict |
| 3 | BMS CAN timeout |
| 4 | Inverter CAN timeout |
| 5 | Emergency stop active |

## Run the virtual dashboard

From the repository root, start the graphical bench with:

```powershell
python -m pc_tools.dashboard.main
```

The dashboard creates its own shared `VirtualCANBus`, fake BMS, fake inverter,
fake VCU, and optional in-memory CAN logger in one process. Tkinter schedules a
simulation update every 100 ms, matching the current CAN transmit periods.

The display shows live VCU, battery, and inverter values. The VCU state is color
coded (`OFF` gray, `PRECHARGE` orange, `READY` blue, `DRIVE` green, and `FAULT`
red), and numeric fault codes are shown with their readable names. Battery power
is calculated as pack voltage multiplied by pack current, in kW. Controls simulate the
ignition, accelerator pedal, brake switch, direction switch, and emergency
stop. Fault buttons inject BMS or inverter faults through their normal status
messages. `Reset fault` clears the BMS, inverter, and latched VCU fault; an input
that remains unsafe (for example an active E-stop) will cause `FAULT` again on
the next update.

The fake BMS uses the inverter DC current as its positive traction-discharge
pack current; regenerative current is not modeled yet. A rolling event panel
keeps the latest 20 state changes, fault injections, resets, and CAN timeouts.

Tkinter is part of the Python standard library, so no GUI package installation
is required. The dashboard remains a PC-only educational simulation.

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
