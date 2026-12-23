import sqlite3
from contextlib import closing

import pytest

from flowmeter.gui.electricitymeter import ElectricityMeterGUI
from flowmeter.gui.gasmeter import GasMeterGUI
from flowmeter.logic.meters import ElectricityMeter, GasMeter

INVALID = ("showerror", "Fehler", "Ungültiger Zählerstand. Überprüfen Sie die Eingabe.")


def digits(gui):
    return "".join(str(counter.get_value()) for counter in gui.counters)


def enter(gui, text):
    for counter, digit in zip(gui.counters, text, strict=True):
        counter.set_value(int(digit))


def drop_tables(path):
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript("DROP TABLE ElectricityMeter; DROP TABLE GasMeter;")


@pytest.mark.parametrize(
    ("gui_class", "expected", "decimals"), [(ElectricityMeterGUI, 7, 1), (GasMeterGUI, 8, 3)]
)
def test_starts_with_zeros_and_red_decimal_places(root, gui_class, expected, decimals):
    gui = gui_class(root)
    assert digits(gui) == "0" * expected
    colors = [counter.canvas.cget("highlightbackground") for counter in gui.counters]
    assert colors == ["black"] * (expected - decimals) + ["red"] * decimals


@pytest.mark.parametrize(
    ("gui_class", "meter_class", "reading", "expected"),
    [
        (ElectricityMeterGUI, ElectricityMeter, 1234.5, "0012345"),
        (ElectricityMeterGUI, ElectricityMeter, 1000.0, "0010000"),
        (GasMeterGUI, GasMeter, 12.345, "00012345"),
        (GasMeterGUI, GasMeter, 1000.0, "01000000"),
    ],
)
def test_starts_with_last_reading(root, gui_class, meter_class, reading, expected):
    meter_class().record_reading(reading)
    assert digits(gui_class(root)) == expected


@pytest.mark.parametrize(
    ("gui_class", "meter_class", "entered", "reading", "name"),
    [
        (ElectricityMeterGUI, ElectricityMeter, "1234567", 123456.7, "Strom"),
        (GasMeterGUI, GasMeter, "12345678", 12345.678, "Gas"),
    ],
)
def test_save_stores_reading(root, dialogs, press, gui_class, meter_class, entered, reading, name):
    gui = gui_class(root)
    enter(gui, entered)
    press(root, "Speichern")
    assert meter_class().get_last_record() == reading
    assert dialogs.shown == [("showinfo", "Erfolg!", f"{name}-Zählerstand gespeichert!")]


def test_save_rejects_smaller_reading(root, dialogs, press):
    GasMeter().record_reading(100.5)
    gui = GasMeterGUI(root)
    enter(gui, "00100499")
    press(root, "Speichern")
    assert dialogs.shown == [INVALID]
    assert GasMeter().get_last_record() == 100.5


def test_reset_restores_last_reading(root, press):
    ElectricityMeter().record_reading(42.0)
    gui = ElectricityMeterGUI(root)
    enter(gui, "9999999")
    press(root, "Zurücksetzen")
    assert digits(gui) == "0000420"


@pytest.mark.parametrize(("gui_class", "count"), [(ElectricityMeterGUI, 7), (GasMeterGUI, 8)])
def test_database_error(root, dialogs, press, default_database, gui_class, count):
    gui = gui_class(root)
    enter(gui, "1" * count)
    drop_tables(default_database)

    press(root, "Speichern")
    assert dialogs.shown == [("showerror", "Fehler", "Ein unerwarteter Fehler ist aufgetreten.")]

    press(root, "Zurücksetzen")
    assert digits(gui) == "0" * count
