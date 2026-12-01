"""Schema und Validator der Diagramm-Datendateien (NFR-006).

Eine Datendatei beschreibt einen Tagesverlauf: feste Kategorien, 24 Stundenwerte
je Reihe, Meta mit Quelle, URL, Abrufdatum und Herleitung. Die 2050-Dateien
fuehren zusaetzlich den Bestand/Neubau-Split (FR-011) und die Investitionskosten
der Neubauten (FR-012); die Heute-Dateien nennen den Bestand-Hinweis. Generator
und Prepare-Skripte nehmen nur Dateien, die diese Pruefung passieren (C-005,
NFR-006).
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

from generators.prepare_common import BESTAND_HINWEIS, ROUND_DIGITS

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

SPLIT_BANDS = ("bestand", "neubau")
ERSATZBAU_CATEGORY = "Kernkraft"
KOSTEN_CITATION_FIELDS = ("quelle", "fundstelle", "preisstand")
# 1-MW-Rundung: Teilbandsumme und Kategorieserie duerfen um hoechstens 0,001 GW
# abweichen.
SUM_TOLERANCE = 10 ** (-ROUND_DIGITS)
GRID_TOLERANCE = 1e-6


class DataError(ValueError):
    """Ungueltige Datendatei."""


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _number_or_none(value: Any) -> float | None:
    return float(value) if _is_number(value) else None


def _on_mw_grid(value: float) -> bool:
    """True, wenn der Wert auf 1 MW (drei Nachkommastellen) gerundet ist."""
    scaled = value * 10**ROUND_DIGITS
    return abs(scaled - round(scaled)) <= GRID_TOLERANCE


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_bands(
    category: str,
    entry: dict[str, Any],
    series: list[float],
    errors: list[str],
) -> None:
    """Prueft die Teilbandreihen eines Split-Eintrags gegen die Kategorieserie."""
    bands = entry.get("reihen")
    if not isinstance(bands, dict):
        errors.append(f"bestand_neubau.{category}.reihen fehlt oder ist kein Objekt.")
        return
    unknown = sorted(set(bands) - {*SPLIT_BANDS, "ersatzbau"})
    if unknown:
        errors.append(
            f"bestand_neubau.{category}.reihen enthaelt unbekannte Teilbaender: "
            + ", ".join(unknown)
        )
    if "ersatzbau" in bands and category != ERSATZBAU_CATEGORY:
        errors.append(
            f"bestand_neubau.{category}.reihen.ersatzbau ist nur fuer {ERSATZBAU_CATEGORY} erlaubt."
        )

    values: dict[str, list[float]] = {}
    for band in (*SPLIT_BANDS, "ersatzbau"):
        if band not in bands:
            if band in SPLIT_BANDS:
                errors.append(f"bestand_neubau.{category}.reihen.{band} fehlt.")
            continue
        raw = bands[band]
        if not isinstance(raw, list) or len(raw) != 24:
            errors.append(f"bestand_neubau.{category}.reihen.{band} muss 24 Werte enthalten.")
            continue
        if not all(_is_number(value) and value >= 0 for value in raw):
            errors.append(
                f"bestand_neubau.{category}.reihen.{band} enthaelt einen ungueltigen Wert."
            )
            continue
        if not all(_on_mw_grid(float(value)) for value in raw):
            errors.append(f"bestand_neubau.{category}.reihen.{band} ist nicht auf 1 MW gerundet.")
            continue
        values[band] = [float(value) for value in raw]

    if not set(SPLIT_BANDS).issubset(values):
        return
    for hour in HOURS:
        total = sum(values[band][hour] for band in values)
        if abs(total - series[hour]) > SUM_TOLERANCE + GRID_TOLERANCE:
            errors.append(
                f"bestand_neubau.{category}: Teilbandsumme {total:g} GW weicht in Stunde "
                f"{hour} von der Kategorieserie {series[hour]:g} GW ab."
            )
            return


def _validate_split(payload: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    """Prueft den additiven bestand_neubau-Block (FR-011, A-07)."""
    block = payload.get("bestand_neubau")
    if block is None:
        return {}
    if not isinstance(block, dict):
        errors.append("bestand_neubau muss ein Objekt je Kategorie sein.")
        return {}

    unknown = sorted(set(block) - set(CATEGORIES))
    if unknown:
        errors.append("bestand_neubau enthaelt unbekannte Kategorien: " + ", ".join(unknown))

    reihen = payload.get("reihen")
    series_by_category = reihen if isinstance(reihen, dict) else {}
    entries: dict[str, dict[str, Any]] = {}
    for category, entry in block.items():
        if category not in CATEGORIES:
            continue
        if not isinstance(entry, dict):
            errors.append(f"bestand_neubau.{category} muss ein Objekt sein.")
            continue
        entries[category] = entry

        for key in ("bestand_gw", "neubau_gw"):
            gw = _number_or_none(entry.get(key))
            if gw is None or gw < 0:
                errors.append(f"bestand_neubau.{category}.{key} muss eine Zahl >= 0 sein.")
            elif not _on_mw_grid(gw):
                errors.append(f"bestand_neubau.{category}.{key} ist nicht auf 1 MW gerundet.")

        if "ersatzbau_gw" in entry:
            ersatz = _number_or_none(entry["ersatzbau_gw"])
            if category != ERSATZBAU_CATEGORY:
                errors.append(
                    f"bestand_neubau.{category}.ersatzbau_gw ist nur fuer "
                    f"{ERSATZBAU_CATEGORY} erlaubt."
                )
            elif ersatz is None or ersatz < 0:
                errors.append(f"bestand_neubau.{category}.ersatzbau_gw muss eine Zahl >= 0 sein.")
            elif not _on_mw_grid(ersatz):
                errors.append(
                    f"bestand_neubau.{category}.ersatzbau_gw ist nicht auf 1 MW gerundet."
                )
            has_rows = isinstance(entry.get("reihen"), dict) and (
                "ersatzbau" in entry.get("reihen", {})
            )
            if not has_rows:
                errors.append(
                    f"bestand_neubau.{category}: ersatzbau_gw ohne Teilbandreihe ersatzbau."
                )

        bands = entry.get("reihen")
        if isinstance(bands, dict) and "ersatzbau" in bands and "ersatzbau_gw" not in entry:
            errors.append(f"bestand_neubau.{category}: Teilbandreihe ersatzbau ohne ersatzbau_gw.")

        if not _is_text(entry.get("herleitung")):
            errors.append(f"bestand_neubau.{category}.herleitung muss ein Text sein.")
        fundstellen = entry.get("fundstellen")
        if not isinstance(fundstellen, list) or not fundstellen:
            errors.append(f"bestand_neubau.{category}.fundstellen fehlen.")
        elif not all(
            isinstance(item, dict)
            and _is_text(item.get("fundstelle"))
            and _is_text(item.get("zitat"))
            for item in fundstellen
        ):
            errors.append(f"bestand_neubau.{category}.fundstellen brauchen fundstelle und zitat.")
        if "hinweis" in entry and not _is_text(entry["hinweis"]):
            errors.append(f"bestand_neubau.{category}.hinweis muss ein Text sein.")

        series = series_by_category.get(category)
        if (
            isinstance(series, list)
            and len(series) == 24
            and all(_is_number(value) for value in series)
        ):
            _validate_bands(category, entry, [float(value) for value in series], errors)
    return entries


def _validate_kosten(
    payload: dict[str, Any], split: dict[str, dict[str, Any]], errors: list[str]
) -> None:
    """Prueft die Investitionskosten je Kategorie mit Neubau (FR-012, A-08)."""
    block = payload.get("investitionskosten")
    if block is None:
        block = {}
    if not isinstance(block, dict):
        errors.append("investitionskosten muss ein Objekt je Kategorie sein.")
        return

    unknown = sorted(set(block) - set(CATEGORIES))
    if unknown:
        errors.append("investitionskosten enthaelt unbekannte Kategorien: " + ", ".join(unknown))

    for category, entry in split.items():
        neubau_gw = _number_or_none(entry.get("neubau_gw"))
        if neubau_gw is not None and neubau_gw > 0 and category not in block:
            errors.append(
                f"investitionskosten.{category} fehlt, obwohl neubau_gw groesser null ist."
            )

    for category, entry in block.items():
        if category not in CATEGORIES:
            continue
        if not isinstance(entry, dict):
            errors.append(f"investitionskosten.{category} muss ein Objekt sein.")
            continue
        split_entry = split.get(category)
        if split_entry is None:
            errors.append(f"investitionskosten.{category} hat keinen bestand_neubau-Eintrag.")
            continue
        neubau_gw = _number_or_none(split_entry.get("neubau_gw"))
        if neubau_gw is None or neubau_gw <= 0:
            errors.append(
                f"investitionskosten.{category} ist nur bei neubau_gw groesser null erlaubt."
            )
            continue

        chf = entry.get("chf_pro_kw")
        if not isinstance(chf, dict):
            errors.append(f"investitionskosten.{category}.chf_pro_kw fehlt oder ist kein Objekt.")
            continue
        has_wert = "wert" in chf
        has_band = "von" in chf or "bis" in chf
        if has_wert and has_band:
            errors.append(
                f"investitionskosten.{category}.chf_pro_kw: entweder wert oder von/bis, "
                "nicht beides."
            )
        elif has_wert:
            value = _number_or_none(chf["wert"])
            if value is None or value < 0:
                errors.append(
                    f"investitionskosten.{category}.chf_pro_kw.wert muss eine Zahl >= 0 sein."
                )
        elif has_band:
            von = _number_or_none(chf.get("von"))
            bis = _number_or_none(chf.get("bis"))
            if von is None or bis is None or von < 0 or bis < 0:
                errors.append(
                    f"investitionskosten.{category}.chf_pro_kw.von und .bis muessen Zahlen "
                    ">= 0 sein."
                )
            elif von > bis:
                errors.append(
                    f"investitionskosten.{category}.chf_pro_kw.von ist groesser als .bis."
                )
        else:
            errors.append(f"investitionskosten.{category}.chf_pro_kw braucht wert oder von/bis.")

        for key in KOSTEN_CITATION_FIELDS:
            if not _is_text(entry.get(key)):
                errors.append(f"investitionskosten.{category}.{key} muss ein Text sein.")
        if "anlage" in entry and not _is_text(entry["anlage"]):
            errors.append(f"investitionskosten.{category}.anlage muss ein Text sein.")
        if "annahme" in entry and not _is_text(entry["annahme"]):
            errors.append(f"investitionskosten.{category}.annahme muss ein Text sein.")

        if category == ERSATZBAU_CATEGORY:
            if has_wert:
                errors.append(
                    "investitionskosten.Kernkraft muss die Bandbreite von/bis mit anker zeigen."
                )
            anker = entry.get("anker")
            if not isinstance(anker, dict) or not _is_number(anker.get("wert")):
                errors.append("investitionskosten.Kernkraft.anker fehlt oder ist ungueltig.")
            elif not _is_text(anker.get("quelle")):
                errors.append("investitionskosten.Kernkraft.anker.quelle muss ein Text sein.")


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

    if "bestand_neubau" not in payload:
        if "investitionskosten" in payload:
            errors.append("investitionskosten ist nur mit bestand_neubau erlaubt.")
        hinweise = meta.get("hinweise")
        if isinstance(hinweise, list) and BESTAND_HINWEIS not in hinweise:
            errors.append(
                "meta.hinweise muss den Bestand-Hinweis nennen, wenn bestand_neubau fehlt."
            )
        return errors

    split = _validate_split(payload, errors)
    _validate_kosten(payload, split, errors)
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
