"""Schema und Validator der Diagramm-Datendateien (NFR-006).

Eine Datendatei beschreibt einen Tagesverlauf: feste Kategorien, 24 Stundenwerte
je Reihe, Meta mit Quelle, URL, Abrufdatum und Herleitung. Generator und
Prepare-Skripte nehmen nur Dateien, die diese Pruefung passieren (C-005, NFR-006).
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

# Feste Kategorienreihenfolge, unten nach oben im Diagramm (FR-005).
CATEGORIES = (
    "Kernkraft",
    "Thermisch",
    "Laufwasserkraft",
    "Speicherwasserkraft",
    "Windkraft",
    "Photovoltaik",
)

SERIES = (*CATEGORIES, "Netzverbrauch", "Nettoimport")
NON_NEGATIVE_SERIES = (*CATEGORIES, "Netzverbrauch")
REQUIRED_META = (
    "quelle",
    "quell_url",
    "abrufdatum",
    "herleitung",
    "hinweise",
    "kategorien",
    "einheit",
)
HOURS = tuple(range(24))


class DataError(ValueError):
    """Ungueltige Datendatei."""


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate(payload: Any) -> list[str]:
    """Gibt alle Schemafehler zurueck; eine leere Liste heisst gueltig."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["Die Datendatei muss ein JSON-Objekt sein."]

    meta = payload.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta fehlt oder ist kein Objekt.")
        meta = {}

    for key in REQUIRED_META:
        if key not in meta:
            errors.append(f"meta.{key} fehlt.")

    for key in ("quelle", "quell_url", "herleitung"):
        value = meta.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"meta.{key} muss ein nicht-leerer Text sein.")

    raw_date = meta.get("abrufdatum")
    if isinstance(raw_date, str):
        try:
            date.fromisoformat(raw_date)
        except ValueError:
            errors.append("meta.abrufdatum muss ein ISO-Datum (JJJJ-MM-TT) sein.")
    elif "abrufdatum" in meta:
        errors.append("meta.abrufdatum muss ein ISO-Datum (JJJJ-MM-TT) sein.")

    if not isinstance(meta.get("hinweise"), list):
        errors.append("meta.hinweise muss eine Liste sein.")

    kategorien = meta.get("kategorien")
    if not isinstance(kategorien, list) or kategorien != list(CATEGORIES):
        errors.append("meta.kategorien muss die sechs Kategorien in fester Reihenfolge enthalten.")

    if meta.get("einheit") != "GW":
        errors.append('meta.einheit muss "GW" sein.')

    if not isinstance(payload.get("stunden"), list) or payload["stunden"] != list(HOURS):
        errors.append("stunden muss die Werte 0 bis 23 enthalten.")

    reihen = payload.get("reihen")
    if not isinstance(reihen, dict):
        errors.append("reihen fehlt oder ist kein Objekt.")
        return errors

    unknown = sorted(set(reihen) - set(SERIES))
    if unknown:
        errors.append("Unbekannte Reihen: " + ", ".join(unknown))

    for name in SERIES:
        values = reihen.get(name)
        if not isinstance(values, list):
            errors.append(f"reihen.{name} fehlt oder ist keine Liste.")
            continue
        if len(values) != 24:
            errors.append(f"reihen.{name} muss 24 Werte enthalten.")
            continue
        if not all(_is_number(value) for value in values):
            errors.append(f"reihen.{name} enthaelt einen Wert, der keine Zahl ist.")
            continue
        if name in NON_NEGATIVE_SERIES and any(value < 0 for value in values):
            errors.append(f"reihen.{name} darf keine negativen Werte enthalten.")

    return errors


def load(path: Path | str) -> Any:
    """Liest eine JSON-Datei und meldet Lesefehler als DataError."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DataError(str(exc)) from exc


def validate_file(path: Path | str) -> list[str]:
    """Prueft eine Datendatei; Lesefehler zaehlen als Schemafehler."""
    try:
        payload = load(path)
    except DataError as exc:
        return [str(exc)]
    return validate(payload)
