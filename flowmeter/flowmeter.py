import sys
from pathlib import Path

# Damit der direkte Start (python flowmeter/flowmeter.py) das Paket findet
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox

from flowmeter.database.database import Row
from flowmeter.gui.datadisplay import DataDisplayGUI
from flowmeter.gui.electricitymeter import ElectricityMeterGUI
from flowmeter.gui.gasmeter import GasMeterGUI
from flowmeter.gui.providersettings import ProviderSettingsGUI
from flowmeter.logic.meters import BaseMeter, ElectricityMeter, GasMeter


class FlowMeterGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("FlowMeter Menü")
        self.root.geometry("400x350")
        self.root.configure(bg="black")
        self.root.resizable(False, False)
        self.current_window: tk.Toplevel | None = None
        self.create_main_menu()

    def create_main_menu(self) -> None:
        title_label = tk.Label(
            self.root, text="FlowMeter", font=("Arial", 18), fg="white", bg="black"
        )
        title_label.pack(pady=20)

        entries: list[tuple[str, Callable[[], None]]] = [
            ("Gas-Zählerstand eingeben", self.open_gas_meter_gui),
            ("Gasdaten anzeigen", self.show_gas_data),
            ("Strom-Zählerstand eingeben", self.open_electricity_meter_gui),
            ("Stromdaten anzeigen", self.show_electricity_data),
            ("Energieversorger einstellen", self.open_provider_settings_gui),
            ("Alles zurücksetzen", self.reset_all_data),
            ("Beenden", self.root.quit),
        ]
        for text, command in entries:
            button = tk.Button(self.root, text=text, font=("Arial", 12), width=25, command=command)
            button.pack(pady=5)

    def close_current_window(self) -> None:
        if self.current_window and self.current_window.winfo_exists():
            self.current_window.destroy()
        self.current_window = None

    def open_gas_meter_gui(self) -> None:
        self.open_sub_window("Gas-Zählerstand eingeben", GasMeterGUI)

    def open_electricity_meter_gui(self) -> None:
        self.open_sub_window("Strom-Zählerstand eingeben", ElectricityMeterGUI)

    def open_provider_settings_gui(self) -> None:
        self.open_sub_window("Energieversorger einstellen", ProviderSettingsGUI)

    def open_sub_window(self, title: str, gui_class: Callable[[tk.Toplevel], object]) -> None:
        self.close_current_window()
        self.current_window = tk.Toplevel(self.root)
        self.current_window.title(title)
        self.current_window.configure(bg="black")
        self.current_window.resizable(True, True)
        gui_class(self.current_window)

    def reset_all_data(self) -> None:
        if messagebox.askyesno("Bestätigung", "Wirklich alles zurücksetzen?"):
            ElectricityMeter().reset_all_data()
            messagebox.showinfo("Erledigt!", "Alle Daten wurden erfolgreich zurückgesetzt!")

    def show_gas_data(self) -> None:
        self._show_data("Gasdaten", GasMeter)

    def show_electricity_data(self) -> None:
        self._show_data("Stromdaten", ElectricityMeter)

    def _show_data(self, name: str, meter_class: type[BaseMeter]) -> None:
        try:
            meter = meter_class()
            records = meter.get_all_records()
            if not records:
                messagebox.showinfo(name, "Keine Daten verfügbar.")
                return
            self.open_data_display_window(
                f"{name} anzeigen", records, lambda record_id: self._delete_entry(meter, record_id)
            )
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Abrufen der {name}: {e}")

    def open_data_display_window(
        self, title: str, data: list[Row], delete_callback: Callable[[int], bool]
    ) -> None:
        self.close_current_window()
        self.current_window = tk.Toplevel(self.root)
        DataDisplayGUI(self.current_window, title, data, delete_callback)

    def _delete_entry(self, meter: BaseMeter, record_id: int) -> bool:
        try:
            meter.delete_record(record_id)
        except ValueError as e:
            messagebox.showerror("Fehler", f"Fehler beim Löschen des Eintrags: {e}")
            return False
        messagebox.showinfo("Erfolg", f"Eintrag mit ID {record_id} wurde gelöscht.")
        return True


def main() -> None:
    root = tk.Tk()
    FlowMeterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
