"""Prepare: Axpo «Koexistenz» 2050 -> Szenariotage (FR-004, A-02 bis A-04, NFR-006).

Stufe-2-Rezept aus ``docs/design.md``: Form aus den EP2050+ ZERO-Basis-
Stundenwerten, Niveau aus den publizierten Axpo-Werten. Die transkribierte
Tabelle ``data/raw/axpo_koexistenz_2050.csv`` traegt je Zeile Dokument,
Abschnitt, Fundstelle und Zitat; eine Zeile ohne Fundstelle wird abgelehnt
(C-005). Es wird nichts aus Grafiken digitisiert.
"""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.data_format import CATEGORIES, validate  # noqa: E402
from generators.prepare_common import (  # noqa: E402
    ROUND_DIGITS,
    SCENARIO_2050_WINDOWS,
    SEASONS,
    PrepareError,
    hours,
    number,
)

TRANSCRIPTION = ROOT / "data" / "raw" / "axpo_koexistenz_2050.csv"
DATA_DIR = ROOT / "data"
ZERO_PATHS = {
    "sommer": ROOT / "data" / "zero_basis_sommer.json",
    "winter": ROOT / "data" / "zero_basis_winter.json",
}

SOURCE = (
    "Axpo Energy Reports 2026, Szenario Koexistenz (Erneuerbare + Gas + Kern), "
    "Synthese und Fachanalyse Winterstromversorgung (beide 24. März 2026)"
)
SYNTHESE_URL = (
    "https://www.axpo.com/content/dam/axpo19/ch/energy-reports/reports/de/"
    "Axpo_Energy_Reports_Synthese_DE.pdf"
)
FACHANALYSE_URL = (
    "https://www.axpo.com/content/dam/axpo19/ch/energy-reports/fachanalysen/"
    "Axpo%20Energy%20Reports_Scenario%20Analysis%20with%20Focus%20on%20Winter%20Power%20Supply.pdf"
)
RETRIEVED = "2026-11-30"
SCENARIO = "Koexistenz (Erneuerbare + Gas + Kern)"

FIELDS = (
    "schluessel",
    "wert",
    "dokument",
    "abschnitt",
    "fundstelle",
    "zitat",
)
CITATION_FIELDS = ("dokument", "abschnitt", "fundstelle", "zitat")
HOURS = hours()
SEASON_DAYS = {"sommer": 183, "winter": 182}
SEASON_LABEL = {"sommer": "Sommer", "winter": "Winter"}

REQUIRED_KEYS = (
    "importe_winter_twh",
    "andere_winter_twh",
    "andere_sommer_twh",
    "gas_neu_winter_twh",
    "gas_neu_sommer_twh",
    "wind_winter_twh",
    "pv_winter_twh",
    "hydro_winter_twh",
    "kern_bestand_lzb_winter_twh",
    "kern_neu_winter_twh",
    "hydro_speicher_winter_twh",
    "hydro_lauf_winter_twh",
    "hydro_speicher_sommer_twh",
    "hydro_lauf_jahr_twh",
    "anteil_wind_winter",
    "anteil_kern_winter",
    "anteil_pv_winter",
    "total_winter_twh",
)


@dataclass(frozen=True)
class Entry:
    """Eine transkribierte Zeile mit vollstaendiger Fundstelle."""

    schluessel: str
    wert: float
    dokument: str
    abschnitt: str
    fundstelle: str
    zitat: str


def load_transcription(path: Path | str = TRANSCRIPTION) -> dict[str, Entry]:
    """Liest die Tabelle und lehnt Zeilen ohne Fundstelle ab (C-005)."""
    entries: dict[str, Entry] = {}
    try:
        with Path(path).open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None or tuple(reader.fieldnames) != FIELDS:
                raise PrepareError("Kopfzeile passt nicht: erwartet " + ", ".join(FIELDS) + ".")
            for line, raw in enumerate(reader, start=2):
                key = (raw.get("schluessel") or "").strip()
                if not key:
                    raise PrepareError(f"Zeile {line}: schluessel fehlt.")
                if key in entries:
                    raise PrepareError(f"Zeile {line}: schluessel {key!r} ist doppelt.")
                missing = [field for field in CITATION_FIELDS if not (raw.get(field) or "").strip()]
                if missing:
                    raise PrepareError(
                        f"Zeile {line} ({key}): Fundstelle fehlt ({', '.join(missing)})."
                    )
                value = number(raw.get("wert"), field="wert", line=line)
                entries[key] = Entry(
                    schluessel=key,
                    wert=value,
                    dokument=(raw["dokument"] or "").strip(),
                    abschnitt=(raw["abschnitt"] or "").strip(),
                    fundstelle=(raw["fundstelle"] or "").strip(),
                    zitat=(raw["zitat"] or "").strip(),
                )
    except OSError as exc:
        raise PrepareError(str(exc)) from exc

    missing_keys = [key for key in REQUIRED_KEYS if key not in entries]
    if missing_keys:
        raise PrepareError("Transkription unvollstaendig: " + ", ".join(missing_keys))
    return entries


def _value(entries: dict[str, Entry], key: str) -> float:
    return entries[key].wert


def check_transcription(entries: dict[str, Entry]) -> None:
    """Prueft die publizierten Axpo-Werte auf innere Konsistenz."""
    for key in ("anteil_wind_winter", "anteil_kern_winter", "anteil_pv_winter"):
        share = _value(entries, key)
        if not 0 < share < 1:
            raise PrepareError(f"{key} muss zwischen 0 und 1 liegen, ist {share}.")

    hydro_sum = _value(entries, "hydro_speicher_winter_twh") + _value(
        entries, "hydro_lauf_winter_twh"
    )
    if abs(hydro_sum - _value(entries, "hydro_winter_twh")) > 0.25:
        raise PrepareError(
            "Hydro-Aufteilung passt nicht zum gedruckten Segment: "
            f"{hydro_sum:.2f} statt {_value(entries, 'hydro_winter_twh'):.2f} TWh."
        )

    kern_bestand_lzb = _value(entries, "kern_bestand_lzb_winter_twh")
    domestic = (
        kern_bestand_lzb
        + _value(entries, "kern_neu_winter_twh")
        + _value(entries, "andere_winter_twh")
        + _value(entries, "gas_neu_winter_twh")
        + _value(entries, "hydro_speicher_winter_twh")
        + _value(entries, "hydro_lauf_winter_twh")
        + _value(entries, "wind_winter_twh")
        + _value(entries, "pv_winter_twh")
    )
    # Der publizierte Koexistenz-Balken (Folie 39) enthält 0 TWh Bestand. Die
    # Laufzeitverlängerung (Folie 42) kommt auf Nutzerentscheidung dazu; deshalb
    # wird die gedruckte Gesamtsaeule ohne den LZB-Zusatz geprueft.
    supply_base = domestic - kern_bestand_lzb + _value(entries, "importe_winter_twh")
    if abs(supply_base - _value(entries, "total_winter_twh")) > 0.25:
        raise PrepareError(
            "Winterbilanz ohne LZB passt nicht zur gedruckten Gesamtsaeule: "
            f"{supply_base:.2f} statt {_value(entries, 'total_winter_twh'):.2f} TWh."
        )

    if _value(entries, "hydro_lauf_jahr_twh") <= _value(entries, "hydro_lauf_winter_twh"):
        raise PrepareError("Laufwasser-Jahresmenge muss groesser als die Wintermenge sein.")


def season_days(zero_payload: dict[str, Any], season: str) -> int:
    meta = zero_payload.get("meta", {})
    days = meta.get("tage")
    if isinstance(days, int) and days > 0:
        return days
    return SEASON_DAYS[season]


def target_energies(entries: dict[str, Entry], season: str) -> dict[str, float]:
    """Halbjahres-Energie je Kategorie in TWh aus den Axpo-Werten."""
    kern_winter = _value(entries, "kern_bestand_lzb_winter_twh") + _value(
        entries, "kern_neu_winter_twh"
    )
    if season == "winter":
        return {
            "Kernkraft": kern_winter,
            "Thermisch": _value(entries, "andere_winter_twh")
            + _value(entries, "gas_neu_winter_twh"),
            "Laufwasserkraft": _value(entries, "hydro_lauf_winter_twh"),
            "Speicherwasserkraft": _value(entries, "hydro_speicher_winter_twh"),
            "Windkraft": _value(entries, "wind_winter_twh"),
            "Photovoltaik": _value(entries, "pv_winter_twh"),
        }
    return {
        "Kernkraft": kern_winter / _value(entries, "anteil_kern_winter") - kern_winter,
        "Thermisch": _value(entries, "andere_sommer_twh") + _value(entries, "gas_neu_sommer_twh"),
        "Laufwasserkraft": _value(entries, "hydro_lauf_jahr_twh")
        - _value(entries, "hydro_lauf_winter_twh"),
        "Speicherwasserkraft": _value(entries, "hydro_speicher_sommer_twh"),
        "Windkraft": _value(entries, "wind_winter_twh") / _value(entries, "anteil_wind_winter")
        - _value(entries, "wind_winter_twh"),
        "Photovoltaik": _value(entries, "pv_winter_twh") / _value(entries, "anteil_pv_winter")
        - _value(entries, "pv_winter_twh"),
    }


def scale_profile(shape: list[float], target_daily_gwh: float) -> list[float]:
    """Skaliert eine 24-Stunden-Form auf die gewuenschte Tagesenergie (GWh)."""
    if target_daily_gwh < 0:
        raise PrepareError("Tagesenergie darf nicht negativ sein.")
    total = sum(shape)
    if total <= 0:
        if target_daily_gwh == 0:
            return [0.0] * len(HOURS)
        # Dokumentierte Grundlast: keine Form in der Quelle (Kernkraft in ZERO Basis).
        return [round(target_daily_gwh / len(HOURS), ROUND_DIGITS)] * len(HOURS)
    factor = target_daily_gwh / total
    return [round(value * factor, ROUND_DIGITS) for value in shape]


def _shape(zero_payload: dict[str, Any], category: str) -> list[float]:
    reihen = zero_payload.get("reihen")
    if not isinstance(reihen, dict) or category not in reihen:
        raise PrepareError(f"ZERO-Basis-Form fuer {category} fehlt.")
    values = reihen[category]
    if not isinstance(values, list) or len(values) != len(HOURS):
        raise PrepareError(f"ZERO-Basis-Form fuer {category} hat nicht 24 Werte.")
    return [float(value) for value in values]


def build_dataset(
    zero_payload: dict[str, Any], entries: dict[str, Entry], season: str
) -> dict[str, Any]:
    """Baut eine validierte Datendatei nach docs/design.md (NFR-006)."""
    if season not in SEASONS:
        raise PrepareError(f"Unbekannte Jahreszeit: {season}")
    errors = validate(zero_payload)
    if errors:
        raise PrepareError("ZERO-Basis-Daten ungueltig: " + "; ".join(errors))
    check_transcription(entries)

    days = season_days(zero_payload, season)
    energies = target_energies(entries, season)
    target_daily = {
        category: round(energies[category] * 1000.0 / days, ROUND_DIGITS) for category in CATEGORIES
    }

    reihen: dict[str, list[float]] = {}
    for category in CATEGORIES:
        reihen[category] = scale_profile(_shape(zero_payload, category), target_daily[category])

    verbrauch = [
        round(float(value), ROUND_DIGITS) for value in zero_payload["reihen"]["Netzverbrauch"]
    ]
    if any(value < 0 for value in verbrauch):
        raise PrepareError("Netzverbrauch der ZERO-Basis ist negativ.")
    nettoimport = [
        round(
            verbrauch[hour] - sum(reihen[category][hour] for category in CATEGORIES),
            ROUND_DIGITS,
        )
        for hour in HOURS
    ]
    reihen["Netzverbrauch"] = verbrauch
    reihen["Nettoimport"] = nettoimport

    fundstellen = [
        {
            "schluessel": entry.schluessel,
            "dokument": entry.dokument,
            "abschnitt": entry.abschnitt,
            "fundstelle": entry.fundstelle,
            "zitat": entry.zitat,
        }
        for entry in entries.values()
    ]
    label = SEASON_LABEL[season]
    return {
        "meta": {
            "quelle": SOURCE,
            "quell_url": SYNTHESE_URL,
            "quell_urls": [SYNTHESE_URL, FACHANALYSE_URL],
            "abrufdatum": RETRIEVED,
            "szenario": SCENARIO,
            "saison": label,
            "saisonfenster": SCENARIO_2050_WINDOWS[season],
            "tage": days,
            "quell_dateien": [
                "data/raw/axpo_koexistenz_2050.csv",
                f"data/zero_basis_{season}.json",
            ],
            "herleitung": (
                "Stufe-2-Rezept: normalisierte Stundenform je Kategorie aus dem "
                f"ZERO-Basis-Szenariotag {label} (EP2050+), skaliert auf die "
                f"Axpo-Halbjahresenergie der Erzeugung von "
                f"{sum(energies.values()):.2f} TWh (Winter: transkribiert ohne "
                "Importe; Sommer: aus den Winterwerten und Winteranteilen "
                f"abgeleitet); Tagesenergie = Halbjahres-TWh × 1000 / {days} Tage. "
                "Kernkraft: 9 TWh neue Blöcke (Synthese Folie 39) plus 9 TWh "
                "verlängerte bestehende Werke (Synthese Folie 42, Laufzeit 80 Jahre "
                "für Gösgen und Leibstadt, Beznau stillgelegt) = 18 TWh im Winter; "
                "abweichend vom publizierten Koexistenz-Balken (0 TWh Bestand) auf "
                "Nutzerentscheidung vom 2026-12-01. Eine Kategorie (A-04); ZERO "
                "Basis enthält keine Kernkraft-Form, deshalb dokumentierte "
                "Grundlast. Netzverbrauch aus ZERO Basis; Nettoimport = Verbrauch − "
                "Produktion je Stunde."
            ),
            "fundstellen": fundstellen,
            "kategorien_mapping": {
                "Kernkraft": (
                    "Kernenergie Bestand LZB (9 TWh, Gösgen + Leibstadt) + Neue "
                    "Kernenergie (9 TWh, zwei AP1000-Blöcke) = eine Kategorie (A-04)"
                ),
                "Thermisch": "Andere (4 TWh) + Neue Gaskraftwerke (1 TWh)",
                "Laufwasserkraft": "Laufwasserkraft (Hydro-Anteil 5.45 TWh Winter)",
                "Speicherwasserkraft": "Speicherwasserkraft (Hydro-Anteil 10.4 TWh)",
                "Windkraft": "Wind",
                "Photovoltaik": "PV",
                "Netzverbrauch": "Netzverbrauch aus dem ZERO-Basis-Szenariotag",
                "Nettoimport": "Netzverbrauch − Summe Produktion (positiv = Import)",
            },
            "hinweise": [
                "Kernkraft: der publizierte Koexistenz-Balken 2050 enthält 9 TWh "
                "neue Kernenergie (zwei AP1000-Blöcke) und 0 TWh bestehende Werke. "
                "Auf Nutzerentscheidung vom 2026-12-01 ergänzen wir 9 TWh "
                "Laufzeitverlängerung der bestehenden Werke (Synthese Folie 42: "
                "Gösgen und Leibstadt, 80 Jahre; Beznau 2033 stillgelegt).",
                "Die Sommerwerte sind aus den publizierten Winterwerten und den "
                "Winteranteilen der Synthese abgeleitet; sie sind gerundete "
                "Rechnungen, keine zusätzlichen Stundenwerte.",
                "Szenarien aus verschiedenen Studien mit unterschiedlichen "
                "Annahmen, insbesondere beim Strombedarf (A-03); keine Vorhersage.",
                "Der Netzverbrauch stammt aus ZERO Basis; deshalb weicht der "
                "berechnete Nettoimport von Axpos publiziertem Winterwert ab "
                "(A-03). Der LZB-Zusatz senkt den Nettoimport um 9 TWh gegenüber "
                "dem publizierten Koexistenz-Balken.",
            ],
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
        },
        "stunden": list(HOURS),
        "reihen": reihen,
    }


def write_datasets(
    transcription_path: Path | str = TRANSCRIPTION,
    zero_paths: dict[str, Path] | None = None,
    out_dir: Path | str = DATA_DIR,
) -> list[Path]:
    """Schreibt je Jahreszeit eine Datendatei und gibt die Pfade zurueck."""
    entries = load_transcription(transcription_path)
    paths_in = ZERO_PATHS if zero_paths is None else zero_paths
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for season in SEASONS:
        try:
            zero_payload = json.loads(Path(paths_in[season]).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PrepareError(f"{paths_in[season]}: {exc}") from exc
        payload = build_dataset(zero_payload, entries, season)
        path = out / f"koexistenz_{season}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    transcription = Path(args[0]) if args else TRANSCRIPTION
    out_dir = Path(args[1]) if len(args) > 1 else DATA_DIR
    try:
        paths = write_datasets(transcription, out_dir=out_dir)
    except PrepareError as exc:
        print(exc, file=sys.stderr)
        return 1
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
