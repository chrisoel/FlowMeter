import tkinter as tk
from tkinter import messagebox
from typing import ClassVar

from flowmeter.gui.rotatingcounter import RotatingCounter
from flowmeter.logic.meters import BaseMeter


class MeterInputGUI:
    """Eingabe eines Zählerstands; Unterklassen legen Zähler, Namen und Stellen fest."""

    meter_class: ClassVar[type[BaseMeter]]
    name: ClassVar[str]
    integer_digits: ClassVar[int]
    decimals: ClassVar[int]
    width: ClassVar[int]

    def __init__(self, root: tk.Misc) -> None:
        self.root = root
        self.meter = self.meter_class()
        self.counters: list[RotatingCounter] = []
        self.create_meter()

    def create_meter(self) -> None:
        tk.Label(
            self.root,
            text=f"{self.name}-Zählerstand eingeben",
            font=("Arial", 18),
            fg="white",
            bg="black",
        ).pack(pady=20)
        placeholder = tk.Frame(self.root, width=self.width, height=20, bg="black")
        placeholder.pack()

        for i, digit in enumerate(self.last_record_digits()):
            is_decimal_place = i >= self.integer_digits
            counter = RotatingCounter(
                self.root, 50 + i * 60, 100, initial_value=digit, highlight=is_decimal_place
            )
            self.counters.append(counter)

        tk.Label(self.root, bg="black").pack(pady=80)

        save_button = tk.Button(
            self.root, text="Speichern", font=("Arial", 12), command=self.save_values
        )
        save_button.pack(pady=5)

        reset_button = tk.Button(
            self.root, text="Zurücksetzen", font=("Arial", 12), command=self.reset_to_last
        )
        reset_button.pack(pady=5)

    def last_record_digits(self) -> list[int]:
        """Ziffern des letzten Zählerstands, bei einem Lesefehler lauter Nullen."""
        try:
            last_record = self.meter.get_last_record()
        except Exception:
            last_record = 0.0
        digits = f"{last_record:.{self.decimals}f}".replace(".", "")
        return [int(digit) for digit in digits.zfill(self.integer_digits + self.decimals)]

    def save_values(self) -> None:
        digits = "".join(str(counter.get_value()) for counter in self.counters)
        reading = float(f"{digits[: self.integer_digits]}.{digits[self.integer_digits :]}")

        try:
            self.meter.record_reading(reading)
        except ValueError:
            messagebox.showerror("Fehler", "Ungültiger Zählerstand. Überprüfen Sie die Eingabe.")
        except Exception:
            messagebox.showerror("Fehler", "Ein unerwarteter Fehler ist aufgetreten.")
        else:
            messagebox.showinfo("Erfolg!", f"{self.name}-Zählerstand gespeichert!")

    def reset_to_last(self) -> None:
        for counter, digit in zip(self.counters, self.last_record_digits(), strict=True):
            counter.set_value(digit)
