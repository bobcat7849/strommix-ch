"""Prepare: Axpo «Koexistenz» 2050 -> Szenariotage (FR-004, A-02 bis A-04, NFR-006).

Stufe-2-Rezept aus ``docs/design.md``: Form aus den EP2050+ ZERO-Basis-
Stundenwerten, Niveau aus den publizierten Axpo-Werten. Die transkribierte
Tabelle ``data/raw/axpo_koexistenz_2050.csv`` traegt je Zeile Dokument,
Abschnitt, Fundstelle und Zitat; eine Zeile ohne Fundstelle wird abgelehnt
(C-005). Es wird nichts aus Grafiken digitisiert.

Der Bestand/Neubau-Split folgt A-07: Anlagenpark 2024 gegen den publizierten
Axpo-Zubau (Synthese Folie 39); bei Kernkraft das Dreiband aus A-04/A-07. Die
Investitionskosten folgen A-08 (Axpo-Saetze 2025, EP2050+ nur wo Axpo keinen
Satz druckt).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.data_format import CATEGORIES, validate  # noqa: E402
from generators.prepare_common import (  # noqa: E402
    ANLAGENPARK,
    CITATION_FIELDS,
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
    read_rows,
    share_split,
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
SZENARIO_KUERZEL = "mit"

FIELDS = (
    "schluessel",
    "wert",
    "dokument",
    "abschnitt",
    "fundstelle",
    "zitat",
)
HOURS = hours()
SEASON_DAYS = {"sommer": 183, "winter": 182}
SEASON_LABEL = {"sommer": "Sommer", "winter": "Winter"}

# Kernkraft-Dreiband nach A-04/A-07: Beznau-Kompensation (3 TWh Winter) und
# restliche AP1000-Leistung (6 TWh Winter), beide konstant über 24 Stunden.
ERSATZBAU_GW = 0.69
NEUBAU_KERN_GW = 1.37
KERN_SOCKEL_GW = ERSATZBAU_GW + NEUBAU_KERN_GW

# Publizierter Axpo-Zubau 2025 bis 2050 je Kategorie (Synthese Folie 39).
ZUBAU_KEYS = {
    "Thermisch": "zubau_gas_gw",
    "Windkraft": "zubau_wind_gw",
    "Photovoltaik": "zubau_pv_gw",
}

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
    "zubau_wind_gw",
    "zubau_pv_gw",
    "zubau_gas_gw",
    "zubau_kern_gw",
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

    def citation(self) -> dict[str, str]:
        return {
            "dokument": self.dokument,
            "abschnitt": self.abschnitt,
            "fundstelle": self.fundstelle,
            "zitat": self.zitat,
        }


def load_transcription(path: Path | str = TRANSCRIPTION) -> dict[str, Entry]:
    """Liest die Tabelle und lehnt Zeilen ohne Fundstelle ab (C-005)."""
    entries: dict[str, Entry] = {}
    for row in read_rows(
        path,
        fields=FIELDS,
        citation_fields=CITATION_FIELDS,
        label_field="schluessel",
    ):
        key = row.values["schluessel"]
        if not key:
            raise PrepareError(f"Zeile {row.line}: schluessel fehlt.")
        if key in entries:
            raise PrepareError(f"Zeile {row.line}: schluessel {key!r} ist doppelt.")
        entries[key] = Entry(
            schluessel=key,
            wert=number(row.values.get("wert"), field="wert", line=row.line),
            dokument=row.values["dokument"],
            abschnitt=row.values["abschnitt"],
            fundstelle=row.values["fundstelle"],
            zitat=row.values["zitat"],
        )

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

    if _value(entries, "zubau_kern_gw") <= 0:
        raise PrepareError("Der publizierte Kernkraft-Zubau muss groesser null sein.")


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


def nuclear_split(series: list[float], entries: dict[str, Entry]) -> dict[str, Any]:
    """Kernkraft-Dreiband: Bestand = Rest, Ersatzbau und Neubau konstant (A-04)."""
    if len(set(series)) != 1:
        raise PrepareError("Kernkraft-Serie muss fuer das Dreiband konstant sein.")
    level = round(series[0], ROUND_DIGITS)
    bestand_level = round(level - KERN_SOCKEL_GW, ROUND_DIGITS)
    if bestand_level < 0:
        raise PrepareError(
            "Kernkraft-Serie "
            f"{level:.3f} GW liegt unter Ersatzbau plus Neubau ({KERN_SOCKEL_GW:.2f} GW); "
            "der Bestand waere negativ."
        )
    bestand = [bestand_level] * len(series)
    ersatzbau = [ERSATZBAU_GW] * len(series)
    neubau = [NEUBAU_KERN_GW] * len(series)
    herleitung = (
        f"Kernkraft-Dreiband (A-04, A-07): Ersatzbau {ERSATZBAU_GW:.2f} GW "
        "(Beznau-Kompensation, 3 TWh Winter) und Neubau "
        f"{NEUBAU_KERN_GW:.2f} GW (restliche AP1000-Leistung, 6 TWh Winter) konstant "
        f"über 24 Stunden; Bestand = Szenariotag-Leistung {level:.3f} GW − "
        f"{KERN_SOCKEL_GW:.2f} GW = {bestand_level:.3f} GW (Laufzeitverlängerung Gösgen "
        "und Leibstadt, rund 9 TWh Winter)."
    )
    return {
        "bestand_gw": bestand_level,
        "neubau_gw": NEUBAU_KERN_GW,
        "ersatzbau_gw": ERSATZBAU_GW,
        "reihen": {"bestand": bestand, "ersatzbau": ersatzbau, "neubau": neubau},
        "herleitung": herleitung,
        "fundstellen": [
            entries["kern_bestand_lzb_winter_twh"].citation(),
            entries["kern_neu_winter_twh"].citation(),
            entries["zubau_kern_gw"].citation(),
        ],
    }


def category_split(
    category: str,
    series: list[float],
    park: AnlagenparkRow,
    entries: dict[str, Entry],
) -> dict[str, Any]:
    """Split einer Nicht-Kernkraft-Kategorie nach dem publizierten Axpo-Zubau."""
    key = ZUBAU_KEYS.get(category)
    if key is None:
        zubau = 0.0
        herleitung = (
            "Axpo publiziert keinen Wasserkraft-Zubau (Synthese Folie 39 nennt nur "
            "Wind, PV, Gas und Kern); Anlagenpark 2024 "
            f"{park.gw:.3f} GW ≥ Szenariokapazität, deshalb alles Bestand (A-07)."
        )
        fundstellen = [park.citation()]
    else:
        zubau = _value(entries, key)
        herleitung = (
            f"Bestand = Anlagenpark 2024 {park.gw:.3f} GW; Neubau = publizierter "
            f"Axpo-Zubau 2025 bis 2050 {zubau:.3f} GW (Synthese Folie 39); Bestand-Anteil "
            f"{park.gw / (park.gw + zubau):.3f} als konstanter Kapazitätsanteil je Stunde "
            "(A-07)."
        )
        fundstellen = [park.citation(), entries[key].citation()]
    bestand, neubau = share_split(series, park.gw, zubau)
    entry: dict[str, Any] = {
        "bestand_gw": round(park.gw, ROUND_DIGITS),
        "neubau_gw": round(zubau, ROUND_DIGITS),
        "reihen": {"bestand": bestand, "neubau": neubau},
        "herleitung": herleitung,
        "fundstellen": fundstellen,
    }
    if zubau <= 0:
        entry["hinweis"] = "Alles Bestand: kein publizierter Zubau, Neubau 0 (A-07)."
    return entry


def build_split(
    reihen: Mapping[str, list[float]],
    park: Mapping[str, AnlagenparkRow],
    entries: dict[str, Entry],
) -> dict[str, dict[str, Any]]:
    """Split je Kategorie: Anlagenpark 2024, Axpo-Zubau, Kernkraft-Dreiband."""
    missing = [category for category in CATEGORIES if category not in park]
    if missing:
        raise PrepareError("Anlagenpark unvollstaendig: " + ", ".join(missing))
    split: dict[str, dict[str, Any]] = {}
    for category in CATEGORIES:
        if category == "Kernkraft":
            split[category] = nuclear_split(reihen[category], entries)
        else:
            split[category] = category_split(category, reihen[category], park[category], entries)
    return split


def build_dataset(
    zero_payload: dict[str, Any],
    entries: dict[str, Entry],
    season: str,
    *,
    park: Mapping[str, AnlagenparkRow],
    costs: dict[tuple[str, str], Kostensatz],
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

    split = build_split(reihen, park, entries)
    neubau = {category: entry["neubau_gw"] for category, entry in split.items()}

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
                "data/raw/anlagenpark_2024.csv",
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
                "Produktion je Stunde. Bestand/Neubau nach A-07: Bestand = "
                "Anlagenpark 2024 (data/raw/anlagenpark_2024.csv), Neubau = "
                "publizierter Axpo-Zubau 2025 bis 2050 (Synthese Folie 39); "
                "Kernkraft als Dreiband nach A-04."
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
                "Bestand/Neubau: Anlagenpark 2024 gegen den publizierten Axpo-Zubau "
                "2025 bis 2050 (Synthese Folie 39: Wind +2.5 GW, PV +16.8 GW, Gas "
                "+0.4 GW, Kern +2.2 GW); Wasserkraft ohne publizierten Zubau, "
                "deshalb alles Bestand (A-07).",
                "Kernkraft-Teilbänder: Bestand = Laufzeitverlängerung, Ersatzbau "
                "0.69 GW (Beznau-Kompensation) und Neubau 1.37 GW (restliche "
                "AP1000-Leistung) konstant über 24 Stunden (A-04, A-07).",
            ],
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
        },
        "stunden": list(HOURS),
        "reihen": reihen,
        "bestand_neubau": split,
        "investitionskosten": kosten_block(costs, SZENARIO_KUERZEL, neubau),
    }


def write_datasets(
    transcription_path: Path | str = TRANSCRIPTION,
    zero_paths: dict[str, Path] | None = None,
    out_dir: Path | str = DATA_DIR,
    *,
    park_path: Path | str = ANLAGENPARK,
    cost_path: Path | str = KOSTENSAETZE,
) -> list[Path]:
    """Schreibt je Jahreszeit eine Datendatei und gibt die Pfade zurueck."""
    entries = load_transcription(transcription_path)
    park = load_anlagenpark(park_path)
    costs = load_investitionskosten(cost_path)
    paths_in = ZERO_PATHS if zero_paths is None else zero_paths
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for season in SEASONS:
        try:
            zero_payload = json.loads(Path(paths_in[season]).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PrepareError(f"{paths_in[season]}: {exc}") from exc
        payload = build_dataset(zero_payload, entries, season, park=park, costs=costs)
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
