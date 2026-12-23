import pytest

from flowmeter.database.database import Database
from flowmeter.logic.meters import ElectricityMeter, GasMeter


def test_record_reading_electricity_successful(test_database):
    electricity = ElectricityMeter(database=test_database)
    electricity.record_reading(123456.7)
    assert electricity.record == 123456.7


def test_record_reading_gas_successful(test_database):
    gas = GasMeter(database=test_database)
    gas.record_reading(12345.678)
    assert gas.record == 12345.678


def test_record_reading_negative_value(test_database):
    electricity = ElectricityMeter(database=test_database)
    with pytest.raises(ValueError, match=r"Der Zählerstand darf nicht negativ sein\."):
        electricity.record_reading(-123456.7)

    gas = GasMeter(database=test_database)
    with pytest.raises(ValueError, match=r"Der Zählerstand darf nicht negativ sein\."):
        gas.record_reading(-12345.678)


def test_record_reading_less_than_last_value(test_database):
    electricity = ElectricityMeter(database=test_database)
    electricity.record_reading(123456.7)
    with pytest.raises(
        ValueError, match=r"Der neue Zählerstand muss größer sein als der letzte Zählerstand\."
    ):
        electricity.record_reading(123455.6)

    gas = GasMeter(database=test_database)
    gas.record_reading(12345.678)
    with pytest.raises(
        ValueError, match=r"Der neue Zählerstand muss größer sein als der letzte Zählerstand\."
    ):
        gas.record_reading(12345.5)


def test_reading_saved_to_database(test_database):
    electricity = ElectricityMeter(database=test_database)
    electricity.record_reading(123456.7)

    gas = GasMeter(database=test_database)
    gas.record_reading(12345.678)

    electricity_result = test_database.get_last_electricity_meter()
    gas_result = test_database.get_last_gas_meter()

    assert electricity_result is not None
    assert gas_result is not None

    assert electricity_result[2] == 123456.7
    assert gas_result[2] == 12345.678


def test_reading_boundary_values(test_database):
    electricity = ElectricityMeter(database=test_database)
    electricity.record_reading(100000.0)
    electricity.record_reading(999999.9)

    gas = GasMeter(database=test_database)
    gas.record_reading(10000.000)
    gas.record_reading(99999.999)


@pytest.mark.parametrize("meter_class", [ElectricityMeter, GasMeter])
def test_whole_number_is_returned_as_float(test_database, meter_class):
    meter = meter_class(database=test_database)
    meter.record_reading(1000.0)
    assert meter.get_last_record() == 1000.0
    assert isinstance(meter.get_last_record(), float)


def test_last_record_of_empty_database(test_database):
    assert GasMeter(database=test_database).get_last_record() == 0.0


@pytest.mark.parametrize("value", ["1.5", 1, None])
def test_record_reading_accepts_only_floats(test_database, value):
    with pytest.raises(ValueError, match="nur Fließkommazahlen"):
        GasMeter(database=test_database).record_reading(value)
    assert test_database.get_all_gas_meters() == []


def test_same_reading_may_be_recorded_again(test_database):
    gas = GasMeter(database=test_database)
    gas.record_reading(5.5)
    gas.record_reading(5.5)
    assert [row[2] for row in gas.get_all_records()] == [5.5, 5.5]


def test_meters_are_independent(test_database):
    electricity = ElectricityMeter(database=test_database)
    gas = GasMeter(database=test_database)
    electricity.record_reading(500.5)
    gas.record_reading(3.125)

    electricity.delete_record(1)

    assert electricity.get_all_records() == []
    assert gas.get_last_record() == 3.125


def test_reset_deletes_everything(test_database):
    gas = GasMeter(database=test_database)
    gas.record_reading(3.125)
    ElectricityMeter(database=test_database).record_reading(500.5)
    test_database.insert_energy_provider("gas", 1500, "2025-01-01")

    gas.reset_all_data()

    assert test_database.get_all_gas_meters() == []
    assert test_database.get_all_electricity_meters() == []
    assert test_database.get_all_energy_providers() == []


def test_failed_delete_names_the_record(tmp_path):
    meter = GasMeter(database=Database(database_name=tmp_path / "leer.db"))
    with pytest.raises(ValueError, match="Eintrags mit ID 7"):
        meter.delete_record(7)


def test_default_database_is_shared_between_meters(default_database):
    GasMeter().record_reading(3.125)
    assert GasMeter().get_last_record() == 3.125
    assert default_database.exists()
