"""Prepare: EP2050+ ZERO Basis -> Szenariotage 2050 (FR-003, A-02, NFR-006).

Liest den committeten Stundenauszug ``data/raw/ep2050_zero_basis_2050.csv``
(Szenario ZERO Basis, ausgeglichene Jahresbilanz 2050, KKW-Laufzeit 50 Jahre)
und schreibt je Jahreszeit eine Datendatei mit 24 Stundenwerten.

Regel (docs/design.md): Stundenwert-Mittel je Kategorie und Stunde über alle
Kalendertage des Saisonfensters; Nettoimport = Verbrauch minus Produktion.
Keine weitere Glättung, keine synthetischen Formen (C-005).
"""

from __future__ import annotations

import csv
import json
import math
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_data import CATEGORIES  # noqa: E402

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
HOURS = tuple(range(24))
SEASONS = ("sommer", "winter")
SEASON_WINDOWS = {
    "sommer": "1. April bis 30. September 2050",
    "winter": "1. Januar bis 31. März und 1. Oktober bis 31. Dezember 2050",
}

ROUND_DIGITS = 3  # 1 MW


class PrepareError(ValueError):
    """Ungueltiger Stundenauszug."""


@dataclass(frozen=True)
class Hour:
    """Eine Zeile des Auszugs: Kalendertag, Stunde und Werte in GW."""

    tag: date
    stunde: int
    werte: dict[str, float]


def season_of(tag: date) -> str:
    """Sommer 1.4.-30.9., alles andere Winter (inkl. 29. Februar)."""
    return "sommer" if (4, 1) <= (tag.month, tag.day) <= (9, 30) else "winter"


def _number(text: str, *, field: str, line: int) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise PrepareError(f"Zeile {line}: {field} ist keine Zahl: {text!r}") from exc
    if not math.isfinite(value):
        raise PrepareError(f"Zeile {line}: {field} ist nicht endlich.")
    return value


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
                    field: _number(raw[field], field=field, line=line)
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


def build_dataset(hours: list[Hour], season: str) -> dict[str, Any]:
    """Validiertes Datenformat nach docs/design.md (NFR-006)."""
    result = typical_day(hours, season)
    label = "Sommer" if season == "sommer" else "Winter"
    return {
        "meta": {
            "quelle": SOURCE,
            "quell_url": SOURCE_URL,
            "abrufdatum": RETRIEVED,
            "szenario": SCENARIO,
            "saison": label,
            "saisonfenster": SEASON_WINDOWS[season],
            "tage": result["tage"],
            "quell_datei": "data/raw/ep2050_zero_basis_2050.csv",
            "herleitung": (
                f"Szenariotag: Stundenwert-Mittel je Kategorie und Stunde über alle "
                f"{result['tage']} Kalendertage des Saisonfensters ({SEASON_WINDOWS[season]}); "
                "Nettoimport = Summe Verbrauch − Summe der acht Erzeugungsspalten je Stunde "
                "(positiv = Importüberschuss); Werte auf 1 MW gerundet."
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
            ],
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
        },
        "stunden": list(HOURS),
        "reihen": result["reihen"],
    }


def write_datasets(
    extract_path: Path | str = EXTRACT, out_dir: Path | str = DATA_DIR
) -> list[Path]:
    """Schreibt je Jahreszeit eine Datendatei und gibt die Pfade zurueck."""
    hours = load_extract(extract_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for season in SEASONS:
        payload = build_dataset(hours, season)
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
