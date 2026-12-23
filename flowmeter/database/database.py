import re
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Self

import yaml

DEFAULT_DATABASE = Path(__file__).with_name("meter_readings.db")
DEFAULT_SCHEMA = Path(__file__).with_name("database_model.yaml")

# Erlaubte Zählerstände: Strom 6 Vor- und 1 Nachkommastelle, Gas 5 Vor- und 3 Nachkommastellen
READING_PATTERNS = {
    "electricity": r"^\d{0,6}(\.\d)?$",
    "gas": r"^\d{0,5}(\.\d{1,3})?$",
}

type Row = tuple[Any, ...]


class Database:
    def __init__(
        self,
        database_name: str | Path | None = None,
        schema_file: str | Path | None = None,
    ) -> None:
        self.database_name = Path(database_name or DEFAULT_DATABASE)
        self.schema_file = Path(schema_file or DEFAULT_SCHEMA)
        self._load_schema()

    @classmethod
    def open_default(cls) -> Self:
        """Öffnet die Datenbank der Anwendung und legt sie bei Bedarf an."""
        database = cls()
        database.initialize()
        return database

    def _load_schema(self) -> None:
        try:
            schema = yaml.safe_load(self.schema_file.read_text(encoding="utf-8"))
        except FileNotFoundError as e:
            raise FileNotFoundError(f"Schema-Datei nicht gefunden: {e}") from e
        self.tables: list[dict[str, Any]] = schema["database"]["tables"]
        self.views: list[dict[str, str]] = schema["database"]["views"]
        self.sql: dict[str, str] = schema["database"]["sql"]

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Verbindung für einen Zugriff: Commit bei Erfolg, sonst Rollback, danach geschlossen."""
        with closing(sqlite3.connect(self.database_name)) as connection, connection:
            yield connection

    def _execute(self, sql: str, params: tuple[object, ...] = ()) -> None:
        with self._connect() as connection:
            connection.execute(sql, params)

    def _fetch_one(self, sql: str, params: tuple[object, ...] = ()) -> Row | None:
        with self._connect() as connection:
            row: Row | None = connection.execute(sql, params).fetchone()
            return row

    def _fetch_all(self, sql: str) -> list[Row]:
        with self._connect() as connection:
            return connection.execute(sql).fetchall()

    def initialize(self) -> None:
        if not self._is_consistent():
            self._create_database()

    def _create_database(self) -> None:
        with self._connect() as connection:
            for table in self.tables:
                definitions = [
                    f"{column['name']} {column['type']} {' '.join(column['constraints'])}"
                    for column in table["columns"]
                ]
                connection.execute(
                    f"CREATE TABLE IF NOT EXISTS {table['name']} ({', '.join(definitions)});"
                )
            for view in self.views:
                connection.execute(
                    f"CREATE VIEW IF NOT EXISTS {view['name']} AS {view['definition']}"
                )

    def _is_consistent(self) -> bool:
        if not self.database_name.exists():
            return False
        try:
            with self._connect() as connection:
                for relation in [*self.tables, *self.views]:
                    connection.execute(f"SELECT 1 FROM {relation['name']} LIMIT 1;")
        except sqlite3.Error:
            return False
        return True

    def insert_energy_provider(self, energy_type: str, annual_energy: int, start_date: str) -> None:
        """Legt den Versorger an; gibt es ihn schon, werden seine Werte aktualisiert."""
        if self.get_energy_provider(energy_type):
            self.update_energy_provider(energy_type, annual_energy, start_date)
        else:
            self._execute(self.sql["insert_energy_data"], (energy_type, annual_energy, start_date))

    def update_energy_provider(self, energy_type: str, annual_energy: int, start_date: str) -> None:
        self._execute(self.sql["update_energy_data"], (annual_energy, start_date, energy_type))

    def delete_energy_provider(self, energy_type: str) -> None:
        self._execute(self.sql["delete_energy_data_entry"], (energy_type,))

    def get_energy_provider(self, energy_type: str) -> Row | None:
        return self._fetch_one(
            "SELECT * FROM energy_data_all_entries WHERE energy_type = ?;", (energy_type,)
        )

    def get_all_energy_providers(self) -> list[Row]:
        return self._fetch_all(self.sql["query_energy_data"])

    def insert_meter_reading(self, meter_type: str, meter_reading: float) -> None:
        pattern = READING_PATTERNS[meter_type]
        if not isinstance(meter_reading, float):
            raise ValueError(f"{meter_type}-Zählerstand muss ein Float-Wert sein.")
        if not re.match(pattern, str(meter_reading)):
            raise ValueError(f"{meter_type}-Zählerstand entspricht nicht dem Muster {pattern}.")
        self._execute(self.sql[f"insert_{meter_type}_meter"], (meter_reading,))

    def insert_electricity_meter(self, electricity_meter_reading: float) -> None:
        self.insert_meter_reading("electricity", electricity_meter_reading)

    def insert_gas_meter(self, gas_meter_reading: float) -> None:
        self.insert_meter_reading("gas", gas_meter_reading)

    def get_last_entry(self, meter_type: str) -> Row | None:
        return self._fetch_one(self.sql[f"query_{meter_type}_meter_last_entry"])

    def get_last_electricity_meter(self) -> Row | None:
        return self.get_last_entry("electricity")

    def get_last_gas_meter(self) -> Row | None:
        return self.get_last_entry("gas")

    def get_all_entries(self, meter_type: str) -> list[Row]:
        return self._fetch_all(self.sql[f"query_{meter_type}_meter_all_entries"])

    def get_all_electricity_meters(self) -> list[Row]:
        return self.get_all_entries("electricity")

    def get_all_gas_meters(self) -> list[Row]:
        return self.get_all_entries("gas")

    def delete_all_data(self) -> None:
        with self._connect() as connection:
            connection.executescript(self.sql["delete_all_data"])

    def delete_entry(self, meter_type: str, record_id: int) -> None:
        self._execute(self.sql[f"delete_{meter_type}_meter_entry"], (record_id,))

    def delete_electricity_meter(self, record_id: int) -> None:
        self.delete_entry("electricity", record_id)

    def delete_gas_meter(self, record_id: int) -> None:
        self.delete_entry("gas", record_id)
