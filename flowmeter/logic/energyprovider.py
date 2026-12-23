from datetime import datetime
from itertools import pairwise
from typing import Any, TypedDict

from dateutil.relativedelta import relativedelta

from flowmeter.database.database import Database, Row

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


class Provider(TypedDict):
    energy_type: str
    annual_energy: int
    start_date: str


class MonthlyConsumption(TypedDict):
    date: str
    consumption: float


def _to_provider(row: Row) -> Provider:
    return {"energy_type": row[1], "annual_energy": row[2], "start_date": row[3]}


class EnergyProvider:
    def __init__(self, database: Database | None = None) -> None:
        self.database = database or Database.open_default()

    def add_provider(self, energy_type: str, annual_energy: int, start_date: str) -> None:
        try:
            self.database.insert_energy_provider(energy_type, annual_energy, start_date)
        except Exception as e:
            raise ValueError(
                f"Fehler beim Hinzufügen/Aktualisieren des Energieanbieters: {e}"
            ) from e

    def update_provider(self, energy_type: str, annual_energy: int, start_date: str) -> None:
        try:
            self.database.update_energy_provider(energy_type, annual_energy, start_date)
        except Exception as e:
            raise ValueError(f"Fehler beim Aktualisieren des Energieanbieters: {e}") from e

    def delete_provider(self, energy_type: str) -> None:
        try:
            self.database.delete_energy_provider(energy_type)
        except Exception as e:
            raise ValueError(f"Fehler beim Löschen des Energieanbieters: {e}") from e

    def get_provider(self, energy_type: str) -> Provider | None:
        try:
            row = self.database.get_energy_provider(energy_type)
        except Exception as e:
            raise ValueError(f"Fehler beim Abrufen des Energieanbieters: {e}") from e
        return _to_provider(row) if row else None

    def get_all_providers(self) -> list[Provider]:
        try:
            rows = self.database.get_all_energy_providers()
        except Exception as e:
            raise ValueError(f"Fehler beim Abrufen aller Energieanbieter: {e}") from e
        return [_to_provider(row) for row in rows]

    def prepare_monthly_data(
        self, energy_type: str, current_date: datetime | None = None
    ) -> list[MonthlyConsumption]:
        """Monatliche Sollwerte von einem Jahr vor bis ein Jahr nach dem Stichtag."""
        try:
            provider = self.get_provider(energy_type)
            if not provider:
                raise ValueError(f"Kein Anbieter mit Typ {energy_type} gefunden.")

            start_date = datetime.strptime(provider["start_date"], "%Y-%m-%d")
            monthly_energy = provider["annual_energy"] / 12
            # Jeden Monat vom Stichtag aus rechnen: schrittweise addiert würde aus dem 31.
            # nach dem ersten kürzeren Monat dauerhaft der 28., 29. oder 30.
            reference_date = current_date or datetime.now()
            dates = [reference_date + relativedelta(months=offset) for offset in range(-12, 13)]
            return [
                {"date": date.strftime("%Y-%m-%d"), "consumption": monthly_energy}
                for date in dates
                if date >= start_date
            ]
        except Exception as e:
            raise ValueError(f"Fehler bei der Vorbereitung der monatlichen Daten: {e}") from e

    def calculate_consumption(self, meter_type: str) -> dict[str, Any]:
        """Verbrauch pro Stunde zwischen je zwei aufeinanderfolgenden Zählerständen."""
        try:
            if meter_type not in ("electricity", "gas"):
                raise ValueError("Ungültiger Zählertyp. Verwenden Sie 'electricity' oder 'gas'.")

            entries = sorted(
                (datetime.strptime(timestamp, TIMESTAMP_FORMAT), record_id, reading)
                for record_id, timestamp, reading in self.database.get_all_entries(meter_type)
            )

            if len(entries) < 2:
                return {"message": "Nicht genügend Datenpunkte für Verbrauchsberechnung."}

            consumptions = []
            for (previous_time, _, previous_reading), (time, _, reading) in pairwise(entries):
                hours = (time - previous_time).total_seconds() / 3600
                if hours > 0:
                    consumptions.append((reading - previous_reading) / hours)

            if not consumptions:
                return {
                    "message": "Keine gültigen Verbrauchsdaten vorhanden.",
                    "average_consumption": None,
                    "consumptions": [],
                    "total_entries": len(entries),
                }

            return {
                "average_consumption": sum(consumptions) / len(consumptions),
                "consumptions": consumptions,
                "total_entries": len(entries),
            }

        except Exception as e:
            raise ValueError(f"Fehler bei der Verbrauchsberechnung: {e}") from e
