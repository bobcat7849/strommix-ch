"""Prepare Axpo «Koexistenz»: Fundstellen, Skalierung, Kernkraft, Achsen.

Prüft FR-004/005, A-04 und C-005.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

import pytest

from scripts.prepare_axpo import (
    FIELDS,
    REQUIRED_KEYS,
    TRANSCRIPTION,
    Entry,
    PrepareError,
    build_dataset,
    load_transcription,
    scale_profile,
    write_datasets,
)
from scripts.validate_data import CATEGORIES, validate_file

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CHARTS = ROOT / "assets" / "charts"


def _zero_payload(days: int = 10) -> dict[str, Any]:
    return {
        "meta": {
            "quelle": "Testquelle ZERO Basis",
            "quell_url": "https://example.org/zero",
            "abrufdatum": "2026-11-30",
            "herleitung": "Testherleitung",
            "hinweise": [],
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
            "tage": days,
        },
        "stunden": list(range(24)),
        "reihen": {
            "Kernkraft": [0.0] * 24,
            "Thermisch": [0.5] * 24,
            "Laufwasserkraft": [2.0] * 24,
            "Speicherwasserkraft": [1.0] * 24,
            "Windkraft": [0.3] * 24,
            "Photovoltaik": [round(0.1 * hour, 3) for hour in range(24)],
            "Netzverbrauch": [10.0] * 24,
            "Nettoimport": [0.0] * 24,
        },
    }


def _citation() -> dict[str, str]:
    return {
        "dokument": "Testdokument",
        "abschnitt": "Testabschnitt",
        "fundstelle": "Testseite 1",
        "zitat": "Testzitat",
    }


def _entries(**overrides: float) -> dict[str, Entry]:
    values: dict[str, float] = {
        "importe_winter_twh": 0.5,
        "andere_winter_twh": 0.3,
        "andere_sommer_twh": 0.3,
        "gas_neu_winter_twh": 0.1,
        "gas_neu_sommer_twh": 0.0,
        "wind_winter_twh": 0.2,
        "pv_winter_twh": 0.3,
        "hydro_winter_twh": 1.2,
        "kern_bestand_winter_twh": 0.2,
        "kern_neu_winter_twh": 0.4,
        "hydro_speicher_winter_twh": 0.8,
        "hydro_lauf_winter_twh": 0.4,
        "hydro_speicher_sommer_twh": 0.8,
        "hydro_lauf_jahr_twh": 1.2,
        "anteil_wind_winter": 0.5,
        "anteil_kern_winter": 0.5,
        "anteil_pv_winter": 0.25,
        "total_winter_twh": 3.2,
    }
    values.update(overrides)
    return {
        key: Entry(
            schluessel=key,
            wert=value,
            dokument="Testdokument",
            abschnitt="Testabschnitt",
            fundstelle="Testseite 1",
            zitat="Testzitat",
        )
        for key, value in values.items()
    }


def _write_transcription(path: Path, entries: dict[str, Entry] | None = None) -> Path:
    entries = entries or _entries()
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for entry in entries.values():
            writer.writerow(
                {
                    "schluessel": entry.schluessel,
                    "wert": entry.wert,
                    "dokument": entry.dokument,
                    "abschnitt": entry.abschnitt,
                    "fundstelle": entry.fundstelle,
                    "zitat": entry.zitat,
                }
            )
    return path


def test_scale_profile_hits_the_target_daily_energy() -> None:
    shape = [0.0, 0.0, 1.0, 2.0, 3.0, 2.0, 1.0] + [0.0] * 17
    scaled = scale_profile(shape, 90.0)
    assert sum(scaled) == pytest.approx(90.0, abs=0.02)
    assert max(scaled) == pytest.approx(30.0, abs=0.01)


def test_scale_profile_uses_documented_baseload_when_shape_is_zero() -> None:
    scaled = scale_profile([0.0] * 24, 48.0)
    assert scaled == [2.0] * 24
    assert sum(scaled) == pytest.approx(48.0)


def test_build_dataset_keeps_energy_balance_and_scales_each_category() -> None:
    zero = _zero_payload(days=10)
    entries = _entries()

    winter = build_dataset(zero, entries, "winter")
    winter_sum = sum(
        winter["reihen"][category][hour] for category in CATEGORIES for hour in range(24)
    )
    assert winter_sum + sum(winter["reihen"]["Nettoimport"]) == pytest.approx(
        sum(winter["reihen"]["Netzverbrauch"]), abs=1e-6
    )
    expected_winter = {
        "Kernkraft": 0.6 * 100,
        "Thermisch": 0.4 * 100,
        "Laufwasserkraft": 0.4 * 100,
        "Speicherwasserkraft": 0.8 * 100,
        "Windkraft": 0.2 * 100,
        "Photovoltaik": 0.3 * 100,
    }
    for category, energy in expected_winter.items():
        assert sum(winter["reihen"][category]) == pytest.approx(energy, abs=0.05)

    summer = build_dataset(zero, entries, "sommer")
    expected_summer = {
        "Kernkraft": 0.6 * 100,
        "Thermisch": 0.3 * 100,
        "Laufwasserkraft": 0.8 * 100,
        "Speicherwasserkraft": 0.8 * 100,
        "Windkraft": 0.2 * 100,
        "Photovoltaik": 0.9 * 100,
    }
    for category, energy in expected_summer.items():
        assert sum(summer["reihen"][category]) == pytest.approx(energy, abs=0.05)

    for hour in range(24):
        production = sum(summer["reihen"][category][hour] for category in CATEGORIES)
        assert summer["reihen"]["Nettoimport"][hour] == round(
            summer["reihen"]["Netzverbrauch"][hour] - production, 3
        )


def test_nuclear_is_one_category_with_existing_and_new_blocks() -> None:
    zero = _zero_payload(days=10)
    winter = build_dataset(zero, _entries(), "winter")

    assert "Kernkraft" in winter["reihen"]
    assert "Kernenergie Bestand" not in winter["reihen"]
    assert "Neue Kernenergie" not in winter["reihen"]
    assert sum(winter["reihen"]["Kernkraft"]) == pytest.approx(60.0, abs=0.05)
    assert len(set(winter["reihen"]["Kernkraft"])) == 1  # dokumentierte Grundlast


def test_row_without_citation_is_rejected(tmp_path: Path) -> None:
    entries = _entries()
    broken = entries["wind_winter_twh"]
    entries["wind_winter_twh"] = Entry(
        schluessel=broken.schluessel,
        wert=broken.wert,
        dokument="",
        abschnitt=broken.abschnitt,
        fundstelle=broken.fundstelle,
        zitat=broken.zitat,
    )
    path = _write_transcription(tmp_path / "ohne_fundstelle.csv", entries)
    with pytest.raises(PrepareError, match="Fundstelle fehlt"):
        load_transcription(path)


def test_missing_required_key_is_rejected(tmp_path: Path) -> None:
    entries = _entries()
    del entries["total_winter_twh"]
    path = _write_transcription(tmp_path / "unvollstaendig.csv", entries)
    with pytest.raises(PrepareError, match="unvollstaendig"):
        load_transcription(path)


def test_committed_transcription_cites_every_value_without_value_assertions() -> None:
    entries = load_transcription(TRANSCRIPTION)
    assert set(REQUIRED_KEYS).issubset(entries)
    for entry in entries.values():
        assert entry.dokument
        assert entry.abschnitt
        assert entry.fundstelle
        assert entry.zitat


def test_committed_datasets_pass_the_validator() -> None:
    for name in ("koexistenz_sommer.json", "koexistenz_winter.json"):
        assert (DATA / name).is_file()
        assert validate_file(DATA / name) == []


def test_write_datasets_with_fixtures_produces_valid_files(tmp_path: Path) -> None:
    transcription = _write_transcription(tmp_path / "axpo.csv")
    zero_paths = {}
    for season in ("sommer", "winter"):
        path = tmp_path / f"zero_basis_{season}.json"
        path.write_text(json.dumps(_zero_payload()), encoding="utf-8")
        zero_paths[season] = path

    paths = write_datasets(transcription, zero_paths, tmp_path / "data")
    assert [path.name for path in paths] == ["koexistenz_sommer.json", "koexistenz_winter.json"]
    for path in paths:
        assert validate_file(path) == []
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["meta"]["fundstellen"]
        assert payload["stunden"] == list(range(24))


def test_season_axis_is_identical_across_all_three_diagrams() -> None:
    expected = {
        "sommer": {"heute_sommer", "zero_basis_sommer", "koexistenz_sommer"},
        "winter": {"heute_winter", "zero_basis_winter", "koexistenz_winter"},
    }
    for season, stems in expected.items():
        charts = {path.stem for path in CHARTS.glob(f"*_{season}.svg")}
        assert charts == stems
        maxima: set[str] = set()
        for stem in stems:
            match = re.search(
                r'data-y-max="(\d+)"', (CHARTS / f"{stem}.svg").read_text(encoding="utf-8")
            )
            assert match is not None, stem
            maxima.add(match.group(1))
        assert len(maxima) == 1, (season, maxima)
