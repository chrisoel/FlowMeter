import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from flowmeter.database.database import Row
from flowmeter.logic.energyprovider import EnergyProvider


class DataDisplayGUI:
    """Tabelle der Zählerstände mit einem Diagramm in einem zweiten Fenster.

    `delete_callback` löscht einen Eintrag und meldet, ob das gelungen ist.
    """

    def __init__(
        self,
        root: tk.Toplevel | tk.Tk,
        title: str,
        data: list[Row],
        delete_callback: Callable[[int], bool],
    ) -> None:
        self.root = root
        self.root.title(title)
        self.root.geometry("900x600")
        self.root.configure(bg="black")
        self.data = data
        self.delete_callback = delete_callback
        self.provider = EnergyProvider()
        self.energy_targets = self.load_energy_targets()

        self.create_table()
        self.create_plot_window()
        self.root.bind("<Configure>", self._on_configure)

    def load_energy_targets(self) -> dict[str, float | None]:
        """Lädt die monatlichen Energieziele für Strom und Gas aus der Datenbank."""
        try:
            return {
                energy_type: self._monthly_target(energy_type)
                for energy_type in ("electricity", "gas")
            }
        except ValueError as e:
            print(f"Fehler beim Laden der Energieziele: {e}")
            return {"electricity": None, "gas": None}

    def _monthly_target(self, energy_type: str) -> float | None:
        provider = self.provider.get_provider(energy_type)
        return provider["annual_energy"] / 12 if provider else None

    def create_table(self) -> None:
        tk.Label(self.root, text="Datenanzeige", font=("Arial", 18), fg="white", bg="black").pack(
            pady=10
        )
        table_frame = tk.Frame(self.root, bg="black")
        table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        columns = ("ID", "Datum", "Wert")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        for column in columns:
            self.tree.heading(column, text=column)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        for record in self.data:
            self.tree.insert("", tk.END, values=record)

        button_frame = tk.Frame(self.root, bg="black")
        button_frame.pack(fill=tk.X, pady=10)

        delete_button = tk.Button(
            button_frame,
            text="Ausgewählten Eintrag löschen",
            font=("Arial", 12),
            command=self.delete_selected_entry,
        )
        delete_button.pack(side=tk.LEFT, padx=5)

    def create_plot_window(self) -> None:
        self.plot_window = tk.Toplevel(self.root)
        self.plot_window.title("Datenverlauf")
        self.plot_window.geometry("700x500")
        self.plot_window.configure(bg="white")
        self.plot_window.protocol("WM_DELETE_WINDOW", self.plot_window.withdraw)

        canvas = FigureCanvasTkAgg(self.create_figure(), master=self.plot_window)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        canvas.draw()

        self.update_plot_window_position()

    def create_figure(self) -> Figure:
        sorted_data = sorted(self.data, key=lambda record: record[1])
        timestamps = [record[1] for record in sorted_data]
        values = [record[2] for record in sorted_data]

        sns.set_theme(style="darkgrid")
        # Ohne pyplot: das würde jede Figur bis zum Programmende festhalten.
        figure = Figure(figsize=(6, 4), dpi=100)
        ax = figure.subplots()

        sns.lineplot(
            x=timestamps,
            y=values,
            ax=ax,
            marker="o",
            color="blue",
            linewidth=2.5,
            label="Verbrauchsdaten",
        )

        # Ziel-Linien für Strom und Gas einfügen
        for energy_type, color, label in (
            ("electricity", "green", "Ziel (Strom)"),
            ("gas", "red", "Ziel (Gas)"),
        ):
            target = self.energy_targets[energy_type]
            if target:
                ax.axhline(y=target, color=color, linestyle="--", label=label)

        ax.set_title("Datenverlauf", fontsize=16, weight="bold", color="#333333")
        ax.set_xlabel("Zeit", fontsize=12, color="#555555")
        ax.set_ylabel("Wert", fontsize=12, color="#555555")
        ax.tick_params(axis="x", rotation=45, labelsize=10, colors="#333333")
        ax.tick_params(axis="y", labelsize=10, colors="#333333")
        ax.legend(fontsize=10)
        return figure

    def update_plot_window_position(self) -> None:
        """Hält das Diagramm am rechten Rand der Tabelle."""
        self.root.update_idletasks()
        x = self.root.winfo_x() + self.root.winfo_width()
        y = self.root.winfo_y()
        self.plot_window.geometry(f"+{x}+{y}")

    def _on_configure(self, event: "tk.Event[tk.Misc]") -> None:
        # Das Fenster erhält auch die Ereignisse aller enthaltenen Elemente.
        if event.widget is self.root:
            self.update_plot_window_position()

    def delete_selected_entry(self) -> None:
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning(
                "Warnung", "Bitte wählen Sie einen Eintrag aus, um ihn zu löschen."
            )
            return

        if not messagebox.askyesno("Bestätigung", "Möchten Sie diesen Eintrag wirklich löschen?"):
            return

        for item in selected_items:
            record_id = int(self.tree.item(item, "values")[0])
            if self.delete_callback(record_id):
                self.tree.delete(item)
                self.data = [entry for entry in self.data if entry[0] != record_id]

        self.plot_window.destroy()
        self.create_plot_window()
