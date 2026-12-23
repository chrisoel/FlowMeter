import tkinter as tk
from tkinter import messagebox, ttk

from tkcalendar import Calendar

from flowmeter.logic.energyprovider import EnergyProvider


class ProviderSettingsGUI:
    def __init__(self, root: tk.Toplevel | tk.Tk) -> None:
        self.root = root
        self.root.title("Energieversorger einstellen")
        self.root.geometry("290x700")
        self.root.configure(bg="black")
        self.root.resizable(False, False)
        self.provider = EnergyProvider()

        container = ttk.Frame(self.root)
        canvas = tk.Canvas(container, bg="black", highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)

        self.scrollable_frame.bind(
            "<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        container.pack(fill="both", expand=True)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.create_provider_settings()

    def create_provider_settings(self) -> None:
        self._add_label("Energieversorger einstellen", font_size=16, pady=10)

        self.electricity_calendar, self.electricity_annual_energy = self._add_contract(
            "Strom Vertrag", pady=5
        )
        self.gas_calendar, self.gas_annual_energy = self._add_contract("Gas Vertrag", pady=10)

        save_button = tk.Button(
            self.scrollable_frame,
            text="Speichern",
            font=("Arial", 12),
            command=self.save_provider_settings,
        )
        save_button.pack(pady=10)
        close_button = tk.Button(
            self.scrollable_frame, text="Schließen", font=("Arial", 12), command=self.root.destroy
        )
        close_button.pack(pady=5)

    def _add_label(self, text: str, font_size: int | None = None, pady: int = 0) -> None:
        label = tk.Label(self.scrollable_frame, text=text, fg="white", bg="black")
        if font_size:
            label.configure(font=("Arial", font_size))
        label.pack(pady=pady)

    def _add_contract(self, title: str, pady: int) -> tuple[Calendar, tk.Entry]:
        """Eingabefelder eines Vertrags: Startdatum und jährliche Energie."""
        self._add_label(title, font_size=14, pady=pady)
        self._add_label("Vertragsstart:")
        calendar = Calendar(self.scrollable_frame, selectmode="day", date_pattern="yyyy-MM-dd")
        calendar.pack(pady=5)
        self._add_label("Jährliche Energie (kWh):")
        annual_energy = tk.Entry(self.scrollable_frame, width=30)
        annual_energy.pack(pady=5)
        return calendar, annual_energy

    def save_provider_settings(self) -> None:
        try:
            electricity_annual_energy = self.electricity_annual_energy.get()
            gas_annual_energy = self.gas_annual_energy.get()

            # isdecimal statt isdigit: Zeichen wie "²" kann int() nicht umwandeln
            if not electricity_annual_energy.isdecimal():
                raise ValueError("Die jährliche Energie für Strom muss eine ganze Zahl sein.")
            if not gas_annual_energy.isdecimal():
                raise ValueError("Die jährliche Energie für Gas muss eine ganze Zahl sein.")

            self.provider.add_provider(
                "electricity", int(electricity_annual_energy), self.electricity_calendar.get_date()
            )
            self.provider.add_provider("gas", int(gas_annual_energy), self.gas_calendar.get_date())

            messagebox.showinfo("Erfolg", "Einstellungen wurden erfolgreich gespeichert!")
        except ValueError as e:
            messagebox.showerror("Fehler", str(e))
        except Exception as e:
            messagebox.showerror("Fehler", f"Ein unerwarteter Fehler ist aufgetreten: {e}")
