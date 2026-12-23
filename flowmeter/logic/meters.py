from typing import ClassVar

from flowmeter.database.database import Database, Row


class BaseMeter:
    """Gemeinsame Logik der Zähler; Unterklassen legen `meter_type` fest."""

    meter_type: ClassVar[str]

    def __init__(self, database: Database | None = None) -> None:
        self.record = 0.0
        self.database = database or Database.open_default()

    def record_reading(self, new_record: float) -> None:
        if not isinstance(new_record, float):
            raise ValueError("Ungültige Eingabe. Es sind nur Fließkommazahlen erlaubt.")

        if new_record < 0:
            raise ValueError("Der Zählerstand darf nicht negativ sein.")

        if new_record < self.get_last_record():
            raise ValueError("Der neue Zählerstand muss größer sein als der letzte Zählerstand.")

        self.record = new_record
        self.save_reading()

    def save_reading(self) -> None:
        self.database.insert_meter_reading(self.meter_type, self.record)

    def get_last_record(self) -> float:
        last_entry = self.database.get_last_entry(self.meter_type)
        if last_entry is None:
            return 0.0
        # SQLite speichert ganze Zahlen in DECIMAL-Spalten als INTEGER, 1000.0 kommt als 1000 zurück
        return float(last_entry[2])

    def get_all_records(self) -> list[Row]:
        return self.database.get_all_entries(self.meter_type)

    def reset_all_data(self) -> None:
        self.database.delete_all_data()

    def delete_record(self, record_id: int) -> None:
        try:
            self.database.delete_entry(self.meter_type, record_id)
        except Exception as e:
            raise ValueError(f"Fehler beim Löschen des Eintrags mit ID {record_id}: {e}") from e


class ElectricityMeter(BaseMeter):
    meter_type = "electricity"


class GasMeter(BaseMeter):
    meter_type = "gas"
