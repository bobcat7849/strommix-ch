"""Prepare EP2050+: Mittel-Regel, Mapping, Nettoimport, Extrakt (FR-003, NFR-006)."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from generators.data_format import CATEGORIES, validate_file
from scripts.prepare_ep2050 import (
    EXTRACT,
    FIELDS,
    Hour,
    category_values,
    load_extract,
    season_of,
    typical_day,
    write_datasets,
)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATA = ROOT / "data"
ZIP_MAGIC = b"PK\x03\x04"


def _day(laufwasser: float) -> dict[str, Any]:
    return {
        "laufwasserkraft": laufwasser,
        "speicherkraftwerke": 0.2,
        "pumpspeicher": 0.3,
        "kernkraft": 0.5,
        "photovoltaik": [0.01 * hour for hour in range(24)],
        "wind": 0.4,
        "biomasse": 0.5,
        "sonstige": 0.6,
        "summe_verbrauch": [10.0] * 12 + [5.0] * 12,
        "importe": 0.0,
        "exporte": 0.0,
    }


def _write_extract(path: Path, days: dict[date, dict[str, Any]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        for tag, values in days.items():
            for hour in range(24):
                row: dict[str, Any] = {"datum": tag.isoformat(), "stunde": hour}
                for field in FIELDS:
                    if field in ("datum", "stunde"):
                        continue
                    raw = values[field]
                    row[field] = raw[hour] if isinstance(raw, list) else raw
                writer.writerow([row[field] for field in FIELDS])
    return path


def _boundary_days() -> dict[date, dict[str, Any]]:
    # 31.3./1.4. und 30.9./1.10. liegen je auf einer Seite des Fensters.
    return {
        date(2050, 3, 31): _day(1.0),
        date(2050, 4, 1): _day(2.0),
        date(2050, 9, 30): _day(4.0),
        date(2050, 10, 1): _day(8.0),
    }


def test_season_boundaries() -> None:
    assert season_of(date(2050, 3, 31)) == "winter"
    assert season_of(date(2050, 4, 1)) == "sommer"
    assert season_of(date(2050, 9, 30)) == "sommer"
    assert season_of(date(2050, 10, 1)) == "winter"


def test_hourly_mean_uses_exactly_the_season_window(tmp_path: Path) -> None:
    hours = load_extract(_write_extract(tmp_path / "extract.csv", _boundary_days()))

    sommer = typical_day(hours, "sommer")["reihen"]
    winter = typical_day(hours, "winter")["reihen"]

    # Sommer mittelt 1.4. (2 GW) und 30.9. (4 GW); Winter 31.3. (1) und 1.10. (8).
    assert sommer["Laufwasserkraft"] == [3.0] * 24
    assert winter["Laufwasserkraft"] == [4.5] * 24
    assert sommer["Photovoltaik"] == [round(0.01 * hour, 3) for hour in range(24)]
    assert winter["Photovoltaik"] == [round(0.01 * hour, 3) for hour in range(24)]


def test_nettoimport_is_demand_minus_production(tmp_path: Path) -> None:
    hours = load_extract(_write_extract(tmp_path / "extract.csv", _boundary_days()))
    reihen = typical_day(hours, "sommer")["reihen"]

    for hour in range(24):
        production = sum(reihen[category][hour] for category in CATEGORIES)
        assert reihen["Nettoimport"][hour] == round(reihen["Netzverbrauch"][hour] - production, 3)
    assert min(reihen["Nettoimport"]) < 0 < max(reihen["Nettoimport"])


def test_category_mapping_merges_thermal_and_storage() -> None:
    row = Hour(
        tag=date(2050, 1, 1),
        stunde=0,
        werte={
            "laufwasserkraft": 1.0,
            "speicherkraftwerke": 2.0,
            "pumpspeicher": 3.0,
            "kernkraft": 4.0,
            "photovoltaik": 5.0,
            "wind": 6.0,
            "biomasse": 7.0,
            "sonstige": 8.0,
            "summe_verbrauch": 30.0,
            "importe": 9.0,
            "exporte": 2.0,
        },
    )
    assert category_values(row) == {
        "Kernkraft": 4.0,
        "Thermisch": 15.0,
        "Laufwasserkraft": 1.0,
        "Speicherwasserkraft": 5.0,
        "Windkraft": 6.0,
        "Photovoltaik": 5.0,
    }


def test_pumping_is_inside_netzverbrauch() -> None:
    base = {
        "laufwasserkraft": 1.0,
        "speicherkraftwerke": 2.0,
        "pumpspeicher": 3.0,
        "kernkraft": 4.0,
        "photovoltaik": 5.0,
        "wind": 6.0,
        "biomasse": 7.0,
        "sonstige": 8.0,
        "importe": 0.0,
        "exporte": 0.0,
    }

    def day(verbrauch: float) -> list[Hour]:
        return [
            Hour(
                tag=date(2050, 1, 1),
                stunde=hour,
                werte={**base, "summe_verbrauch": verbrauch},
            )
            for hour in range(24)
        ]

    without_pump = typical_day(day(30.0), "winter")["reihen"]
    with_pump = typical_day(day(32.0), "winter")["reihen"]

    assert with_pump["Speicherwasserkraft"] == without_pump["Speicherwasserkraft"]
    assert with_pump["Netzverbrauch"][0] - without_pump["Netzverbrauch"][0] == pytest.approx(2.0)


def test_day_energy_is_the_mean_of_daily_energy(tmp_path: Path) -> None:
    hours = load_extract(_write_extract(tmp_path / "extract.csv", _boundary_days()))
    reihen = typical_day(hours, "sommer")["reihen"]

    daily = [2.0 * 24, 4.0 * 24]  # Laufwasserkraft an 1.4. und 30.9.
    assert sum(reihen["Laufwasserkraft"]) == pytest.approx(sum(daily) / len(daily))
    demand_daily = [10.0 * 12 + 5.0 * 12] * 2
    assert sum(reihen["Netzverbrauch"]) == pytest.approx(sum(demand_daily) / len(demand_daily))


def test_written_datasets_pass_the_validator(tmp_path: Path) -> None:
    extract = _write_extract(tmp_path / "extract.csv", _boundary_days())
    paths = write_datasets(extract, tmp_path / "data")
    assert [path.name for path in paths] == ["zero_basis_sommer.json", "zero_basis_winter.json"]
    for path in paths:
        assert validate_file(path) == []
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["meta"]["abrufdatum"] == "2026-11-30"
        assert payload["meta"]["tage"] == 2
        assert payload["stunden"] == list(range(24))


def test_committed_datasets_pass_the_validator() -> None:
    for name in ("zero_basis_sommer.json", "zero_basis_winter.json"):
        path = DATA / name
        assert path.is_file()
        assert validate_file(path) == []


def test_raw_directory_holds_an_extract_not_the_zip() -> None:
    assert EXTRACT.is_file()
    assert EXTRACT.suffix == ".csv"
    assert EXTRACT.stat().st_size < 5_000_000
    for path in RAW.iterdir():
        if not path.is_file():
            continue
        assert path.suffix != ".zip"
        assert path.stat().st_size < 5_000_000
        with path.open("rb") as handle:
            assert handle.read(4) != ZIP_MAGIC
