"""Gemeinsame Tabellen-Fixtures der 2050-Prepare-Tests (Anlagenpark, Kosten)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from generators.prepare_common import ANLAGENPARK_FIELDS, KOSTEN_FIELDS


def write_park(path: Path, values: dict[str, float]) -> Path:
    """Schreibt einen Anlagenpark-Fixture mit Fundstelle je Zeile."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ANLAGENPARK_FIELDS))
        writer.writeheader()
        for kategorie, gw in values.items():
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


def write_costs(
    path: Path,
    rows: dict[tuple[str, str], dict[str, Any]],
    *,
    preisstand: str,
) -> Path:
    """Schreibt Kostensatz-Fixtures; `preisstand` ist der Zeilen-Standard."""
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
                    "preisstand": preisstand,
                }
            )
            row.update({key: str(value) for key, value in values.items()})
            writer.writerow(row)
    return path
