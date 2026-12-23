import tkinter as tk

import pytest

from flowmeter.gui.providersettings import ProviderSettingsGUI
from flowmeter.logic.energyprovider import EnergyProvider


@pytest.fixture
def gui(root):
    return ProviderSettingsGUI(tk.Toplevel(root))


def fill(gui, electricity, gas):
    gui.electricity_annual_energy.insert(0, electricity)
    gui.gas_annual_energy.insert(0, gas)


def test_save_stores_both_contracts(gui, dialogs, press):
    fill(gui, "2400", "12000")
    gui.electricity_calendar.selection_set("2025-01-15")
    gui.gas_calendar.selection_set("2025-02-28")

    press(gui.root, "Speichern")

    assert dialogs.shown == [
        ("showinfo", "Erfolg", "Einstellungen wurden erfolgreich gespeichert!")
    ]
    assert EnergyProvider().get_all_providers() == [
        {"energy_type": "electricity", "annual_energy": 2400, "start_date": "2025-01-15"},
        {"energy_type": "gas", "annual_energy": 12000, "start_date": "2025-02-28"},
    ]


@pytest.mark.parametrize(
    ("electricity", "gas", "name"),
    [("", "1", "Strom"), ("12.5", "1", "Strom"), ("1", "-3", "Gas"), ("1", "10²", "Gas")],
)
def test_save_rejects_anything_but_whole_numbers(gui, dialogs, press, electricity, gas, name):
    fill(gui, electricity, gas)
    press(gui.root, "Speichern")
    message = f"Die jährliche Energie für {name} muss eine ganze Zahl sein."
    assert dialogs.shown == [("showerror", "Fehler", message)]
    assert EnergyProvider().get_all_providers() == []


def test_unexpected_error_is_shown(gui, dialogs, press, monkeypatch):
    def fail(*_args):
        raise RuntimeError("kaputt")

    monkeypatch.setattr(gui.provider, "add_provider", fail)
    fill(gui, "1", "1")
    press(gui.root, "Speichern")
    assert dialogs.shown == [
        ("showerror", "Fehler", "Ein unerwarteter Fehler ist aufgetreten: kaputt")
    ]


def test_close_button_closes_only_this_window(root, gui, press):
    press(gui.root, "Schließen")
    assert not gui.root.winfo_exists()
    assert root.winfo_exists()


def test_content_is_scrollable(root, gui):
    root.update()
    canvas = gui.scrollable_frame.master
    height = int(canvas.cget("scrollregion").split()[3])
    assert height == gui.scrollable_frame.winfo_height() > 1
