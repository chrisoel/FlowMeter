"""Gemeinsame Fixtures. Alle Datenbanken liegen im temporären Ordner des jeweiligen Tests."""

import sqlite3
from contextlib import closing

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
