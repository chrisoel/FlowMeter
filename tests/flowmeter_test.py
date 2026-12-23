import runpy
import subprocess
import sys
import tkinter as tk
from pathlib import Path

import pytest

from flowmeter.database.database import Database
from flowmeter.flowmeter import FlowMeterGUI
from flowmeter.gui.datadisplay import DataDisplayGUI
from flowmeter.logic.energyprovider import EnergyProvider
from flowmeter.logic.meters import ElectricityMeter, GasMeter

SCRIPT = Path(__file__).resolve().parent.parent / "flowmeter" / "flowmeter.py"


@pytest.fixture
def app(root):
    return FlowMeterGUI(root)


@pytest.fixture
def open_displays(monkeypatch):
    """Sammelt die geöffneten Datenanzeigen, um ihre Tabellen bedienen zu können."""
    displays = []
    create_table = DataDisplayGUI.create_table

    def recording_create_table(self):
        displays.append(self)
        create_table(self)

    monkeypatch.setattr(DataDisplayGUI, "create_table", recording_create_table)
    return displays


def test_menu(app):
    texts = [
        child.cget("text") for child in app.root.winfo_children() if isinstance(child, tk.Button)
    ]
    assert app.root.title() == "FlowMeter Menü"
    assert texts == [
        "Gas-Zählerstand eingeben",
        "Gasdaten anzeigen",
        "Strom-Zählerstand eingeben",
        "Stromdaten anzeigen",
        "Energieversorger einstellen",
        "Alles zurücksetzen",
        "Beenden",
    ]


def test_only_one_sub_window_is_open(app, press):
    previous = None
    for text in (
        "Gas-Zählerstand eingeben",
        "Strom-Zählerstand eingeben",
        "Energieversorger einstellen",
    ):
        press(app.root, text)
        assert app.current_window.title() == text
        assert previous is None or not previous.winfo_exists()
        previous = app.current_window


def test_sub_window_can_be_reopened_after_closing(app, press):
    press(app.root, "Gas-Zählerstand eingeben")
    app.current_window.destroy()
    press(app.root, "Gas-Zählerstand eingeben")
    assert app.current_window.winfo_exists()


@pytest.mark.parametrize("name", ["Gasdaten", "Stromdaten"])
def test_show_without_data(app, dialogs, press, name):
    press(app.root, f"{name} anzeigen")
    assert dialogs.shown == [("showinfo", name, "Keine Daten verfügbar.")]
    assert app.current_window is None


@pytest.mark.parametrize(
    ("name", "meter_class", "other_class"),
    [("Gasdaten", GasMeter, ElectricityMeter), ("Stromdaten", ElectricityMeter, GasMeter)],
)
def test_show_and_delete(app, dialogs, press, open_displays, name, meter_class, other_class):
    meter_class().record_reading(1.5)
    meter_class().record_reading(2.5)
    other_class().record_reading(7.5)

    press(app.root, f"{name} anzeigen")
    (display,) = open_displays
    assert app.current_window.title() == f"{name} anzeigen"
    assert sorted(row[2] for row in display.data) == [1.5, 2.5]

    (first,) = (i for i in display.tree.get_children() if display.tree.set(i, "ID") == "1")
    display.tree.selection_set(first)
    press(app.current_window, "Ausgewählten Eintrag löschen")

    assert dialogs.shown[-1] == ("showinfo", "Erfolg", "Eintrag mit ID 1 wurde gelöscht.")
    assert [row[2] for row in meter_class().get_all_records()] == [2.5]
    assert [row[2] for row in other_class().get_all_records()] == [7.5]


def test_failed_delete_is_reported_and_keeps_the_row(
    app, dialogs, press, open_displays, monkeypatch
):
    def fail(*_args):
        raise OSError("gesperrt")

    GasMeter().record_reading(1.5)
    press(app.root, "Gasdaten anzeigen")
    (display,) = open_displays
    monkeypatch.setattr(Database, "delete_entry", fail)

    display.tree.selection_set(display.tree.get_children())
    press(app.current_window, "Ausgewählten Eintrag löschen")

    kind, _, message = dialogs.shown[-1]
    assert kind == "showerror"
    assert message.startswith("Fehler beim Löschen des Eintrags:")
    assert "gesperrt" in message
    assert len(display.tree.get_children()) == 1


def test_read_error_is_reported(app, dialogs, press, default_database):
    default_database.write_text("Das ist keine SQLite-Datei. " * 50, encoding="utf-8")
    press(app.root, "Stromdaten anzeigen")
    ((kind, _, message),) = dialogs.shown
    assert kind == "showerror"
    assert message.startswith("Fehler beim Abrufen der Stromdaten:")


@pytest.mark.parametrize("confirmed", [True, False])
def test_reset(app, dialogs, press, confirmed):
    GasMeter().record_reading(1.5)
    ElectricityMeter().record_reading(2.5)
    EnergyProvider().add_provider("gas", 1200, "2025-01-01")
    dialogs.answer = confirmed

    press(app.root, "Alles zurücksetzen")

    expected = 0 if confirmed else 1
    assert len(GasMeter().get_all_records()) == expected
    assert len(ElectricityMeter().get_all_records()) == expected
    assert len(EnergyProvider().get_all_providers()) == expected
    assert [kind for kind, _, _ in dialogs.shown] == (
        ["askyesno", "showinfo"] if confirmed else ["askyesno"]
    )


def test_program_runs_until_quit(monkeypatch, press):
    windows = []
    mainloop = tk.Misc.mainloop

    def mainloop_with_quit(self, n=0):
        windows.append(self)
        self.after(10, press, self, "Beenden")
        mainloop(self, n)

    monkeypatch.setattr(tk.Misc, "mainloop", mainloop_with_quit)
    runpy.run_path(str(SCRIPT), run_name="__main__")

    (window,) = windows
    assert window.title() == "FlowMeter Menü"
    window.destroy()


def test_script_finds_the_package_from_any_directory(tmp_path):
    code = f"import runpy; runpy.run_path({str(SCRIPT)!r}, run_name='import')"
    subprocess.run([sys.executable, "-c", code], cwd=tmp_path, check=True)
