"""Tkinter dashboard and virtual driver-input panel."""

import tkinter as tk
from tkinter import ttk

from pc_tools.can_logger.main import CANLogger
from pc_tools.common import Direction, VCUFaultCode, VCUState, VirtualCANBus
from pc_tools.fake_bms.main import FakeBMS
from pc_tools.fake_inverter.main import FakeInverter
from pc_tools.fake_vcu.main import FakeVCU


UPDATE_PERIOD_MS = 100
DT_SECONDS = UPDATE_PERIOD_MS / 1000.0
MAX_EVENT_LOG_LINES = 20
STATE_COLORS = {
    VCUState.OFF: "light gray",
    VCUState.PRECHARGE: "orange",
    VCUState.READY: "light blue",
    VCUState.DRIVE: "light green",
    VCUState.FAULT: "red",
}


class DashboardApp:
    """Run the virtual bench nodes and expose their inputs through Tkinter."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Open EV Bench Kit - Virtual Dashboard")
        self.root.resizable(False, False)

        self.bus = VirtualCANBus()
        self.bms = FakeBMS(self.bus)
        self.inverter = FakeInverter(self.bus)
        self.vcu = FakeVCU(self.bus)
        self.logger = CANLogger(self.bus)

        self.ignition_var = tk.BooleanVar(value=False)
        self.pedal_var = tk.DoubleVar(value=0.0)
        self.brake_var = tk.BooleanVar(value=False)
        self.direction_var = tk.StringVar(value=Direction.NEUTRAL.name)
        self.e_stop_var = tk.BooleanVar(value=False)
        self.value_vars: dict[str, tk.StringVar] = {}
        self._last_state = self.vcu.state
        self._last_fault_code = int(self.vcu.fault_code)

        self._build_ui()
        self._log_event("Dashboard started")
        self._refresh_values()
        self.root.after(UPDATE_PERIOD_MS, self._update_tick)

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=12)
        container.grid(row=0, column=0, sticky="nsew")

        ttk.Label(
            container,
            text="OPEN EV BENCH KIT - VIRTUAL DASHBOARD",
            font=("TkDefaultFont", 14, "bold"),
        ).grid(row=0, column=0, columnspan=3, pady=(0, 12))

        self._build_value_panel(
            container,
            "VCU",
            0,
            ("state", "pedal", "direction", "brake", "fault_code"),
        )
        self._build_value_panel(
            container,
            "Battery",
            1,
            ("pack_voltage", "pack_current", "battery_power", "soc", "battery_temp", "bms_status"),
        )
        self._build_value_panel(
            container,
            "Inverter",
            2,
            ("motor_rpm", "dc_current", "inverter_temp", "motor_temp", "inverter_status"),
        )
        self._build_controls(container)
        self._build_event_log(container)

    def _build_value_panel(
        self,
        parent: ttk.Frame,
        title: str,
        column: int,
        fields: tuple[str, ...],
    ) -> None:
        labels = {
            "state": "State",
            "pedal": "Pedal",
            "direction": "Direction",
            "brake": "Brake",
            "fault_code": "Fault",
            "pack_voltage": "Voltage",
            "pack_current": "Current",
            "battery_power": "Power",
            "soc": "SOC",
            "battery_temp": "Temperature",
            "bms_status": "Status",
            "motor_rpm": "RPM",
            "dc_current": "DC current",
            "inverter_temp": "Inverter temp",
            "motor_temp": "Motor temp",
            "inverter_status": "Status",
        }
        frame = ttk.LabelFrame(parent, text=title, padding=10)
        frame.grid(row=1, column=column, padx=5, sticky="nsew")
        for row, field in enumerate(fields):
            value_var = tk.StringVar(value="--")
            self.value_vars[field] = value_var
            ttk.Label(frame, text=f"{labels[field]}:").grid(row=row, column=0, sticky="w", padx=(0, 10))
            if field == "state":
                self.state_value_label = tk.Label(
                    frame,
                    textvariable=value_var,
                    width=18,
                    relief=tk.GROOVE,
                )
                self.state_value_label.grid(row=row, column=1, sticky="e")
            else:
                ttk.Label(frame, textvariable=value_var, width=24).grid(row=row, column=1, sticky="e")

    def _build_controls(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(parent, text="Controls", padding=10)
        frame.grid(row=2, column=0, columnspan=3, padx=5, pady=(10, 0), sticky="ew")

        ttk.Checkbutton(frame, text="Ignition ON", variable=self.ignition_var).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(frame, text="Brake", variable=self.brake_var).grid(row=0, column=1, sticky="w", padx=10)
        ttk.Checkbutton(frame, text="E-stop", variable=self.e_stop_var).grid(row=0, column=2, sticky="w")

        ttk.Label(frame, text="Pedal:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        tk.Scale(
            frame,
            variable=self.pedal_var,
            from_=0,
            to=100,
            resolution=1,
            orient=tk.HORIZONTAL,
            length=300,
        ).grid(row=1, column=1, columnspan=3, sticky="ew", pady=(8, 0))

        direction_frame = ttk.Frame(frame)
        direction_frame.grid(row=2, column=0, columnspan=4, sticky="w", pady=8)
        ttk.Label(direction_frame, text="Direction:").pack(side=tk.LEFT)
        for direction in Direction:
            ttk.Radiobutton(
                direction_frame,
                text=direction.name,
                value=direction.name,
                variable=self.direction_var,
            ).pack(side=tk.LEFT, padx=(10, 0))

        ttk.Button(frame, text="Inject BMS fault", command=self._inject_bms_fault).grid(row=3, column=0, padx=(0, 6))
        ttk.Button(frame, text="Inject inverter fault", command=self._inject_inverter_fault).grid(row=3, column=1, padx=6)
        ttk.Button(frame, text="Reset fault", command=self._reset_faults).grid(row=3, column=2, padx=6)

    def _build_event_log(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(parent, text="Event log (latest 20)", padding=8)
        frame.grid(row=3, column=0, columnspan=3, padx=5, pady=(10, 0), sticky="ew")
        self.event_log = tk.Listbox(frame, height=7, width=100)
        self.event_log.pack(fill=tk.BOTH, expand=True)

    def _update_tick(self) -> None:
        self.vcu.ignition_on = self.ignition_var.get()
        self.vcu.pedal_percent = round(self.pedal_var.get())
        self.vcu.brake_active = self.brake_var.get()
        self.vcu.direction = Direction[self.direction_var.get()]
        self.vcu.e_stop_active = self.e_stop_var.get()

        self.inverter.update(DT_SECONDS)
        self.bms.set_traction_current(self.inverter.status.dc_current)
        self.bms.update(DT_SECONDS)
        self.vcu.update(DT_SECONDS)
        self.logger.update(DT_SECONDS)
        self._log_state_and_fault_changes()
        self._refresh_values()

        self.root.after(UPDATE_PERIOD_MS, self._update_tick)

    def _refresh_values(self) -> None:
        bms = self.vcu.bms_status or self.bms.status
        inverter = self.vcu.inverter_status or self.inverter.status
        battery_power_kw = bms.pack_voltage * bms.pack_current / 1000.0
        fault_code = int(self.vcu.fault_code)
        try:
            fault_name = VCUFaultCode(fault_code).name
        except ValueError:
            fault_name = "UNKNOWN"

        values = {
            "state": self.vcu.state.name,
            "pedal": f"{self.vcu.pedal_percent} %",
            "direction": self.vcu.direction.name,
            "brake": "ON" if self.vcu.brake_active else "OFF",
            "fault_code": f"{fault_code} - {fault_name}",
            "pack_voltage": f"{bms.pack_voltage:.1f} V",
            "pack_current": f"{bms.pack_current:.1f} A",
            "battery_power": f"{battery_power_kw:.1f} kW",
            "soc": f"{bms.soc} %",
            "battery_temp": f"{bms.battery_temp} deg C",
            "bms_status": bms.status.name,
            "motor_rpm": str(inverter.motor_rpm),
            "dc_current": f"{inverter.dc_current:.1f} A",
            "inverter_temp": f"{inverter.inverter_temp} deg C",
            "motor_temp": f"{inverter.motor_temp} deg C",
            "inverter_status": inverter.status.name,
        }
        for field, value in values.items():
            self.value_vars[field].set(value)
        self.state_value_label.configure(background=STATE_COLORS[self.vcu.state])

    def _log_event(self, message: str) -> None:
        self.event_log.insert(tk.END, message)
        while self.event_log.size() > MAX_EVENT_LOG_LINES:
            self.event_log.delete(0)
        self.event_log.see(tk.END)

    def _log_state_and_fault_changes(self) -> None:
        if self.vcu.state != self._last_state:
            self._log_event(f"VCU state: {self._last_state.name} -> {self.vcu.state.name}")
            self._last_state = self.vcu.state

        fault_code = int(self.vcu.fault_code)
        if fault_code != self._last_fault_code:
            if fault_code in (
                VCUFaultCode.CAN_TIMEOUT_BMS,
                VCUFaultCode.CAN_TIMEOUT_INVERTER,
            ):
                self._log_event(f"CAN timeout fault: {VCUFaultCode(fault_code).name}")
            self._last_fault_code = fault_code

    def _inject_bms_fault(self) -> None:
        self.bms.inject_fault()
        self._log_event("BMS fault injected")

    def _inject_inverter_fault(self) -> None:
        self.inverter.inject_fault()
        self._log_event("Inverter fault injected")

    def _reset_faults(self) -> None:
        self.bms.reset_fault()
        self.inverter.reset_fault()
        self.vcu.reset_fault()
        self._last_state = self.vcu.state
        self._last_fault_code = int(self.vcu.fault_code)
        self._log_event("Faults reset; VCU returned to OFF")

