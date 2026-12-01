"""Fundstellen-Tabellen von Ticket #7: Anlagenpark 2024 und Investitionskosten.

Prueft den verallgemeinerten Tabellenleser aus ``prepare_common`` und die
beiden committeten Rohdaten-CSVs (C-005, A-07, A-08). Keine Wert-Assertions
gegen committete Daten; die committeten Dateien laufen nur durch den Leser.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pytest

from generators.prepare_common import (
    ANLAGENPARK,
    ANLAGENPARK_FIELDS,
    KOSTEN_FIELDS,
    KOSTENSAETZE,
    PrepareError,
    load_anlagenpark,
    load_investitionskosten,
)

ZIP_MAGIC = b"PK\x03\x04"


def _park_rows() -> list[dict[str, Any]]:
    return [
        {
            "kategorie": "Kernkraft",
            "gw": 2.97,
            "quelle": "Testquelle IEA",
            "fundstelle": "Tabelle «Installed capacity»",
            "zitat": "Kernkraft 2.97 GW.",
        },
        {
            "kategorie": "Photovoltaik",
            "gw": 8.2,
            "quelle": "Testquelle BFE",
            "fundstelle": "Photovoltaik Ende 2024",
            "zitat": "8.2 GW installiert.",
        },
    ]


def _cost_rows() -> list[dict[str, Any]]:
    return [
        {
            "szenario": "ohne",
            "kategorie": "Photovoltaik",
            "wert": 1234,
            "von": "",
            "bis": "",
            "anlage": "Photovoltaik",
            "quelle": "Testquelle EP2050+",
            "fundstelle": "Anhang Investitionskosten",
            "preisstand": "2020",
            "annahme": "",
            "anker_wert": "",
            "anker_quelle": "",
        },
        {
            "szenario": "ohne",
            "kategorie": "Speicherwasserkraft",
            "wert": "",
            "von": 1111,
            "bis": 2222,
            "anlage": "Speicher / Pumpspeicher",
            "quelle": "Testquelle EP2050+",
            "fundstelle": "Anhang Investitionskosten",
            "preisstand": "2020",
            "annahme": "Anlagentyp-Mix als Annahme",
            "anker_wert": "",
            "anker_quelle": "",
        },
        {
            "szenario": "mit",
            "kategorie": "Kernkraft",
            "wert": "",
            "von": 5000,
            "bis": 12000,
            "anlage": "AP1000",
            "quelle": "Testquelle ETH/PSI und Axpo",
            "fundstelle": "Bandbreite und Anker",
            "preisstand": "2024 (Bandbreite); 2025 (Anker)",
            "annahme": "",
            "anker_wert": 8780,
            "anker_quelle": "Testquelle Axpo, Seite 53",
        },
    ]


def _write_table(path: Path, fields: tuple[str, ...], rows: list[dict[str, Any]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def test_anlagenpark_row_without_citation_is_rejected(tmp_path: Path) -> None:
    rows = _park_rows()
    rows[1]["fundstelle"] = ""
    path = _write_table(tmp_path / "park.csv", ANLAGENPARK_FIELDS, rows)
    with pytest.raises(PrepareError, match="Fundstelle fehlt"):
        load_anlagenpark(path)


def test_anlagenpark_rows_are_parsed_with_values_and_citations(tmp_path: Path) -> None:
    park = load_anlagenpark(_write_table(tmp_path / "park.csv", ANLAGENPARK_FIELDS, _park_rows()))
    assert park["Kernkraft"].gw == 2.97
    assert park["Photovoltaik"].gw == 8.2
    assert park["Kernkraft"].quelle == "Testquelle IEA"
    assert park["Kernkraft"].citation()["zitat"] == "Kernkraft 2.97 GW."


def test_investitionskosten_row_without_citation_is_rejected(tmp_path: Path) -> None:
    rows = _cost_rows()
    rows[1]["preisstand"] = ""
    path = _write_table(tmp_path / "kosten.csv", KOSTEN_FIELDS, rows)
    with pytest.raises(PrepareError, match="Fundstelle fehlt"):
        load_investitionskosten(path)


def test_investitionskosten_parses_value_and_band_rows(tmp_path: Path) -> None:
    table = load_investitionskosten(
        _write_table(tmp_path / "kosten.csv", KOSTEN_FIELDS, _cost_rows())
    )
    assert table[("ohne", "Photovoltaik")].wert == 1234
    speicher = table[("ohne", "Speicherwasserkraft")]
    assert (speicher.von, speicher.bis) == (1111, 2222)
    assert speicher.annahme == "Anlagentyp-Mix als Annahme"
    kern = table[("mit", "Kernkraft")]
    assert (kern.von, kern.bis) == (5000, 12000)
    assert kern.anker_wert == 8780
    assert kern.preisstand == "2024 (Bandbreite); 2025 (Anker)"


def test_investitionskosten_mixes_value_and_band_is_rejected(tmp_path: Path) -> None:
    rows = _cost_rows()
    rows[0]["von"] = 1000
    path = _write_table(tmp_path / "kosten.csv", KOSTEN_FIELDS, rows)
    with pytest.raises(PrepareError, match="nicht beides"):
        load_investitionskosten(path)


def test_committed_raw_tables_pass_the_citation_reader() -> None:
    park = load_anlagenpark(ANLAGENPARK)
    costs = load_investitionskosten(KOSTENSAETZE)
    assert park
    assert costs
    for row in park.values():
        assert row.quelle and row.fundstelle and row.zitat
    for row in costs.values():
        assert row.quelle and row.fundstelle and row.preisstand


def test_raw_tables_are_small_excerpts() -> None:
    for path in (ANLAGENPARK, KOSTENSAETZE):
        assert path.is_file()
        assert path.suffix == ".csv"
        assert path.stat().st_size < 5_000_000
        assert path.read_bytes()[:4] != ZIP_MAGIC
