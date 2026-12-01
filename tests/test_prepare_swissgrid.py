"""Prepare-Skript «heute»: Mapping, Nettoimport, Rundung, Validator, Achsen.

Alle Logik-Tests laufen mit synthetischen Fixtures in ``tmp_path``. Die
committeten Daten werden nur ueber das Validator-Urteil und ueber die
Achsen-Invariante des Generators geprueft, nie Wert fuer Wert.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from generators import svg_charts
from generators.data_format import CATEGORIES, load, validate_file
from generators.prepare_common import BESTAND_HINWEIS
from scripts import make_charts, validate_data
from scripts.prepare_swissgrid import (
    EC_SERIES,
    NETTOIMPORT_HINWEIS,
    PUMP_HINWEIS,
    PV_HINWEIS,
    prepare_day,
    split_pumped_storage,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
DAY = date(2024, 8, 20)
NS = "{http://www.w3.org/2000/svg}"

CONSTANT_MW = {
    "nuclear": 3000.0,
    "hydro_run_of_river": 2500.0,
    "hydro_water_reservoir": 1500.0,
    "hydro_pumped_storage": 500.0,
    "others": 400.0,
    "wind_onshore": 100.0,
    "solar": 0.0,
}


def _write_swissgrid(
    path: Path,
    *,
    verbrauch: list[float],
    import_mw: list[float],
    export_mw: list[float],
) -> None:
    lines = ["Zeitstempel;Verbrauch_kWh;Import_kWh;Export_kWh"]
    start = datetime(DAY.year, DAY.month, DAY.day)
    for hour in range(24):
        for quarter in range(4):
            end = start + timedelta(hours=hour, minutes=15 * (quarter + 1))
            lines.append(
                ";".join(
                    [
                        end.strftime("%d.%m.%Y %H:%M"),
                        f"{verbrauch[hour] * 250:g}",
                        f"{import_mw[hour] * 250:g}",
                        f"{export_mw[hour] * 250:g}",
                    ]
                )
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_energy_charts(path: Path, values: dict[str, list[float]]) -> None:
    rows = []
    start = datetime(DAY.year, DAY.month, DAY.day)
    for hour in range(24):
        rows.append(
            {
                "timestamp": (start + timedelta(hours=hour)).isoformat(),
                "values": {series: values[series][hour] for series in EC_SERIES},
            }
        )
    path.write_text(json.dumps({"data": rows}, ensure_ascii=False), encoding="utf-8")


def _write_inputs(
    tmp_path: Path,
    *,
    verbrauch: list[float] | None = None,
    import_mw: list[float] | None = None,
    export_mw: list[float] | None = None,
    ec_values: dict[str, list[float]] | None = None,
) -> tuple[Path, Path]:
    swissgrid = tmp_path / "swissgrid.csv"
    energy_charts = tmp_path / "energy_charts.json"
    _write_swissgrid(
        swissgrid,
        verbrauch=verbrauch or [5000.0] * 24,
        import_mw=import_mw or [1000.0] * 24,
        export_mw=export_mw or [2000.0] * 24,
    )
    values = ec_values or {series: [value] * 24 for series, value in CONSTANT_MW.items()}
    _write_energy_charts(energy_charts, values)
    return swissgrid, energy_charts


def _prepare(
    swissgrid: Path,
    energy_charts: Path,
) -> dict[str, Any]:
    return prepare_day(
        swissgrid,
        energy_charts,
        referenztag=DAY,
        quelle="Testquelle",
        quell_url="https://example.org/daten",
        abrufdatum="2026-11-30",
        herleitung="Testherleitung",
        hinweise=[PV_HINWEIS, NETTOIMPORT_HINWEIS, PUMP_HINWEIS, BESTAND_HINWEIS],
    )


def test_output_has_24_hours_and_24_values_per_series(tmp_path: Path) -> None:
    payload = _prepare(*_write_inputs(tmp_path))
    assert payload["stunden"] == list(range(24))
    for name in (*CATEGORIES, "Netzverbrauch", "Nettoimport"):
        assert len(payload["reihen"][name]) == 24
    assert payload["meta"]["kategorien"] == list(CATEGORIES)
    assert payload["meta"]["einheit"] == "GW"


def test_categories_mapping_from_energy_charts(tmp_path: Path) -> None:
    payload = _prepare(*_write_inputs(tmp_path))
    assert payload["reihen"]["Kernkraft"] == [3.0] * 24
    assert payload["reihen"]["Thermisch"] == [0.4] * 24
    assert payload["reihen"]["Laufwasserkraft"] == [2.5] * 24
    assert payload["reihen"]["Windkraft"] == [0.1] * 24
    # Speicherwasserkraft = Speicherbecken + Turbinieren des Pumpspeichers.
    assert payload["reihen"]["Speicherwasserkraft"] == [2.0] * 24


def test_pumped_storage_split_and_netzverbrauch_mapping(tmp_path: Path) -> None:
    assert split_pumped_storage(0.4) == (0.4, 0.0)
    assert split_pumped_storage(-0.4) == (0.0, 0.4)

    payload = _prepare(*_write_inputs(tmp_path))
    # Der Swissgrid-Netzverbrauch enthaelt den Pumpstrom nach Glossar bereits.
    assert payload["reihen"]["Netzverbrauch"] == [5.0] * 24
    assert any(
        "Pumpstrom" in hint and "Netzverbrauch" in hint for hint in payload["meta"]["hinweise"]
    )


def test_nettoimport_is_import_minus_export_with_signs(tmp_path: Path) -> None:
    import_mw = [1000.0] * 12 + [3000.0] * 12
    export_mw = [2000.0] * 12 + [1000.0] * 12
    payload = _prepare(*_write_inputs(tmp_path, import_mw=import_mw, export_mw=export_mw))
    assert payload["reihen"]["Nettoimport"] == [-1.0] * 12 + [2.0] * 12


def test_values_are_rounded_to_one_megawatt(tmp_path: Path) -> None:
    values = {series: [value] * 24 for series, value in CONSTANT_MW.items()}
    values["solar"] = [0.0] * 12 + [1234.0] + [0.0] * 11
    values["nuclear"] = [1000.6] * 24
    payload = _prepare(*_write_inputs(tmp_path, ec_values=values))
    assert payload["reihen"]["Photovoltaik"][12] == 1.234
    assert payload["reihen"]["Kernkraft"][0] == 1.001
    for name in (*CATEGORIES, "Netzverbrauch", "Nettoimport"):
        for value in payload["reihen"][name]:
            assert value * 1000 == pytest.approx(round(value * 1000))


def test_pv_hint_lands_in_meta_hinweise(tmp_path: Path) -> None:
    payload = _prepare(*_write_inputs(tmp_path))
    assert any(
        "Photovoltaik" in hint and "Erwartungswert" in hint for hint in payload["meta"]["hinweise"]
    )


@pytest.mark.parametrize("season", ["sommer", "winter"])
def test_committed_data_passes_validator(season: str) -> None:
    path = DATA / f"heute_{season}.json"
    assert validate_file(path) == []
    assert validate_data.main([str(path)]) == 0


@pytest.mark.parametrize("season", ["sommer", "winter"])
def test_committed_raw_excerpts_exist(season: str) -> None:
    assert (RAW / f"swissgrid_heute_{season}.csv").is_file()
    assert (RAW / f"energy_charts_heute_{season}.json").is_file()


def test_heute_season_axis_is_consistent(tmp_path: Path) -> None:
    # make_charts regeneriert immer alle Datendateien; damit gilt je Jahreszeit
    # ein gemeinsames y-Maximum ueber alle Diagramme (FR-005).
    assert make_charts.main(out_dir=tmp_path) == 0

    for season in ("sommer", "winter"):
        paths = sorted(DATA.glob(f"*_{season}.json"))
        assert paths
        expected = f"{svg_charts.season_y_max(load(path) for path in paths):g}"

        axes: set[str | None] = set()
        for path in paths:
            regenerated = ET.parse(tmp_path / f"{path.stem}.svg").getroot()
            committed = ET.parse(ROOT / "assets" / "charts" / f"{path.stem}.svg").getroot()
            assert regenerated.tag == NS + "svg"
            assert regenerated.get("data-y-max") == expected
            assert committed.get("data-y-max") == expected
            axes.add(regenerated.get("data-y-max"))

        assert axes == {expected}


def test_heute_payload_carries_the_bestand_hinweis(tmp_path: Path) -> None:
    payload = _prepare(*_write_inputs(tmp_path))
    assert BESTAND_HINWEIS in payload["meta"]["hinweise"]
    assert "Bestand (Anlagenpark 2024)" in BESTAND_HINWEIS
    assert "2050" in BESTAND_HINWEIS
