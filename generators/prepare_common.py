"""Gemeinsame Bausteine der Prepare-Skripte.

Fehlertyp, Saisonfenster, Zahlparser, der Fundstellen-Tabellenleser der
Rohdaten und die beiden 2050-Rohdatentabellen (Anlagenpark 2024,
Investitionskosten); die Skripte bleiben reine Entry-Points.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

SEASONS = ("sommer", "winter")
SCENARIO_2050_WINDOWS = {
    "sommer": "1. April bis 30. September 2050",
    "winter": "1. Januar bis 31. März und 1. Oktober bis 31. Dezember 2050",
}

ROUND_DIGITS = 3  # 1 MW

# Standardisierter Hinweis der Heute-Dateien (FR-011): dort gibt es kein
# Neubau-Teilband.
BESTAND_HINWEIS = (
    "Alle Anlagen sind Bestand (Anlagenpark 2024); Neubau-Teilbänder zeigen nur die 2050-Diagramme."
)

DATA_RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
ANLAGENPARK = DATA_RAW / "anlagenpark_2024.csv"
KOSTENSAETZE = DATA_RAW / "investitionskosten.csv"

CITATION_FIELDS = ("dokument", "abschnitt", "fundstelle", "zitat")
ANLAGENPARK_FIELDS: tuple[str, ...] = ("kategorie", "gw", "quelle", "fundstelle", "zitat")
ANLAGENPARK_CITATION_FIELDS = ("quelle", "fundstelle", "zitat")
KOSTEN_FIELDS: tuple[str, ...] = (
    "szenario",
    "kategorie",
    "wert",
    "von",
    "bis",
    "anlage",
    "quelle",
    "fundstelle",
    "preisstand",
    "annahme",
    "anker_wert",
    "anker_quelle",
)
KOSTEN_CITATION_FIELDS = ("quelle", "fundstelle", "preisstand")
SZENARIEN = ("ohne", "mit")


class PrepareError(ValueError):
    """Ungueltige Rohdaten, Transkription oder unbrauchbare Szenariotag-Form."""


def hours() -> tuple[int, ...]:
    """Die Stundenwerte 0 bis 23 eines Tages."""
    return tuple(range(24))


def number(text: str | None, *, field: str, line: int, allow_negative: bool = False) -> float:
    """Liest eine endliche Zahl und meldet Fehler mit Feld und Zeile."""
    if text is None or not text.strip():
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


def optional_number(text: str | None, *, field: str, line: int) -> float | None:
    """Liest eine Zahl, die leer bleiben darf (Wert oder Bandbreite)."""
    if text is None or not text.strip():
        return None
    return number(text, field=field, line=line)


@dataclass(frozen=True)
class RawRow:
    """Eine Zeile einer Fundstellen-Tabelle mit geprueften Zitatfeldern."""

    line: int
    values: dict[str, str]


def read_rows(
    path: Path | str,
    *,
    fields: Sequence[str],
    citation_fields: Sequence[str],
    label_field: str | None = None,
) -> list[RawRow]:
    """Liest eine Fundstellen-Tabelle und lehnt Zeilen ohne Fundstelle ab (C-005)."""
    rows: list[RawRow] = []
    try:
        with Path(path).open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None or tuple(reader.fieldnames) != tuple(fields):
                raise PrepareError("Kopfzeile passt nicht: erwartet " + ", ".join(fields) + ".")
            for line, raw in enumerate(reader, start=2):
                values = {field: (raw.get(field) or "").strip() for field in fields}
                label = values.get(label_field, "") if label_field else ""
                missing = [field for field in citation_fields if not values.get(field)]
                if missing:
                    prefix = f"Zeile {line} ({label}): " if label else f"Zeile {line}: "
                    raise PrepareError(prefix + f"Fundstelle fehlt ({', '.join(missing)}).")
                rows.append(RawRow(line=line, values=values))
    except OSError as exc:
        raise PrepareError(str(exc)) from exc
    return rows


@dataclass(frozen=True)
class AnlagenparkRow:
    """Installierte Leistung einer Kategorie Ende 2024 mit Fundstelle."""

    kategorie: str
    gw: float
    quelle: str
    fundstelle: str
    zitat: str

    def citation(self) -> dict[str, str]:
        """Fundstelle im Muster der Axpo-Transkription."""
        return {
            "dokument": self.quelle,
            "abschnitt": "Installierte Leistung Ende 2024 (Anlagenpark 2024)",
            "fundstelle": self.fundstelle,
            "zitat": self.zitat,
        }


def load_anlagenpark(path: Path | str = ANLAGENPARK) -> dict[str, AnlagenparkRow]:
    """Liest den Anlagenpark 2024 je Kategorie (A-07)."""
    park: dict[str, AnlagenparkRow] = {}
    for row in read_rows(
        path,
        fields=ANLAGENPARK_FIELDS,
        citation_fields=ANLAGENPARK_CITATION_FIELDS,
        label_field="kategorie",
    ):
        kategorie = row.values["kategorie"]
        if not kategorie:
            raise PrepareError(f"Zeile {row.line}: kategorie fehlt.")
        if kategorie in park:
            raise PrepareError(f"Zeile {row.line}: kategorie {kategorie!r} ist doppelt.")
        park[kategorie] = AnlagenparkRow(
            kategorie=kategorie,
            gw=number(row.values.get("gw"), field="gw", line=row.line),
            quelle=row.values["quelle"],
            fundstelle=row.values["fundstelle"],
            zitat=row.values["zitat"],
        )
    return park


@dataclass(frozen=True)
class Kostensatz:
    """Ein publizierter Investitionskostensatz einer Szenario-Studie (A-08)."""

    szenario: str
    kategorie: str
    wert: float | None
    von: float | None
    bis: float | None
    anlage: str
    quelle: str
    fundstelle: str
    preisstand: str
    annahme: str
    anker_wert: float | None
    anker_quelle: str


def load_investitionskosten(path: Path | str = KOSTENSAETZE) -> dict[tuple[str, str], Kostensatz]:
    """Liest die Kostensatz-Tabelle je Szenario und Kategorie (FR-012)."""
    table: dict[tuple[str, str], Kostensatz] = {}
    for row in read_rows(
        path,
        fields=KOSTEN_FIELDS,
        citation_fields=KOSTEN_CITATION_FIELDS,
        label_field="kategorie",
    ):
        szenario = row.values["szenario"]
        kategorie = row.values["kategorie"]
        if szenario not in SZENARIEN:
            raise PrepareError(
                f"Zeile {row.line}: szenario {szenario!r} ist nicht "
                + " oder ".join(repr(name) for name in SZENARIEN)
                + "."
            )
        if not kategorie:
            raise PrepareError(f"Zeile {row.line}: kategorie fehlt.")
        key = (szenario, kategorie)
        if key in table:
            raise PrepareError(f"Zeile {row.line}: {szenario}/{kategorie} ist doppelt.")

        wert = optional_number(row.values.get("wert"), field="wert", line=row.line)
        von = optional_number(row.values.get("von"), field="von", line=row.line)
        bis = optional_number(row.values.get("bis"), field="bis", line=row.line)
        if wert is not None and (von is not None or bis is not None):
            raise PrepareError(
                f"Zeile {row.line} ({kategorie}): entweder wert oder von/bis, nicht beides."
            )
        if wert is None and (von is None or bis is None):
            raise PrepareError(f"Zeile {row.line} ({kategorie}): wert oder von und bis fehlt.")
        if von is not None and bis is not None and von > bis:
            raise PrepareError(f"Zeile {row.line} ({kategorie}): von ist groesser als bis.")

        anker_wert = optional_number(
            row.values.get("anker_wert"), field="anker_wert", line=row.line
        )
        if anker_wert is not None and not row.values["anker_quelle"]:
            raise PrepareError(f"Zeile {row.line} ({kategorie}): anker_quelle fehlt.")

        table[key] = Kostensatz(
            szenario=szenario,
            kategorie=kategorie,
            wert=wert,
            von=von,
            bis=bis,
            anlage=row.values["anlage"],
            quelle=row.values["quelle"],
            fundstelle=row.values["fundstelle"],
            preisstand=row.values["preisstand"],
            annahme=row.values["annahme"],
            anker_wert=anker_wert,
            anker_quelle=row.values["anker_quelle"],
        )
    return table


def kosten_payload(row: Kostensatz) -> dict[str, object]:
    """Baut den JSON-Kostenblock eines Satzes (FR-012, NFR-006)."""
    chf_pro_kw: dict[str, float]
    if row.wert is not None:
        chf_pro_kw = {"wert": row.wert}
    elif row.von is not None and row.bis is not None:
        chf_pro_kw = {"von": row.von, "bis": row.bis}
    else:
        raise PrepareError(f"Kostensatz {row.szenario}/{row.kategorie} hat keinen Wert.")

    payload: dict[str, object] = {"chf_pro_kw": chf_pro_kw}
    if row.anlage:
        payload["anlage"] = row.anlage
    payload["quelle"] = row.quelle
    payload["fundstelle"] = row.fundstelle
    payload["preisstand"] = row.preisstand
    if row.annahme:
        payload["annahme"] = row.annahme
    if row.anker_wert is not None:
        payload["anker"] = {"wert": row.anker_wert, "quelle": row.anker_quelle}
    return payload


def kosten_block(
    table: dict[tuple[str, str], Kostensatz], szenario: str, neubau: dict[str, float]
) -> dict[str, dict[str, object]]:
    """Kostenblock nur fuer Kategorien mit Neubau groesser null (FR-012)."""
    block: dict[str, dict[str, object]] = {}
    for kategorie, neubau_gw in neubau.items():
        if neubau_gw <= 0:
            continue
        row = table.get((szenario, kategorie))
        if row is None:
            raise PrepareError(f"Kein Kostensatz fuer {szenario}/{kategorie} in der Tabelle.")
        block[kategorie] = kosten_payload(row)
    return block


def share_split(
    series: Sequence[float], bestand_gw: float, neubau_gw: float
) -> tuple[list[float], list[float]]:
    """Teilt eine Kategorieserie im Verhaeltnis der Kapazitaeten (A-07).

    Der Bestand erhaelt den konstanten Kapazitaetsanteil, der Neubau den Rest
    je Stunde; die Summe bleibt damit exakt die Kategorieserie nach 1-MW-Rundung.
    """
    total = bestand_gw + neubau_gw
    if total <= 0:
        if any(value > 0 for value in series):
            raise PrepareError(
                "Bestand und Neubau sind null, die Kategorieserie ist aber groesser null."
            )
        return [0.0] * len(series), [0.0] * len(series)
    share = bestand_gw / total
    bestand = [round(float(value) * share, ROUND_DIGITS) for value in series]
    neubau = [
        round(float(value) - part, ROUND_DIGITS)
        for value, part in zip(series, bestand, strict=True)
    ]
    return bestand, neubau
