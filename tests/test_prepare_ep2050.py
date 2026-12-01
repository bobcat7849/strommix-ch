"""Prepare EP2050+: Mittel-Regel, Mapping, Nettoimport, Extrakt (FR-003, NFR-006)."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from generators.data_format import CATEGORIES, validate_file
from generators.prepare_common import (
    ANLAGENPARK_FIELDS,
    KOSTEN_FIELDS,
    load_anlagenpark,
    load_investitionskosten,
)
from scripts.prepare_ep2050 import (
    EXTRACT,
    FIELDS,
    Hour,
    build_dataset,
    category_values,
    load_extract,
    scenario_capacities,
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
        "kernkraft": 0.0,
        "photovoltaik": [0.01 * hour for hour in range(24)],
        "wind": 0.4,
        "biomasse": 0.5,
        "sonstige": 0.6,
        "summe_verbrauch": [10.0] * 12 + [5.0] * 12,
        "importe": 0.0,
        "exporte": 0.0,
    }


def _park_values() -> dict[str, float]:
    # Lauf + Speicher 10 GW: die Wasser-Summe 20 GW (Tabelle 11) ergibt je
    # Kategorie die doppelte Anlagenpark-Leistung.
    return {
        "Kernkraft": 2.0,
        "Thermisch": 2.0,
        "Laufwasserkraft": 1.0,
        "Speicherwasserkraft": 9.0,
        "Windkraft": 0.05,
        "Photovoltaik": 1.0,
    }


def _write_park(path: Path, values: dict[str, float] | None = None) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ANLAGENPARK_FIELDS))
        writer.writeheader()
        for kategorie, gw in (values or _park_values()).items():
            writer.writerow(
                {
                    "kategorie": kategorie,
                    "gw": gw,
                    "quelle": "Testquelle",
                    "fundstelle": "Testfundstelle",
                    "zitat": "Testzitat",
                }
            )
    return path


def _write_costs(path: Path) -> Path:
    rows: dict[tuple[str, str], dict[str, Any]] = {
        ("ohne", "Kernkraft"): {"wert": 9999},
        ("ohne", "Thermisch"): {"wert": 777},
        ("ohne", "Laufwasserkraft"): {"wert": 3456},
        ("ohne", "Speicherwasserkraft"): {
            "von": 1111,
            "bis": 2222,
            "annahme": "Anlagentyp-Mix als Annahme",
        },
        ("ohne", "Windkraft"): {"wert": 2345},
        ("ohne", "Photovoltaik"): {"wert": 1234},
    }
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(KOSTEN_FIELDS))
        writer.writeheader()
        for (szenario, kategorie), values in rows.items():
            row = {field: "" for field in KOSTEN_FIELDS}
            row.update(
                {
                    "szenario": szenario,
                    "kategorie": kategorie,
                    "anlage": "Testanlage",
                    "quelle": "Testquelle",
                    "fundstelle": "Testfundstelle",
                    "preisstand": "2020",
                }
            )
            row.update({key: str(value) for key, value in values.items()})
            writer.writerow(row)
    return path


def _fixture_payload(tmp_path: Path, season: str = "sommer") -> dict[str, Any]:
    hours = load_extract(_write_extract(tmp_path / "extract.csv", _boundary_days()))
    return build_dataset(
        hours,
        season,
        park=load_anlagenpark(_write_park(tmp_path / "park.csv")),
        costs=load_investitionskosten(_write_costs(tmp_path / "kosten.csv")),
    )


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
    paths = write_datasets(
        extract,
        tmp_path / "data",
        park_path=_write_park(tmp_path / "park.csv"),
        cost_path=_write_costs(tmp_path / "kosten.csv"),
    )
    assert [path.name for path in paths] == ["zero_basis_sommer.json", "zero_basis_winter.json"]
    for path in paths:
        assert validate_file(path) == []
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["meta"]["abrufdatum"] == "2026-11-30"
        assert payload["meta"]["tage"] == 2
        assert payload["stunden"] == list(range(24))


def test_split_follows_constant_capacity_share(tmp_path: Path) -> None:
    payload = _fixture_payload(tmp_path)
    eintrag = payload["bestand_neubau"]["Laufwasserkraft"]
    # Anlagenpark 1.0 GW gegen Szenariokapazität 2.0 GW: halbe-halbe.
    assert eintrag["bestand_gw"] == 1.0
    assert eintrag["neubau_gw"] == 1.0
    series = payload["reihen"]["Laufwasserkraft"]
    share = eintrag["bestand_gw"] / (eintrag["bestand_gw"] + eintrag["neubau_gw"])
    assert eintrag["reihen"]["bestand"] == [round(value * share, 3) for value in series]
    assert eintrag["reihen"]["bestand"] == [1.5] * 24
    assert eintrag["reihen"]["neubau"] == [1.5] * 24
    assert eintrag["reihen"]["neubau"] == [
        round(value - part, 3)
        for value, part in zip(series, eintrag["reihen"]["bestand"], strict=True)
    ]


def test_split_keeps_series_and_energy(tmp_path: Path) -> None:
    payload = _fixture_payload(tmp_path)
    for category in CATEGORIES:
        eintrag = payload["bestand_neubau"][category]
        series = payload["reihen"][category]
        bands = eintrag["reihen"]
        for hour in range(24):
            total = sum(band[hour] for band in bands.values())
            assert total == pytest.approx(series[hour], abs=1e-9), (category, hour)
        assert sum(bands["bestand"]) + sum(bands["neubau"]) == pytest.approx(sum(series), abs=1e-6)


def test_all_bestand_when_park_exceeds_capacity(tmp_path: Path) -> None:
    payload = _fixture_payload(tmp_path)
    thermisch = payload["bestand_neubau"]["Thermisch"]
    # Anlagenpark 2.0 GW ≥ Szenariokapazität 1.3 GW (fossil 0.3 + gekoppelt 1.0).
    assert thermisch["neubau_gw"] == 0.0
    assert thermisch["bestand_gw"] == 1.3
    assert "Alles Bestand" in thermisch["hinweis"]
    assert thermisch["reihen"]["neubau"] == [0.0] * 24
    assert thermisch["reihen"]["bestand"] == payload["reihen"]["Thermisch"]
    assert "Thermisch" not in payload["investitionskosten"]

    park = load_anlagenpark(_write_park(tmp_path / "park.csv"))
    capacities = scenario_capacities(park)
    assert capacities["Thermisch"].gw == 1.3
    assert capacities["Photovoltaik"].gw == 37.5
    assert capacities["Windkraft"].gw == 2.2
    wasser = capacities["Laufwasserkraft"].gw + capacities["Speicherwasserkraft"].gw
    assert wasser == pytest.approx(20.0)
    assert capacities["Laufwasserkraft"].gw == pytest.approx(2.0)
    for capacity in capacities.values():
        assert capacity.fundstellen
        for item in capacity.fundstellen:
            assert item["dokument"]
            assert item["abschnitt"]
            assert item["fundstelle"]
            assert item["zitat"]


def test_costs_block_ohne_scenario_from_fixture_table(tmp_path: Path) -> None:
    payload = _fixture_payload(tmp_path)
    kosten = payload["investitionskosten"]
    assert kosten["Photovoltaik"]["chf_pro_kw"] == {"wert": 1234.0}
    assert kosten["Windkraft"]["chf_pro_kw"] == {"wert": 2345.0}
    assert kosten["Laufwasserkraft"]["chf_pro_kw"] == {"wert": 3456.0}
    speicher = kosten["Speicherwasserkraft"]
    assert speicher["chf_pro_kw"] == {"von": 1111.0, "bis": 2222.0}
    assert speicher["annahme"] == "Anlagentyp-Mix als Annahme"
    assert speicher["preisstand"] == "2020"
    # Kernkraft hat 2050 keine Anlagen und damit keinen Neubau und keine Kosten.
    assert "Kernkraft" not in kosten
    for eintrag in kosten.values():
        assert eintrag["quelle"]
        assert eintrag["fundstelle"]
        assert eintrag["preisstand"]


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
