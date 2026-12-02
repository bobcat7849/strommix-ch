"""FR-014/FR-015/FR-016-Oracle: leitet die Werte der Vergleichstabelle aus data/*.json ab."""

from __future__ import annotations

import json
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

MINUS = "\u2212"
EN_DASH = "\u2013"
DASH = "\u2014"

SCENARIOS: dict[str, tuple[str, str]] = {
    "heute": ("Heute", "heute"),
    "ohne": ("2050 ohne neue Kernkraftwerke", "zero_basis"),
    "mit": ("2050 mit neuen Kernkraftwerken", "koexistenz"),
}

SEASON_ROWS: dict[str, str] = {
    "netzverbrauch": "Netzverbrauch-Spitze (GW)",
    "kernkraft": "Kernkraft-Spitze (GW)",
    "photovoltaik": "Photovoltaik-Spitze (GW)",
    "wasserkraft": "Wasserkraft (Lauf- + Speicherwasserkraft, GWh/Tag)",
    "windkraft": "Windkraft (GWh/Tag)",
    "thermisch": "Thermisch (GWh/Tag)",
    "nettoimport": "Nettoimport (GWh/Tag, Spanne in GW)",
}

COST_ROWS = (
    "Kernkraft",
    "Thermisch",
    "Laufwasserkraft",
    "Speicherwasserkraft",
    "Windkraft",
    "Photovoltaik",
)

TOTAL_ROW = "Total Neubauten (Mrd. CHF)"

GENERATION_ROWS = COST_ROWS

CRITERIA_HEADER = "Kriterien"

CRITERIA_ROWS: dict[str, str] = {
    "importspitze": "Importspitze (GW)",
    "importstunden": "Importstunden (h/Tag)",
    "eigenproduktion": "Eigenproduktion (GWh/Tag)",
    "kernkraft_anteil": "Kernkraft-Anteil (%)",
}

CAPACITY_ROW = "Neubau-Kapazität (GW)"


def _load(data_dir: Path, name: str) -> dict[str, Any]:
    data = json.loads((data_dir / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return cast(dict[str, Any], data)


def _decimal(value: float | int | Decimal) -> Decimal:
    return Decimal(str(value))


def _format_integer(value: Decimal) -> str:
    return f"{value:,}".replace(",", "'").replace("-", MINUS)


def _format_whole(value: Decimal) -> str:
    rounded = value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    if rounded == 0:
        return "0"
    return _format_integer(rounded)


def format_peak(value: float | int | Decimal) -> str:
    """Spitze in GW: eine Nachkommastelle, kaufmännisch gerundet."""
    rounded = _decimal(value).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    if rounded == 0:
        rounded = Decimal(0)
    return f"{rounded:.1f}".replace("-", MINUS).replace(".", ",")


def format_energy(values: list[float] | tuple[float, ...]) -> str:
    """Tagessumme in GWh: ganze Zahl, kaufmännisch gerundet, unter 0,5 → 0."""
    total = sum((_decimal(value) for value in values), Decimal(0))
    return _format_whole(total)


def format_percent(value: float | int | Decimal) -> str:
    """Anteil in Prozent: ganze Zahl, kaufmännisch gerundet."""
    return _format_whole(_decimal(value))


def format_span(values: list[float] | tuple[float, ...]) -> str:
    """Spanne der Stundenwerte in GW mit «bis»."""
    return f"{format_peak(min(values))} bis {format_peak(max(values))} GW"


def format_chf(value: float | int) -> str:
    rounded = _decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return _format_integer(rounded)


def _cost_range(entry: dict[str, Any]) -> str:
    chf = entry["chf_pro_kw"]
    if "wert" in chf:
        return format_chf(chf["wert"])
    von = format_chf(chf["von"])
    bis = format_chf(chf["bis"])
    return f"{von}{EN_DASH}{bis}"


def format_cost_entry(entry: dict[str, Any]) -> str:
    text = _cost_range(entry)
    if "anker" in entry:
        text += f" (Anker {format_chf(entry['anker']['wert'])})"
    return text


def cost_parts(entry: dict[str, Any]) -> tuple[str, ...]:
    """Die reformatierten Zahlen der Zelle, je einzeln gegen die Kostenzeile prüfbar."""
    parts = [_cost_range(entry)]
    if "anker" in entry:
        parts.append(format_chf(entry["anker"]["wert"]))
    return tuple(parts)


def _series(rows: dict[str, Any], name: str) -> list[float]:
    values = rows[name]
    assert isinstance(values, list)
    return [float(value) for value in values]


def _wasserkraft(rows: dict[str, Any]) -> list[float]:
    lauf = _series(rows, "Laufwasserkraft")
    speicher = _series(rows, "Speicherwasserkraft")
    return [
        lauf_wert + speicher_wert for lauf_wert, speicher_wert in zip(lauf, speicher, strict=True)
    ]


def season_cells(data_dir: Path, season: str) -> dict[str, dict[str, str]]:
    """Sollzellen der Saison-Tabelle: Szenario → Zeilenlabel → formatierter Wert."""
    result: dict[str, dict[str, str]] = {}
    for key, (_, prefix) in SCENARIOS.items():
        data = _load(data_dir, f"{prefix}_{season}.json")
        rows = data["reihen"]
        nettoimport = _series(rows, "Nettoimport")
        values = {
            "netzverbrauch": format_peak(max(_series(rows, "Netzverbrauch"))),
            "kernkraft": format_peak(max(_series(rows, "Kernkraft"))),
            "photovoltaik": format_peak(max(_series(rows, "Photovoltaik"))),
            "wasserkraft": format_energy(_wasserkraft(rows)),
            "windkraft": format_energy(_series(rows, "Windkraft")),
            "thermisch": format_energy(_series(rows, "Thermisch")),
            "nettoimport": f"{format_energy(nettoimport)} ({format_span(nettoimport)})",
        }
        result[key] = {label: values[row] for row, label in SEASON_ROWS.items()}
    return result


def criteria_rows(data_dir: Path, season: str) -> dict[str, dict[str, str]]:
    """FR-016: Sollzellen der Kriterien-Zeilen, Szenario → Label → Wert."""
    result: dict[str, dict[str, str]] = {}
    for key, (_, prefix) in SCENARIOS.items():
        data = _load(data_dir, f"{prefix}_{season}.json")
        rows = data["reihen"]
        nettoimport = _series(rows, "Nettoimport")
        erzeugung = [value for category in GENERATION_ROWS for value in _series(rows, category)]
        eigenproduktion = sum((_decimal(value) for value in erzeugung), Decimal(0))
        kernkraft = sum((_decimal(value) for value in _series(rows, "Kernkraft")), Decimal(0))
        anteil = (
            format_percent(kernkraft / eigenproduktion * 100)
            if eigenproduktion
            else format_percent(0)
        )
        values = {
            "importstunden": str(sum(1 for value in nettoimport if value > 0)),
            "eigenproduktion": format_energy(erzeugung),
            "kernkraft_anteil": anteil,
        }
        if season == "winter":
            values["importspitze"] = format_peak(max(nettoimport))
        result[key] = {label: values[row] for row, label in CRITERIA_ROWS.items() if row in values}
    return result


def investitionskosten(data_dir: Path, scenario: str, season: str) -> dict[str, Any]:
    _, prefix = SCENARIOS[scenario]
    block = _load(data_dir, f"{prefix}_{season}.json").get("investitionskosten") or {}
    assert isinstance(block, dict)
    return cast(dict[str, Any], block)


def cost_cells(data_dir: Path) -> dict[str, dict[str, str]]:
    """Sollzellen der Kostentabelle: Kategorie → Szenario → formatierter Wert."""
    result: dict[str, dict[str, str]] = {}
    for category in COST_ROWS:
        row: dict[str, str] = {}
        for key in SCENARIOS:
            if key == "heute":
                row[key] = DASH
                continue
            sommer = investitionskosten(data_dir, key, "sommer")
            winter = investitionskosten(data_dir, key, "winter")
            assert sommer == winter, f"investitionskosten {key} je Saison unterschiedlich"
            entry = winter.get(category)
            row[key] = format_cost_entry(entry) if entry else DASH
        result[category] = row
    return result


def _format_mrd(value: Decimal) -> str:
    """Total in Mrd. CHF: eine Nachkommastelle, Komma, Apostroph erst ab 1'000."""
    rounded = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{rounded:,.1f}".replace(",", "'").replace(".", ",")


def _neubau_capacity(block: dict[str, Any], category: str) -> Decimal:
    entry = block.get(category) or {}
    assert isinstance(entry, dict)
    return _decimal(entry.get("neubau_gw", 0)) + _decimal(entry.get("ersatzbau_gw", 0))


def _bestand_neubau(data_dir: Path, scenario: str, season: str) -> dict[str, Any]:
    _, prefix = SCENARIOS[scenario]
    block = _load(data_dir, f"{prefix}_{season}.json").get("bestand_neubau") or {}
    assert isinstance(block, dict)
    return cast(dict[str, Any], block)


def _neubau_capacities(
    data_dir: Path,
    scenario: str,
    season: str,
    categories: Iterable[str] = COST_ROWS,
) -> dict[str, Decimal]:
    block = _bestand_neubau(data_dir, scenario, season)
    return {category: _neubau_capacity(block, category) for category in categories}


def capacity_row(data_dir: Path, scenario: str) -> str:
    """FR-016: Neubau-Kapazität in GW über alle Kategorien, heute ohne Neubau."""
    if scenario == "heute":
        return DASH
    categories = tuple(_bestand_neubau(data_dir, scenario, "winter"))
    assert categories == tuple(_bestand_neubau(data_dir, scenario, "sommer")), (
        f"bestand_neubau-Kategorien {scenario} je Saison unterschiedlich"
    )
    sommer = _neubau_capacities(data_dir, scenario, "sommer", categories)
    winter = _neubau_capacities(data_dir, scenario, "winter", categories)
    assert sommer == winter, f"Neubau-Kapazitäten {scenario} je Saison unterschiedlich"
    total = sum(winter.values(), Decimal(0))
    return format_peak(total)


def total_row(data_dir: Path, scenario: str) -> str:
    """FR-015: Total-Band in Mrd. CHF; exakt summiert, erst das Total gerundet."""
    if scenario == "heute":
        return DASH
    sommer = _neubau_capacities(data_dir, scenario, "sommer")
    winter = _neubau_capacities(data_dir, scenario, "winter")
    assert sommer == winter, f"Neubau-Kapazitäten {scenario} je Saison unterschiedlich"
    block = investitionskosten(data_dir, scenario, "winter")
    lower = Decimal(0)
    upper = Decimal(0)
    for category in COST_ROWS:
        entry = block.get(category)
        capacity = winter[category]
        if entry is None or capacity <= 0:
            continue
        chf = entry["chf_pro_kw"]
        if "wert" in chf:
            wert = _decimal(chf["wert"])
            lower += capacity * wert
            upper += capacity * wert
        else:
            lower += capacity * _decimal(chf["von"])
            upper += capacity * _decimal(chf["bis"])
    return f"{_format_mrd(lower / 1000)}{EN_DASH}{_format_mrd(upper / 1000)}"
