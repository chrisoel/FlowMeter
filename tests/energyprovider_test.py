import sqlite3
from datetime import datetime

import pytest

from flowmeter.database.database import Database
from flowmeter.logic.energyprovider import EnergyProvider


def test_add_energy_provider(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("electricity", 2000, "2025-01-01")
    result = provider.get_provider("electricity")

    assert result is not None
    assert result["energy_type"] == "electricity"
    assert result["annual_energy"] == 2000
    assert result["start_date"] == "2025-01-01"


def test_update_energy_provider(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("gas", 1500, "2025-01-01")
    provider.update_provider("gas", 1800, "2025-06-01")
    result = provider.get_provider("gas")

    assert result is not None
    assert result["energy_type"] == "gas"
    assert result["annual_energy"] == 1800
    assert result["start_date"] == "2025-06-01"


def test_get_all_energy_providers(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("electricity", 2000, "2025-01-01")
    provider.add_provider("gas", 1500, "2025-01-01")
    results = provider.get_all_providers()

    assert len(results) == 2
    assert results[0]["energy_type"] == "electricity"
    assert results[1]["energy_type"] == "gas"


def test_delete_energy_provider(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("electricity", 2000, "2025-01-01")
    provider.delete_provider("electricity")
    result = provider.get_provider("electricity")

    assert result is None


def test_calculate_consumption(test_database, add_reading):
    add_reading(test_database, "electricity", "2025-01-01 00:00:00", 1000.0)
    add_reading(test_database, "electricity", "2025-01-01 10:00:00", 1500.0)
    add_reading(test_database, "electricity", "2025-01-01 20:00:00", 1800.5)

    result = EnergyProvider(database=test_database).calculate_consumption("electricity")

    assert result["consumptions"] == pytest.approx([50.0, 30.05])
    assert result["average_consumption"] == pytest.approx(40.025)
    assert result["total_entries"] == 3


def test_calculate_consumption_orders_by_time_and_skips_equal_timestamps(
    test_database, add_reading
):
    add_reading(test_database, "gas", "2025-01-01 02:00:00", 14.0)
    add_reading(test_database, "gas", "2025-01-01 00:00:00", 10.0)
    add_reading(test_database, "gas", "2025-01-01 00:00:00", 11.0)

    result = EnergyProvider(database=test_database).calculate_consumption("gas")

    assert result["consumptions"] == [1.5]
    assert result["total_entries"] == 3


def test_calculate_consumption_without_usable_data(test_database, add_reading):
    provider = EnergyProvider(database=test_database)
    add_reading(test_database, "gas", "2025-01-01 00:00:00", 10.0)
    assert provider.calculate_consumption("gas") == {
        "message": "Nicht genügend Datenpunkte für Verbrauchsberechnung."
    }

    add_reading(test_database, "gas", "2025-01-01 00:00:00", 11.0)
    assert provider.calculate_consumption("gas") == {
        "message": "Keine gültigen Verbrauchsdaten vorhanden.",
        "average_consumption": None,
        "consumptions": [],
        "total_entries": 2,
    }


def test_calculate_consumption_rejects_unknown_meter(test_database):
    with pytest.raises(ValueError, match="Ungültiger Zählertyp"):
        EnergyProvider(database=test_database).calculate_consumption("water")


def test_monthly_data_covers_one_year_before_and_after(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("electricity", 2400, "2020-01-01")

    data = provider.prepare_monthly_data("electricity", datetime(2025, 6, 15))

    assert len(data) == 25
    assert data[0] == {"date": "2024-06-15", "consumption": 200.0}
    assert data[-1] == {"date": "2026-06-15", "consumption": 200.0}


def test_monthly_data_starts_with_contract(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("gas", 1200, "2025-06-01")

    data = provider.prepare_monthly_data("gas", datetime(2025, 6, 1))

    assert data[0]["date"] == "2025-06-01"
    assert len(data) == 13


def test_monthly_data_keeps_end_of_month(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("gas", 1200, "2020-01-01")

    dates = [point["date"] for point in provider.prepare_monthly_data("gas", datetime(2025, 1, 31))]

    assert dates[:3] == ["2024-01-31", "2024-02-29", "2024-03-31"]
    assert dates[-1] == "2026-01-31"


def test_monthly_data_uses_today_by_default(test_database):
    provider = EnergyProvider(database=test_database)
    provider.add_provider("gas", 1200, "2000-01-01")
    before = datetime.now().strftime("%Y-%m-%d")
    middle = provider.prepare_monthly_data("gas")[12]["date"]
    assert before <= middle <= datetime.now().strftime("%Y-%m-%d")


def test_monthly_data_without_provider(test_database):
    with pytest.raises(ValueError, match="Kein Anbieter mit Typ gas gefunden"):
        EnergyProvider(database=test_database).prepare_monthly_data("gas")


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda p: p.add_provider("gas", 1, "2025-01-01"), "Hinzufügen/Aktualisieren"),
        (lambda p: p.update_provider("gas", 1, "2025-01-01"), "beim Aktualisieren"),
        (lambda p: p.delete_provider("gas"), "beim Löschen"),
        (lambda p: p.get_provider("gas"), "beim Abrufen des Energieanbieters"),
        (lambda p: p.get_all_providers(), "beim Abrufen aller Energieanbieter"),
        (lambda p: p.calculate_consumption("gas"), "bei der Verbrauchsberechnung"),
    ],
)
def test_database_errors_are_reported(tmp_path, call, message):
    # Nicht initialisiert: Tabellen und Sichten fehlen.
    provider = EnergyProvider(database=Database(database_name=tmp_path / "leer.db"))
    with pytest.raises(ValueError, match=message) as error:
        call(provider)
    assert isinstance(error.value.__cause__, sqlite3.OperationalError)


def test_default_database_is_created(default_database):
    assert EnergyProvider().get_all_providers() == []
    assert default_database.exists()
