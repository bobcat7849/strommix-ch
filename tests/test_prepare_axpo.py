"""Prepare Axpo «Koexistenz»: Fundstellen, Skalierung, Kernkraft.

Prüft FR-004/005, A-04 und C-005.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import pytest

from generators.data_format import CATEGORIES, validate_file
from generators.prepare_common import (
    ANLAGENPARK_FIELDS,
    BESTAND_HINWEIS,
    KOSTEN_FIELDS,
    load_anlagenpark,
    load_investitionskosten,
)
from scripts.prepare_axpo import (
    ERSATZBAU_GW,
    FIELDS,
    NEUBAU_KERN_GW,
    REQUIRED_KEYS,
    TRANSCRIPTION,
    Entry,
    PrepareError,
    build_dataset,
    load_transcription,
    scale_profile,
    write_datasets,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def _zero_payload(days: int = 10) -> dict[str, Any]:
    return {
        "meta": {
            "quelle": "Testquelle ZERO Basis",
            "quell_url": "https://example.org/zero",
            "abrufdatum": "2026-11-30",
            "herleitung": "Testherleitung",
            "hinweise": [BESTAND_HINWEIS],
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
        "kern_bestand_lzb_winter_twh": 0.2,
        "kern_neu_winter_twh": 0.4,
        "hydro_speicher_winter_twh": 0.8,
        "hydro_lauf_winter_twh": 0.4,
        "hydro_speicher_sommer_twh": 0.8,
        "hydro_lauf_jahr_twh": 1.2,
        "anteil_wind_winter": 0.5,
        "anteil_kern_winter": 0.5,
        "anteil_pv_winter": 0.25,
        "total_winter_twh": 3.0,
        "zubau_wind_gw": 0.5,
        "zubau_pv_gw": 1.0,
        "zubau_gas_gw": 0.2,
        "zubau_kern_gw": 0.3,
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


def _park_values() -> dict[str, float]:
    return {
        "Kernkraft": 2.0,
        "Thermisch": 0.5,
        "Laufwasserkraft": 1.0,
        "Speicherwasserkraft": 2.0,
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
        ("mit", "Kernkraft"): {
            "von": 5000,
            "bis": 12000,
            "annahme": "",
            "anker_wert": 8780,
            "anker_quelle": "Testquelle Axpo",
            "preisstand": "2024 (Bandbreite); 2025 (Anker)",
        },
        ("mit", "Photovoltaik"): {
            "von": 800,
            "bis": 4420,
            "annahme": "Anlagentyp-Mix (Dach, Alpin, Freifläche) als Annahme",
        },
        ("mit", "Windkraft"): {"wert": 2327},
        ("mit", "Thermisch"): {"wert": 1578},
        # Wasserkraft hat in Koexistenz keinen Zubau; die EP2050+-Saetze stehen
        # als Fallback in der Tabelle (A-08), werden aber nicht ausgegeben.
        ("mit", "Laufwasserkraft"): {"wert": 5694, "preisstand": "2020"},
        ("mit", "Speicherwasserkraft"): {
            "von": 1616,
            "bis": 6338,
            "annahme": "EP2050+-Satz als Fallback (A-08)",
            "preisstand": "2020",
        },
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
                    "preisstand": "2025",
                }
            )
            row.update({key: str(value) for key, value in values.items()})
            writer.writerow(row)
    return path


def _park(tmp_path: Path) -> dict[str, Any]:
    return load_anlagenpark(_write_park(tmp_path / "park.csv"))


def _costs(tmp_path: Path) -> dict[tuple[str, str], Any]:
    return load_investitionskosten(_write_costs(tmp_path / "kosten.csv"))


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


def test_build_dataset_keeps_energy_balance_and_scales_each_category(tmp_path: Path) -> None:
    zero = _zero_payload(days=10)
    entries = _entries()
    park = _park(tmp_path)
    costs = _costs(tmp_path)

    winter = build_dataset(zero, entries, "winter", park=park, costs=costs)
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

    summer = build_dataset(zero, entries, "sommer", park=park, costs=costs)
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


def test_nuclear_is_one_category_with_existing_and_new_blocks(tmp_path: Path) -> None:
    zero = _zero_payload(days=10)
    winter = build_dataset(zero, _entries(), "winter", park=_park(tmp_path), costs=_costs(tmp_path))

    assert "Kernkraft" in winter["reihen"]
    assert "Kernenergie Bestand" not in winter["reihen"]
    assert "Neue Kernenergie" not in winter["reihen"]
    assert sum(winter["reihen"]["Kernkraft"]) == pytest.approx(60.0, abs=0.05)
    assert len(set(winter["reihen"]["Kernkraft"])) == 1  # dokumentierte Grundlast


def test_published_bar_total_is_checked_without_the_lzb_addition(tmp_path: Path) -> None:
    # Mit LZB 0.5 TWh ist die inklusive Summe 3.5 TWh; die gedruckte Saeule
    # (3.0 TWh) gilt nur ohne den LZB-Zusatz. Genau diese Aussage prueft der Test.
    zero = _zero_payload(days=10)
    park = _park(tmp_path)
    costs = _costs(tmp_path)
    exclusive = _entries(kern_bestand_lzb_winter_twh=0.5, total_winter_twh=3.0)
    build_dataset(zero, exclusive, "winter", park=park, costs=costs)  # neue Pruefung besteht

    inclusive = _entries(kern_bestand_lzb_winter_twh=0.5, total_winter_twh=3.5)
    with pytest.raises(PrepareError, match="Winterbilanz ohne LZB"):
        build_dataset(zero, inclusive, "winter", park=park, costs=costs)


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

    paths = write_datasets(
        transcription,
        zero_paths,
        tmp_path / "data",
        park_path=_write_park(tmp_path / "park.csv"),
        cost_path=_write_costs(tmp_path / "kosten.csv"),
    )
    assert [path.name for path in paths] == ["koexistenz_sommer.json", "koexistenz_winter.json"]
    for path in paths:
        assert validate_file(path) == []
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["meta"]["fundstellen"]
        assert payload["stunden"] == list(range(24))


def _anchor_entries() -> dict[str, Entry]:
    # Winter 9 TWh LZB + 9 TWh neu = 18 TWh; Gesamtsaeule ohne LZB 11.6 TWh.
    return _entries(
        kern_bestand_lzb_winter_twh=9.0,
        kern_neu_winter_twh=9.0,
        total_winter_twh=11.6,
        anteil_kern_winter=0.55,
        zubau_kern_gw=2.2,
    )


def test_nuclear_three_bands_constant_and_winter_anchor(tmp_path: Path) -> None:
    park = _park(tmp_path)
    costs = _costs(tmp_path)
    entries = _anchor_entries()

    winter = build_dataset(_zero_payload(days=182), entries, "winter", park=park, costs=costs)
    kern = winter["bestand_neubau"]["Kernkraft"]
    assert kern["reihen"]["ersatzbau"] == [ERSATZBAU_GW] * 24 == [0.69] * 24
    assert kern["reihen"]["neubau"] == [NEUBAU_KERN_GW] * 24 == [1.37] * 24
    assert winter["reihen"]["Kernkraft"] == [4.121] * 24
    assert kern["reihen"]["bestand"] == [2.061] * 24
    assert kern["bestand_gw"] == 2.061
    assert kern["ersatzbau_gw"] == ERSATZBAU_GW
    assert kern["neubau_gw"] == NEUBAU_KERN_GW

    def twh(band: list[float]) -> float:
        return sum(band) * 182 / 1000

    assert twh(kern["reihen"]["bestand"]) == pytest.approx(9.0, abs=0.05)
    assert twh(kern["reihen"]["ersatzbau"]) == pytest.approx(3.0, abs=0.05)
    assert twh(kern["reihen"]["neubau"]) == pytest.approx(6.0, abs=0.05)
    assert sum(twh(band) for band in kern["reihen"].values()) == pytest.approx(18.0, abs=0.05)
    # Konsistenz-Anker: Beznau rund 6 TWh pro Jahr (ETH/PSI).
    assert ERSATZBAU_GW * 8760 / 1000 == pytest.approx(6.0, abs=0.1)

    sommer = build_dataset(_zero_payload(days=183), entries, "sommer", park=park, costs=costs)
    assert sommer["reihen"]["Kernkraft"] == [3.353] * 24
    sommer_kern = sommer["bestand_neubau"]["Kernkraft"]
    assert sommer_kern["reihen"]["bestand"] == [1.293] * 24
    assert sommer_kern["reihen"]["ersatzbau"] == [0.69] * 24
    assert sommer_kern["reihen"]["neubau"] == [1.37] * 24


def test_nuclear_bestand_below_replacement_floor_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(PrepareError, match="Ersatzbau plus Neubau"):
        build_dataset(
            _zero_payload(days=182),
            _entries(),
            "winter",
            park=_park(tmp_path),
            costs=_costs(tmp_path),
        )


def test_other_categories_share_rule_or_all_bestand(tmp_path: Path) -> None:
    park = _park(tmp_path)
    payload = build_dataset(
        _zero_payload(days=10), _entries(), "winter", park=park, costs=_costs(tmp_path)
    )

    wind = payload["bestand_neubau"]["Windkraft"]
    assert wind["bestand_gw"] == 0.05
    assert wind["neubau_gw"] == 0.5
    series = payload["reihen"]["Windkraft"]
    share = wind["bestand_gw"] / (wind["bestand_gw"] + wind["neubau_gw"])
    assert wind["reihen"]["bestand"] == [round(value * share, 3) for value in series]
    assert wind["reihen"]["neubau"] == [
        round(value - part, 3)
        for value, part in zip(series, wind["reihen"]["bestand"], strict=True)
    ]

    lauf = payload["bestand_neubau"]["Laufwasserkraft"]
    assert lauf["neubau_gw"] == 0.0
    assert lauf["reihen"]["bestand"] == payload["reihen"]["Laufwasserkraft"]
    assert lauf["reihen"]["neubau"] == [0.0] * 24
    assert "Alles Bestand" in lauf["hinweis"]

    for category in CATEGORIES:
        eintrag = payload["bestand_neubau"][category]
        for hour in range(24):
            total = sum(band[hour] for band in eintrag["reihen"].values())
            assert total == pytest.approx(payload["reihen"][category][hour], abs=1e-9)


def test_costs_block_mit_scenario_from_fixture_table(tmp_path: Path) -> None:
    payload = build_dataset(
        _zero_payload(days=10), _entries(), "winter", park=_park(tmp_path), costs=_costs(tmp_path)
    )
    kosten = payload["investitionskosten"]

    kern = kosten["Kernkraft"]
    assert kern["chf_pro_kw"] == {"von": 5000.0, "bis": 12000.0}
    assert kern["anker"] == {"wert": 8780.0, "quelle": "Testquelle Axpo"}
    assert kern["preisstand"] == "2024 (Bandbreite); 2025 (Anker)"

    pv = kosten["Photovoltaik"]
    assert pv["chf_pro_kw"] == {"von": 800.0, "bis": 4420.0}
    assert "annahme" in pv
    assert kosten["Windkraft"]["chf_pro_kw"] == {"wert": 2327.0}
    assert kosten["Thermisch"]["chf_pro_kw"] == {"wert": 1578.0}
    assert kosten["Thermisch"]["preisstand"] == "2025"
    assert set(kosten) == {"Kernkraft", "Thermisch", "Windkraft", "Photovoltaik"}

    # Wasserkraft hat keinen Zubau und damit keinen Kostenblock; der
    # EP2050+-Fallback steht in der Tabelle (A-08).
    assert "Laufwasserkraft" not in kosten
    assert "Speicherwasserkraft" not in kosten
    table = load_investitionskosten(_write_costs(tmp_path / "kosten.csv"))
    fallback = table[("mit", "Speicherwasserkraft")]
    assert (fallback.von, fallback.bis) == (1616.0, 6338.0)
    assert fallback.preisstand == "2020"

    for eintrag in kosten.values():
        assert eintrag["quelle"]
        assert eintrag["fundstelle"]
        assert eintrag["preisstand"]
