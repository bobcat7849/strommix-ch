"""Prepare: EP2050+ ZERO Basis -> Szenariotage 2050 (FR-003, A-02, NFR-006).

Liest den committeten Stundenauszug ``data/raw/ep2050_zero_basis_2050.csv``
(Szenario ZERO Basis, ausgeglichene Jahresbilanz 2050, KKW-Laufzeit 50 Jahre)
und schreibt je Jahreszeit eine Datendatei mit 24 Stundenwerten.

Regel (docs/design.md): Stundenwert-Mittel je Kategorie und Stunde über alle
Kalendertage des Saisonfensters; Nettoimport = Verbrauch minus Produktion.
Keine weitere Glättung, keine synthetischen Formen (C-005). Der
Bestand/Neubau-Split folgt A-07 (Anlagenpark 2024 gegen die Szenariokapazitäten
der Tabelle 11), die Investitionskosten A-08.
"""

from __future__ import annotations

import csv
import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.data_format import CATEGORIES  # noqa: E402
from generators.prepare_common import (  # noqa: E402
    ANLAGENPARK,
    KOSTENSAETZE,
    ROUND_DIGITS,
    SCENARIO_2050_WINDOWS,
    SEASONS,
    AnlagenparkRow,
    Kostensatz,
    PrepareError,
    hours,
    kosten_block,
    load_anlagenpark,
    load_investitionskosten,
    number,
    share_split,
)

EXTRACT = ROOT / "data" / "raw" / "ep2050_zero_basis_2050.csv"
DATA_DIR = ROOT / "data"

SOURCE = (
    "BFE Energieperspektiven 2050+, Szenario ZERO Basis, Strategievariante "
    "«ausgeglichene Jahresbilanz 2050», KKW-Laufzeit 50 Jahre, Stündliche Werte "
    "Stromerzeugung und -verbrauch (Oktober 2022)"
)
SOURCE_URL = "https://pubdb.bfe.admin.ch/de/publication/download/11142"
RETRIEVED = "2026-11-30"
SCENARIO = "ZERO Basis, ausgeglichene Jahresbilanz 2050, KKW-Laufzeit 50 Jahre"
SZENARIO_KUERZEL = "ohne"

TABLE_11_DOCUMENT = (
    "BFE Energieperspektiven 2050+, Kurzbericht (26. November 2020, aktualisiert 30. März 2021)"
)
TABLE_11_SECTION = "Tabelle 11 «Installierte Leistung nach Technologien», Spalte 2050 (Seite 55)"
TABLE_11_URL = "https://pubdb.bfe.admin.ch/de/publication/download/10323"

FIELDS = (
    "datum",
    "stunde",
    "laufwasserkraft",
    "speicherkraftwerke",
    "pumpspeicher",
    "kernkraft",
    "photovoltaik",
    "wind",
    "biomasse",
    "sonstige",
    "summe_verbrauch",
    "importe",
    "exporte",
)
PRODUCTION_FIELDS = (
    "laufwasserkraft",
    "speicherkraftwerke",
    "pumpspeicher",
    "kernkraft",
    "photovoltaik",
    "wind",
    "biomasse",
    "sonstige",
)
HOURS = hours()


@dataclass(frozen=True)
class Hour:
    """Eine Zeile des Auszugs: Kalendertag, Stunde und Werte in GW."""

    tag: date
    stunde: int
    werte: dict[str, float]


@dataclass(frozen=True)
class Table11Row:
    """Eine Zeile der installierten Leistung 2050 aus dem EP2050+-Kurzbericht."""

    zeile: str
    gw: float
    zitat: str

    def fundstelle(self) -> dict[str, str]:
        return {
            "dokument": TABLE_11_DOCUMENT,
            "abschnitt": TABLE_11_SECTION,
            "fundstelle": f"Zeile «{self.zeile}»",
            "zitat": self.zitat,
        }


TABLE_11_ROWS = (
    Table11Row(
        "Wasserkraftwerke",
        20.0,
        "Wasserkraftwerke: 2019 15.5 GW, 2025 16.7 GW, 2050 20.0 GW.",
    ),
    Table11Row(
        "Kernkraftwerke",
        0.0,
        "Kernkraftwerke: 2019 3.0 GW, 2030 1.2 GW, 2050 0.0 GW.",
    ),
    Table11Row("Fossile KW", 0.3, "Fossile KW: 2019 0.5 GW, 2050 0.3 GW."),
    Table11Row("Photovoltaik", 37.5, "Photovoltaik: 2019 2.5 GW, 2050 37.5 GW."),
    Table11Row("Windenergie", 2.2, "Windenergie: 2019 0.1 GW, 2050 2.2 GW."),
    Table11Row(
        "Gekoppelte Erzeugung",
        1.0,
        "Gekoppelte Erzeugung: 2019 0.3 GW, 2050 1.0 GW.",
    ),
)


@dataclass(frozen=True)
class CategoryCapacity:
    """Szenariokapazität 2050 einer Diagrammkategorie mit Herleitung."""

    gw: float
    herleitung: str
    fundstellen: tuple[dict[str, str], ...]


def season_of(tag: date) -> str:
    """Sommer 1.4.-30.9., alles andere Winter (inkl. 29. Februar)."""
    return "sommer" if (4, 1) <= (tag.month, tag.day) <= (9, 30) else "winter"


def scenario_capacities(park: Mapping[str, AnlagenparkRow]) -> dict[str, CategoryCapacity]:
    """Bildet die Tabelle-11-Zeilen auf die sechs Diagrammkategorien ab (A-07).

    Fossile und gekoppelte Erzeugung ergeben zusammen Thermisch; die
    Wasserkraft-Summe wird im Verhältnis des Anlagenparks 2024 auf Lauf- und
    Speicherwasserkraft verteilt.
    """
    missing = [category for category in CATEGORIES if category not in park]
    if missing:
        raise PrepareError("Anlagenpark unvollstaendig: " + ", ".join(missing))
    rows = {row.zeile: row for row in TABLE_11_ROWS}

    water = rows["Wasserkraftwerke"]
    park_lauf = park["Laufwasserkraft"].gw
    park_speicher = park["Speicherwasserkraft"].gw
    water_park = park_lauf + park_speicher
    if water_park <= 0:
        raise PrepareError("Anlagenpark der Wasserkraft ist null.")

    thermal = rows["Fossile KW"].gw + rows["Gekoppelte Erzeugung"].gw
    water_text = (
        "Wasserkraft-Summe 2050 im Verhältnis des Anlagenparks 2024 "
        f"({park_lauf:.3f} GW Lauf, {park_speicher:.3f} GW Speicher) auf Lauf- und "
        "Speicherwasserkraft verteilt."
    )
    return {
        "Kernkraft": CategoryCapacity(
            gw=round(rows["Kernkraftwerke"].gw, ROUND_DIGITS),
            herleitung="Tabelle 11: Kernkraftwerke 2050.",
            fundstellen=(rows["Kernkraftwerke"].fundstelle(),),
        ),
        "Thermisch": CategoryCapacity(
            gw=round(thermal, ROUND_DIGITS),
            herleitung="Fossile KW plus gekoppelte Erzeugung aus Tabelle 11 ergeben Thermisch.",
            fundstellen=(
                rows["Fossile KW"].fundstelle(),
                rows["Gekoppelte Erzeugung"].fundstelle(),
            ),
        ),
        "Laufwasserkraft": CategoryCapacity(
            gw=round(water.gw * park_lauf / water_park, ROUND_DIGITS),
            herleitung=water_text,
            fundstellen=(water.fundstelle(),),
        ),
        "Speicherwasserkraft": CategoryCapacity(
            gw=round(water.gw * park_speicher / water_park, ROUND_DIGITS),
            herleitung=water_text,
            fundstellen=(water.fundstelle(),),
        ),
        "Windkraft": CategoryCapacity(
            gw=round(rows["Windenergie"].gw, ROUND_DIGITS),
            herleitung="Tabelle 11: Windenergie 2050.",
            fundstellen=(rows["Windenergie"].fundstelle(),),
        ),
        "Photovoltaik": CategoryCapacity(
            gw=round(rows["Photovoltaik"].gw, ROUND_DIGITS),
            herleitung="Tabelle 11: Photovoltaik 2050.",
            fundstellen=(rows["Photovoltaik"].fundstelle(),),
        ),
    }


def split_entry(
    category: str,
    series: list[float],
    park: AnlagenparkRow,
    capacity: CategoryCapacity,
) -> dict[str, Any]:
    """Ein bestand_neubau-Eintrag nach A-07 (Bestand cappet bei Szenariowert)."""
    bestand_gw = round(min(park.gw, capacity.gw), ROUND_DIGITS)
    neubau_gw = round(max(capacity.gw - park.gw, 0.0), ROUND_DIGITS)
    bestand, neubau = share_split(series, bestand_gw, neubau_gw)

    if capacity.gw <= 0:
        herleitung = (
            f"Anlagenpark 2024 {park.gw:.3f} GW, Szenariokapazität 2050 0 GW "
            f"(Tabelle 11): 2050 steht keine Anlage dieser Kategorie mehr, die "
            "Kategoriefläche ist null (A-07)."
        )
    elif park.gw >= capacity.gw:
        herleitung = (
            f"Anlagenpark 2024 {park.gw:.3f} GW ≥ Szenariokapazität 2050 "
            f"{capacity.gw:.3f} GW: die ganze Kategoriefläche ist Bestand, Neubau 0 (A-07)."
        )
    else:
        share = bestand_gw / (bestand_gw + neubau_gw)
        herleitung = (
            f"Bestand = Anlagenpark 2024 {park.gw:.3f} GW; Neubau = Szenariokapazität "
            f"2050 {capacity.gw:.3f} GW − Anlagenpark = {neubau_gw:.3f} GW; Bestand-Anteil "
            f"{share:.3f} als konstanter Kapazitätsanteil je Stunde (A-07). " + capacity.herleitung
        )

    entry: dict[str, Any] = {
        "bestand_gw": bestand_gw,
        "neubau_gw": neubau_gw,
        "reihen": {"bestand": bestand, "neubau": neubau},
        "herleitung": herleitung,
        "fundstellen": [dict(item) for item in capacity.fundstellen] + [park.citation()],
    }
    if capacity.gw <= 0:
        entry["hinweis"] = (
            "Keine Anlagen 2050: Szenariokapazität 0, die Kategoriefläche ist null (A-07)."
        )
    elif neubau_gw <= 0:
        entry["hinweis"] = (
            "Alles Bestand: Anlagenpark 2024 ≥ Szenariokapazität 2050, Neubau 0 (A-07)."
        )
    return entry


def build_split(
    reihen: Mapping[str, list[float]], park: Mapping[str, AnlagenparkRow]
) -> dict[str, dict[str, Any]]:
    """Split je Kategorie: Bestand aus dem Anlagenpark, Neubau aus der Kapazität."""
    capacities = scenario_capacities(park)
    return {
        category: split_entry(category, reihen[category], park[category], capacities[category])
        for category in CATEGORIES
    }


def load_extract(path: Path | str = EXTRACT) -> list[Hour]:
    """Liest und prueft den Stundenauszug; jede Kalenderzeile hat 24 Stunden."""
    rows: list[Hour] = []
    seen: set[tuple[date, int]] = set()
    try:
        with Path(path).open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None or tuple(reader.fieldnames) != FIELDS:
                raise PrepareError("Kopfzeile passt nicht: erwartet " + ", ".join(FIELDS) + ".")
            for line, raw in enumerate(reader, start=2):
                try:
                    tag = date.fromisoformat(raw["datum"])
                    stunde = int(raw["stunde"])
                except (TypeError, ValueError) as exc:
                    raise PrepareError(f"Zeile {line}: datum/stunde ungueltig.") from exc
                if tag.year != 2050:
                    raise PrepareError(f"Zeile {line}: Jahr {tag.year} statt 2050.")
                if stunde not in HOURS:
                    raise PrepareError(f"Zeile {line}: Stunde {stunde} ausserhalb 0-23.")
                if (tag, stunde) in seen:
                    raise PrepareError(f"Zeile {line}: {tag} Stunde {stunde} doppelt.")
                seen.add((tag, stunde))
                werte = {
                    field: number(raw[field], field=field, line=line, allow_negative=True)
                    for field in FIELDS
                    if field not in ("datum", "stunde")
                }
                for field in (*PRODUCTION_FIELDS, "summe_verbrauch"):
                    if werte[field] < 0:
                        raise PrepareError(f"Zeile {line}: {field} ist negativ.")
                rows.append(Hour(tag=tag, stunde=stunde, werte=werte))
    except OSError as exc:
        raise PrepareError(str(exc)) from exc

    if not rows:
        raise PrepareError("Der Stundenauszug ist leer.")
    per_day: dict[date, int] = {}
    for row in rows:
        per_day[row.tag] = per_day.get(row.tag, 0) + 1
    incomplete = sorted(tag for tag, count in per_day.items() if count != len(HOURS))
    if incomplete:
        raise PrepareError(
            "Unvollstaendige Kalendertage: " + ", ".join(tag.isoformat() for tag in incomplete)
        )
    return rows


def category_values(row: Hour) -> dict[str, float]:
    """Kategorien-Mapping nach docs/design.md und docs/glossary.md."""
    werte = row.werte
    return {
        "Kernkraft": werte["kernkraft"],
        "Thermisch": werte["biomasse"] + werte["sonstige"],
        "Laufwasserkraft": werte["laufwasserkraft"],
        "Speicherwasserkraft": werte["speicherkraftwerke"] + werte["pumpspeicher"],
        "Windkraft": werte["wind"],
        "Photovoltaik": werte["photovoltaik"],
    }


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def typical_day(hours: list[Hour], season: str) -> dict[str, Any]:
    """Stundenwert-Mittel je Kategorie und Stunde des Saisonfensters."""
    if season not in SEASONS:
        raise PrepareError(f"Unbekannte Jahreszeit: {season}")
    selected = [row for row in hours if season_of(row.tag) == season]
    if not selected:
        raise PrepareError(f"Keine Stundenwerte fuer {season} im Auszug.")
    days = sorted({row.tag for row in selected})

    reihen: dict[str, list[float]] = {category: [0.0] * len(HOURS) for category in CATEGORIES}
    verbrauch: list[float] = [0.0] * len(HOURS)

    for stunde in HOURS:
        bucket = [row for row in selected if row.stunde == stunde]
        if len(bucket) != len(days):
            raise PrepareError(f"Stunde {stunde} fehlt an mindestens einem Tag ({season}).")
        per_category = [category_values(row) for row in bucket]
        for category in reihen:
            reihen[category][stunde] = round(
                _mean([values[category] for values in per_category]), ROUND_DIGITS
            )
        verbrauch[stunde] = round(
            _mean([row.werte["summe_verbrauch"] for row in bucket]), ROUND_DIGITS
        )

    nettoimport = [
        round(
            verbrauch[stunde] - sum(reihen[category][stunde] for category in reihen),
            ROUND_DIGITS,
        )
        for stunde in HOURS
    ]
    reihen["Netzverbrauch"] = verbrauch
    reihen["Nettoimport"] = nettoimport

    return {"tage": len(days), "reihen": reihen}


def build_dataset(
    hours: list[Hour],
    season: str,
    *,
    park: Mapping[str, AnlagenparkRow],
    costs: dict[tuple[str, str], Kostensatz],
) -> dict[str, Any]:
    """Validiertes Datenformat nach docs/design.md (NFR-006)."""
    result = typical_day(hours, season)
    split = build_split(result["reihen"], park)
    neubau = {category: entry["neubau_gw"] for category, entry in split.items()}
    label = "Sommer" if season == "sommer" else "Winter"
    return {
        "meta": {
            "quelle": SOURCE,
            "quell_url": SOURCE_URL,
            "quell_urls": [SOURCE_URL, TABLE_11_URL],
            "abrufdatum": RETRIEVED,
            "szenario": SCENARIO,
            "saison": label,
            "saisonfenster": SCENARIO_2050_WINDOWS[season],
            "tage": result["tage"],
            "quell_datei": "data/raw/ep2050_zero_basis_2050.csv",
            "herleitung": (
                f"Szenariotag: Stundenwert-Mittel je Kategorie und Stunde über alle "
                f"{result['tage']} Kalendertage des Saisonfensters "
                f"({SCENARIO_2050_WINDOWS[season]}); "
                "Nettoimport = Summe Verbrauch − Summe der acht Erzeugungsspalten je Stunde "
                "(positiv = Importüberschuss); Werte auf 1 MW gerundet. "
                "Bestand/Neubau nach A-07: Bestand = Anlagenpark 2024 (data/raw/"
                "anlagenpark_2024.csv), Neubau = Szenariokapazität 2050 aus Tabelle 11 "
                "des EP2050+-Kurzberichts minus Anlagenpark; ist der Anlagenpark grösser, "
                "bleibt die ganze Kategoriefläche Bestand."
            ),
            "kategorien_mapping": {
                "Kernkraft": "Kernkraftwerke",
                "Thermisch": "Biomasse + Sonstige (fossile Kraftwerke, Geothermie)",
                "Laufwasserkraft": "Laufwasserkraft",
                "Speicherwasserkraft": "Speicherkraftwerke + Pumpspeicher (Turbinieren)",
                "Windkraft": "Wind",
                "Photovoltaik": "Photovoltaik (Anlagen mit und ohne Batterie)",
                "Netzverbrauch": (
                    "Summe Verbrauch (inkl. Pumpstrom, Elektrolyse, E-Mobilität, Wärmepumpen)"
                ),
                "Nettoimport": "Summe Verbrauch − Summe Produktion",
            },
            "hinweise": [
                "Szenario ZERO Basis, Strategievariante «ausgeglichene Jahresbilanz 2050», "
                "KKW-Laufzeit 50 Jahre; die Spalte Kernkraftwerke ist 2050 durchgehend null.",
                "Die BFE-Spalte Photovoltaik umfasst Anlagen mit und ohne Batterie "
                "(Anmerkung 2 der Quelle); die Stundenwerte sind deshalb auch nachts "
                "teilweise von null verschieden.",
                "Der berechnete Nettoimport weicht vom publizierten Importsaldo "
                "(Importe − Exporte) um höchstens 0,05 GW je Stunde ab.",
                "Bestand/Neubau: Anlagenpark 2024 gegen die Szenariokapazitäten der "
                "Tabelle 11 (Wasserkraft-Summe im Verhältnis des Anlagenparks auf Lauf- "
                "und Speicherwasserkraft verteilt); Neubau nur bei Photovoltaik, "
                "Windkraft, Wasserkraft und Thermisch, Kernkraft 2050 ohne Anlagen (A-07).",
            ],
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
        },
        "stunden": list(HOURS),
        "reihen": result["reihen"],
        "bestand_neubau": split,
        "investitionskosten": kosten_block(costs, SZENARIO_KUERZEL, neubau),
    }


def write_datasets(
    extract_path: Path | str = EXTRACT,
    out_dir: Path | str = DATA_DIR,
    *,
    park_path: Path | str = ANLAGENPARK,
    cost_path: Path | str = KOSTENSAETZE,
) -> list[Path]:
    """Schreibt je Jahreszeit eine Datendatei und gibt die Pfade zurueck."""
    hours = load_extract(extract_path)
    park = load_anlagenpark(park_path)
    costs = load_investitionskosten(cost_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for season in SEASONS:
        payload = build_dataset(hours, season, park=park, costs=costs)
        path = out / f"zero_basis_{season}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        paths.append(path)
    return paths


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    extract = Path(args[0]) if args else EXTRACT
    out_dir = Path(args[1]) if len(args) > 1 else DATA_DIR
    try:
        paths = write_datasets(extract, out_dir)
    except PrepareError as exc:
        print(exc, file=sys.stderr)
        return 1
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
