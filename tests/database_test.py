import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from flowmeter.database.database import Database

ROOT = Path(__file__).resolve().parent.parent


def test_database_file_creation(test_database):
    db = test_database
    assert db.database_name.exists(), "Die Datenbankdatei sollte existieren."


def test_electricity_meter_entry(test_database):
    db = test_database
    db.insert_electricity_meter(123456.7)
    result = db.get_all_electricity_meters()
    assert len(result) == 1, "Es sollte genau einen Stromzähler-Eintrag geben."
    assert result[0][2] == 123456.7, "Der Stromzählerwert sollte korrekt sein."


def test_gas_meter_entry(test_database):
    db = test_database
    db.insert_gas_meter(12345.678)
    result = db.get_all_gas_meters()
    assert len(result) == 1, "Es sollte genau einen Gaszähler-Eintrag geben."
    assert result[0][2] == 12345.678, "Der Gaszählerwert sollte korrekt sein."


def test_invalid_meter_reading(test_database):
    db = test_database
    with pytest.raises(ValueError):
        db.insert_electricity_meter(-123456.7)
    with pytest.raises(ValueError):
        db.insert_gas_meter(-12345.678)
    with pytest.raises(ValueError):
        db.insert_electricity_meter("123456.7")
    with pytest.raises(ValueError):
        db.insert_gas_meter("12345.678")


def test_last_electricity_meter_entry(test_database):
    db = test_database
    db.insert_electricity_meter(123456.7)
    db.insert_electricity_meter(123457.7)
    result = db.get_last_electricity_meter()
    assert result[2] == 123457.7, (
        "Der letzte Stromzählerwert sollte mit dem neuesten Eintrag übereinstimmen."
    )


def test_last_gas_meter_entry(test_database):
    db = test_database
    db.insert_gas_meter(12345.678)
    db.insert_gas_meter(12346.678)
    result = db.get_last_gas_meter()
    assert result[2] == 12346.678, (
        "Der letzte Gaszählerwert sollte mit dem neuesten Eintrag übereinstimmen."
    )


def test_database_clear_functionality(test_database):
    db = test_database
    db.insert_electricity_meter(123456.7)
    db.insert_gas_meter(12345.678)

    assert len(db.get_all_electricity_meters()) > 0, (
        "Es sollten Stromzähler-Einträge vorhanden sein."
    )
    assert len(db.get_all_gas_meters()) > 0, "Es sollten Gaszähler-Einträge vorhanden sein."

    db.delete_all_data()

    assert len(db.get_all_electricity_meters()) == 0, "Die Stromzähler-Tabelle sollte leer sein."
    assert len(db.get_all_gas_meters()) == 0, "Die Gaszähler-Tabelle sollte leer sein."


def test_electricity_meter_pattern_validation(test_database):
    db = test_database
    with pytest.raises(ValueError):
        db.insert_electricity_meter(12345.67)
    with pytest.raises(ValueError):
        db.insert_electricity_meter(1234567.0)
    with pytest.raises(ValueError):
        db.insert_electricity_meter("123456.7")
    with pytest.raises(ValueError):
        db.insert_electricity_meter(1234567)


def test_gas_meter_pattern_validation(test_database):
    db = test_database
    with pytest.raises(ValueError):
        db.insert_gas_meter(1234.6789)
    with pytest.raises(ValueError):
        db.insert_gas_meter(123456.78)
    with pytest.raises(ValueError):
        db.insert_gas_meter("12345.678")
    with pytest.raises(ValueError):
        db.insert_gas_meter(12345678)


def test_insert_energy_provider(test_database):
    db = test_database
    db.insert_energy_provider("electricity", 2000, "2025-01-01")
    result = db.get_energy_provider("electricity")
    assert result[1] == "electricity", "Der Energie-Typ sollte 'electricity' sein."
    assert result[2] == 2000, "Der jährliche Energieverbrauch sollte 2000 sein."


def test_update_energy_provider(test_database):
    db = test_database
    db.insert_energy_provider("gas", 1500, "2025-01-01")
    db.update_energy_provider("gas", 1800, "2025-06-01")
    result = db.get_energy_provider("gas")
    assert result[2] == 1800, "Der jährliche Energieverbrauch sollte auf 1800 aktualisiert sein."
    assert result[3] == "2025-06-01", "Das Startdatum sollte auf '2025-06-01' aktualisiert sein."


def test_delete_energy_provider(test_database):
    db = test_database
    db.insert_energy_provider("electricity", 2000, "2025-01-01")
    db.delete_energy_provider("electricity")
    result = db.get_energy_provider("electricity")
    assert result is None, "Der Eintrag sollte gelöscht sein."


def test_get_all_energy_providers(test_database):
    db = test_database
    db.insert_energy_provider("electricity", 2000, "2025-01-01")
    db.insert_energy_provider("gas", 1500, "2025-01-01")
    results = db.get_all_energy_providers()
    assert len(results) == 2, "Es sollten genau zwei Energieversorger-Einträge vorhanden sein."


def read_schema(path):
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("SELECT type, name FROM sqlite_master").fetchall()


def test_missing_schema_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="Schema-Datei nicht gefunden"):
        Database(schema_file=tmp_path / "fehlt.yaml")


def test_default_database_works_from_any_directory(tmp_path, monkeypatch, default_database):
    other_directory = tmp_path / "woanders"
    other_directory.mkdir()
    monkeypatch.chdir(other_directory)

    Database.open_default().insert_gas_meter(1.5)

    assert Database.open_default().get_last_gas_meter()[2] == 1.5
    assert default_database.exists()
    assert list(other_directory.iterdir()) == []


def test_default_database_keeps_its_location():
    # In einem eigenen Prozess, weil die Tests den Standardpfad umlenken.
    code = "from flowmeter.database.database import Database; print(Database().database_name)"
    output = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    assert Path(output.strip()) == ROOT / "flowmeter" / "database" / "meter_readings.db"


def test_initialize_keeps_existing_data(test_database):
    test_database.insert_gas_meter(12.5)
    test_database.initialize()
    assert [row[2] for row in test_database.get_all_gas_meters()] == [12.5]


def test_initialize_completes_partial_database(tmp_path):
    path = tmp_path / "teilweise.db"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE EnergyData (id INTEGER, energy_type, annual_energy)")
        connection.execute("INSERT INTO EnergyData VALUES (1, 'gas', 1500)")

    Database(database_name=path).initialize()

    assert ("table", "GasMeter") in read_schema(path)
    assert ("view", "electricity_meter_all_entries") in read_schema(path)
    assert Database(database_name=path).get_energy_provider("gas") == (1, "gas", 1500)


def test_initialize_rejects_foreign_file(tmp_path):
    path = tmp_path / "keine_datenbank.db"
    path.write_text("Das ist keine SQLite-Datei. " * 50, encoding="utf-8")
    with pytest.raises(sqlite3.DatabaseError):
        Database(database_name=path).initialize()


def test_insert_energy_provider_replaces_existing_entry(test_database):
    test_database.insert_energy_provider("gas", 1500, "2025-01-01")
    test_database.insert_energy_provider("gas", 1700, "2025-03-01")
    assert test_database.get_all_energy_providers() == [(1, "gas", 1700, "2025-03-01")]


def test_failed_write_is_rolled_back(test_database):
    test_database.insert_energy_provider("gas", 1500, "2025-01-01")
    with pytest.raises(sqlite3.IntegrityError):
        test_database.update_energy_provider("gas", None, "2025-03-01")
    assert test_database.get_energy_provider("gas") == (1, "gas", 1500, "2025-01-01")


def test_rejected_reading_is_not_stored(test_database):
    with pytest.raises(ValueError, match="entspricht nicht dem Muster"):
        test_database.insert_gas_meter(123456.0)
    assert test_database.get_all_gas_meters() == []
    assert test_database.get_last_gas_meter() is None


def test_entries_are_sorted_newest_first(test_database, add_reading):
    add_reading(test_database, "electricity", "2025-01-01 00:00:00", 1.5)
    add_reading(test_database, "electricity", "2025-03-01 00:00:00", 3.5)
    add_reading(test_database, "electricity", "2025-02-01 00:00:00", 2.5)
    readings = [row[2] for row in test_database.get_all_electricity_meters()]
    assert readings == [3.5, 2.5, 1.5]


def test_delete_single_entries(test_database):
    test_database.insert_electricity_meter(1.5)
    test_database.insert_electricity_meter(2.5)
    test_database.insert_gas_meter(3.5)

    test_database.delete_electricity_meter(1)
    assert [row[0] for row in test_database.get_all_electricity_meters()] == [2]
    assert len(test_database.get_all_gas_meters()) == 1

    test_database.delete_gas_meter(1)
    assert test_database.get_all_gas_meters() == []


def test_every_access_closes_its_connection(test_database, monkeypatch):
    connections = []
    connect = sqlite3.connect

    def recording_connect(*args, **kwargs):
        connections.append(connect(*args, **kwargs))
        return connections[-1]

    monkeypatch.setattr(sqlite3, "connect", recording_connect)
    test_database.initialize()
    test_database.insert_gas_meter(1.5)
    test_database.get_last_gas_meter()
    test_database.get_all_gas_meters()
    test_database.delete_all_data()

    assert len(connections) == 5
    for connection in connections:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            connection.execute("SELECT 1")
