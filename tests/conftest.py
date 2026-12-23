"""Gemeinsame Fixtures. Alle Datenbanken liegen im temporären Ordner des jeweiligen Tests."""

import sqlite3
import tkinter as tk
from contextlib import closing
from tkinter import messagebox

import pytest

from flowmeter.database import database as database_module
from flowmeter.database.database import Database

METER_TABLES = {
    "electricity": ("ElectricityMeter", "electricityMeterReading"),
    "gas": ("GasMeter", "gasMeterReading"),
}


@pytest.fixture(autouse=True)
def default_database(tmp_path, monkeypatch):
    """Lenkt die Datenbank der Anwendung um, damit kein Test echte Daten anfasst."""
    path = tmp_path / "anwendung.db"
    monkeypatch.setattr(database_module, "DEFAULT_DATABASE", path)
    return path


@pytest.fixture
def test_database(tmp_path):
    database = Database(database_name=tmp_path / "test_flowmeter.db")
    database.initialize()
    return database


@pytest.fixture
def add_reading():
    """Trägt einen Zählerstand mit festem Zeitstempel ein."""

    def add(database, meter_type, timestamp, reading):
        table, column = METER_TABLES[meter_type]
        with closing(sqlite3.connect(database.database_name)) as connection, connection:
            connection.execute(
                f"INSERT INTO {table} (timestamp, {column}) VALUES (?, ?)", (timestamp, reading)
            )

    return add


@pytest.fixture
def root():
    window = tk.Tk()
    yield window
    window.destroy()


class Dialogs:
    """Ersetzt die Dialogfenster: merkt sich die Aufrufe und beantwortet Rückfragen."""

    def __init__(self):
        self.shown = []
        self.answer = True

    def record(self, kind):
        def show(title, message):
            self.shown.append((kind, title, message))
            return self.answer

        return show


@pytest.fixture
def dialogs(monkeypatch):
    dialogs = Dialogs()
    for kind in ("showinfo", "showwarning", "showerror", "askyesno"):
        monkeypatch.setattr(messagebox, kind, dialogs.record(kind))
    return dialogs


@pytest.fixture
def press():
    """Drückt den Knopf mit der angegebenen Beschriftung."""

    def find(widget, text):
        for child in widget.winfo_children():
            if isinstance(child, tk.Button) and child.cget("text") == text:
                yield child
            yield from find(child, text)

    def press_button(window, text):
        (button,) = find(window, text)
        button.invoke()

    return press_button
