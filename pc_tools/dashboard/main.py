"""Entry point for the Open EV Bench Kit virtual dashboard."""

import tkinter as tk

from .dashboard_app import DashboardApp


def main() -> None:
    root = tk.Tk()
    DashboardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

