"""Gemeinsame Bausteine der Prepare-Skripte.

Fehlertyp, Saisonfenster und Zahlparser, die alle Prepare-Skripte gleich
brauchen; die Skripte bleiben reine Entry-Points.
"""

from __future__ import annotations

import math

SEASONS = ("sommer", "winter")
SCENARIO_2050_WINDOWS = {
    "sommer": "1. April bis 30. September 2050",
    "winter": "1. Januar bis 31. März und 1. Oktober bis 31. Dezember 2050",
}

ROUND_DIGITS = 3  # 1 MW


class PrepareError(ValueError):
    """Ungueltige Rohdaten, Transkription oder unbrauchbare Szenariotag-Form."""


def hours() -> tuple[int, ...]:
    """Die Stundenwerte 0 bis 23 eines Tages."""
    return tuple(range(24))


def number(text: str | None, *, field: str, line: int, allow_negative: bool = False) -> float:
    """Liest eine endliche Zahl und meldet Fehler mit Feld und Zeile."""
    if text is None:
        raise PrepareError(f"Zeile {line}: {field} fehlt.")
    try:
        value = float(text)
    except ValueError as exc:
        raise PrepareError(f"Zeile {line}: {field} ist keine Zahl: {text!r}") from exc
    if not math.isfinite(value):
        raise PrepareError(f"Zeile {line}: {field} ist nicht endlich.")
    if value < 0 and not allow_negative:
        raise PrepareError(f"Zeile {line}: {field} darf nicht negativ sein.")
    return value
