"""Rohdaten-Auszüge -> Diagramm-Datendateien der Referenztage (FR-002, A-01).

Zwei Quellen je Tag:

* Swissgrid Energieübersicht Schweiz (Viertelstundenwerte, kWh): Netzverbrauch
  und Import/Export. Nettoimport = Import - Export (FR-006).
* energy-charts.info (Stundenwerte, MW): Produktion nach Erzeugungsart. Die
  Swissgrid-Energieübersicht führt die Produktion nur als Summe, deshalb
  liefert energy-charts die Aufteilung (C-005 erlaubt die Ausweichoption).

Der Netzverbrauch nach Glossar enthält Pumpstrom, Eigenbedarf und
Netzverluste bereits; Pumpstrom wird deshalb nicht ein zweites Mal addiert.
Turbinieren der Pumpspeicher zählt zu Speicherwasserkraft (Glossar).

Das Skript liest nur die committeten Rohdaten-Auszüge unter ``data/raw`` und
schreibt ``data/heute_sommer.json`` bzw. ``data/heute_winter.json``.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.data_format import CATEGORIES, validate  # noqa: E402
from generators.prepare_common import BESTAND_HINWEIS, PrepareError, number  # noqa: E402

ABRUF_DATUM = "2026-11-30"

SWISSGRID_FIELDS = ("Zeitstempel", "Verbrauch_kWh", "Import_kWh", "Export_kWh")

SWISSGRID_URL = (
    "https://www.swissgrid.ch/dam/jcr:4d4ca899-395d-4d3d-9958-5ace16ecbfbf/"
    "EnergieUebersichtCH-2024.xlsx"
)

# Referenztage nach A-01: normaler Werktag, kein Feiertag, keine
# Zeitumstellung, keine Extremwetterlage, vollständige 24 Stundenwerte. Die
# Wahl ist im Ticket #3 begründet; beide Tage liegen beim Tagesverbrauch auf
# dem Median der Werktage ihrer Jahreszeit.
REFERENZTAGE = {
    "sommer": "2024-08-20",
    "winter": "2024-01-23",
}

EC_SERIES = (
    "nuclear",
    "hydro_run_of_river",
    "hydro_water_reservoir",
    "hydro_pumped_storage",
    "others",
    "wind_onshore",
    "solar",
)

EC_TO_CATEGORY = {
    "nuclear": "Kernkraft",
    "others": "Thermisch",
    "hydro_run_of_river": "Laufwasserkraft",
    "wind_onshore": "Windkraft",
    "solar": "Photovoltaik",
}

KATEGORIEN_MAPPING = {
    "Kernkraft": "nuclear",
    "Thermisch": "others (übrige thermische Erzeugung, vor allem KVA und Gaskraftwerke)",
    "Laufwasserkraft": "hydro_run_of_river",
    "Speicherwasserkraft": "hydro_water_reservoir + hydro_pumped_storage (Turbinieren)",
    "Windkraft": "wind_onshore",
    "Photovoltaik": "solar (Erwartungswerte)",
    "Netzverbrauch": "Swissgrid Energieübersicht, Verbrauch",
    "Nettoimport": "Swissgrid Energieübersicht, Import − Export",
}

PV_HINWEIS = (
    "Photovoltaik: Erwartungswerte (Modellschätzung für dezentrale Anlagen), keine Messwerte."
)
NETTOIMPORT_HINWEIS = "Nettoimport = Import - Export; negative Werte bedeuten Exportüberschuss."
PUMP_HINWEIS = (
    "Pumpspeicher: Turbinieren zählt zu Speicherwasserkraft; Pumpstrom ist im "
    "Netzverbrauch enthalten."
)


def _gw(megawatt: float) -> float:
    """MW -> GW, gerundet auf 1 MW (0,001 GW)."""
    rounded = round(megawatt / 1000.0, 3)
    return 0.0 if rounded == 0 else rounded


def split_pumped_storage(value_mw: float) -> tuple[float, float]:
    """Trennt Pumpspeicher-Leistung in (Turbinieren, Pumpstrom), beide >= 0."""
    if value_mw >= 0:
        return value_mw, 0.0
    return 0.0, -value_mw


def load_swissgrid(path: Path | str, day: date) -> dict[str, list[float]]:
    """Liest den Viertelstunden-Auszug und mittelt ihn je Stunde in MW."""
    name = Path(path).name
    buckets: dict[str, list[list[float]]] = {
        "verbrauch": [[] for _ in range(24)],
        "import": [[] for _ in range(24)],
        "export": [[] for _ in range(24)],
    }
    try:
        with Path(path).open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=";")
            if reader.fieldnames is None or tuple(reader.fieldnames) != SWISSGRID_FIELDS:
                raise PrepareError(
                    f"{name}: Kopfzeile passt nicht: erwartet " + ", ".join(SWISSGRID_FIELDS) + "."
                )
            for line, row in enumerate(reader, start=2):
                try:
                    end = datetime.strptime(row["Zeitstempel"] or "", "%d.%m.%Y %H:%M")
                except ValueError as exc:
                    raise PrepareError(f"{name}: Zeile {line}: Zeitstempel ungueltig.") from exc
                try:
                    verbrauch = number(
                        row["Verbrauch_kWh"], field="Verbrauch_kWh", line=line, allow_negative=True
                    )
                    import_kwh = number(
                        row["Import_kWh"], field="Import_kWh", line=line, allow_negative=True
                    )
                    export_kwh = number(
                        row["Export_kWh"], field="Export_kWh", line=line, allow_negative=True
                    )
                except PrepareError as exc:
                    raise PrepareError(f"{name}: {exc}") from exc
                start = end - timedelta(minutes=15)
                if start.date() != day:
                    continue
                hour = start.hour
                buckets["verbrauch"][hour].append(verbrauch)
                buckets["import"][hour].append(import_kwh)
                buckets["export"][hour].append(export_kwh)
    except OSError as exc:
        raise PrepareError(f"{name}: {exc}") from exc

    result: dict[str, list[float]] = {}
    for series, quarters_by_hour in buckets.items():
        values: list[float] = []
        for hour, quarters in enumerate(quarters_by_hour):
            if len(quarters) != 4:
                raise PrepareError(
                    f"{name}: Stunde {hour} hat {len(quarters)} Viertelstundenwerte statt 4."
                )
            # Summe der vier kWh-Werte einer Stunde / 1000 = mittlere MW.
            values.append(sum(quarters) / 1000.0)
        result[series] = values
    return result


def load_energy_charts(path: Path | str, day: date) -> dict[str, list[float]]:
    """Liest die Stundenwerte der Produktionsreihen in MW."""
    name = Path(path).name
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PrepareError(f"{name}: {exc}") from exc

    values: dict[str, list[float | None]] = {series: [None] * 24 for series in EC_SERIES}
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list):
        raise PrepareError(f"{name}: Daten-Objekt fehlt oder ist keine Liste.")
    for entry, row in enumerate(data, start=1):
        if not isinstance(row, dict):
            raise PrepareError(f"{name}: Eintrag {entry}: Daten/Werte-Objekt fehlt.")
        raw_timestamp = row.get("timestamp")
        if not isinstance(raw_timestamp, str) or not raw_timestamp:
            raise PrepareError(f"{name}: Eintrag {entry}: Zeitstempel fehlt.")
        try:
            timestamp = datetime.fromisoformat(raw_timestamp)
        except ValueError as exc:
            raise PrepareError(f"{name}: Eintrag {entry}: Zeitstempel ungueltig.") from exc
        if timestamp.date() != day:
            continue
        row_values = row.get("values")
        if not isinstance(row_values, dict):
            raise PrepareError(f"{name}: Eintrag {entry}: Daten/Werte-Objekt fehlt.")
        for series in EC_SERIES:
            raw = row_values.get(series)
            if raw is None:
                raise PrepareError(f"{name}: Eintrag {entry}, Reihe {series}: Wert fehlt.")
            try:
                value = float(raw)
            except (TypeError, ValueError) as exc:
                raise PrepareError(
                    f"{name}: Eintrag {entry}, Reihe {series}: keine Zahl: {raw!r}"
                ) from exc
            if not math.isfinite(value):
                raise PrepareError(
                    f"{name}: Eintrag {entry}, Reihe {series}: Wert ist nicht endlich."
                )
            values[series][timestamp.hour] = value

    result: dict[str, list[float]] = {}
    for series, hours in values.items():
        if any(value is None for value in hours):
            raise PrepareError(f"{name}: Reihe {series} hat keine 24 Stundenwerte.")
        result[series] = [float(value) for value in hours if value is not None]
    return result


def prepare_day(
    swissgrid_path: Path | str,
    energy_charts_path: Path | str,
    *,
    referenztag: date,
    quelle: str,
    quell_url: str,
    abrufdatum: str,
    herleitung: str,
    hinweise: list[str],
) -> dict[str, Any]:
    """Baut eine Datendatei nach dem Format aus ``docs/design.md``."""
    swissgrid = load_swissgrid(swissgrid_path, referenztag)
    energy_charts = load_energy_charts(energy_charts_path, referenztag)

    # Turbinieren je Stunde auf Speicherwasserkraft legen; Pumpstrom ist im
    # Swissgrid-Netzverbrauch bereits enthalten (Glossar).
    speicher = []
    for hour in range(24):
        turbine, _pumpstrom = split_pumped_storage(energy_charts["hydro_pumped_storage"][hour])
        speicher.append(energy_charts["hydro_water_reservoir"][hour] + turbine)

    reihen: dict[str, list[float]] = {}
    for series, category in EC_TO_CATEGORY.items():
        reihen[category] = [_gw(value) for value in energy_charts[series]]
    reihen["Speicherwasserkraft"] = [_gw(value) for value in speicher]
    reihen["Netzverbrauch"] = [_gw(value) for value in swissgrid["verbrauch"]]
    reihen["Nettoimport"] = [
        _gw(import_mw - export_mw)
        for import_mw, export_mw in zip(swissgrid["import"], swissgrid["export"], strict=True)
    ]

    payload: dict[str, Any] = {
        "meta": {
            "quelle": quelle,
            "quell_url": quell_url,
            "abrufdatum": abrufdatum,
            "referenztag": referenztag.isoformat(),
            "herleitung": herleitung,
            "hinweise": hinweise,
            "kategorien_mapping": dict(KATEGORIEN_MAPPING),
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
        },
        "stunden": list(range(24)),
        "reihen": {name: reihen[name] for name in (*CATEGORIES, "Netzverbrauch", "Nettoimport")},
    }

    errors = validate(payload)
    if errors:
        raise PrepareError("; ".join(errors))
    return payload


def _quell_url(season: str) -> str:
    day = REFERENZTAGE[season]
    start = date.fromisoformat(day)
    end = start + timedelta(days=1)
    api = (
        "https://api.energy-charts.info/v2/public_power"
        f"?country=ch&start={start.isoformat()}&end={end.isoformat()}"
    )
    return f"{SWISSGRID_URL} | {api}"


def _herleitung(season: str, day: str) -> str:
    label = "Sommertag" if season == "sommer" else "Wintertag"
    monat = "Juli/August" if season == "sommer" else "Januar"
    return (
        f"Referenztag {day} ({label}, Werktag): kein Feiertag, keine "
        "Zeitumstellung, keine Extremwetterlage, 96 vollständige "
        f"Viertelstundenwerte; Tagesverbrauch auf dem Median der Werktage "
        f"{monat} 2024. Netzverbrauch und Import/Export aus der Swissgrid "
        "Energieübersicht, Produktion nach Erzeugungsart aus energy-charts.info."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "season", nargs="?", choices=tuple(REFERENZTAGE), help="nur eine Jahreszeit"
    )
    parser.add_argument("--raw-dir", default=str(ROOT / "data" / "raw"))
    parser.add_argument("--out-dir", default=str(ROOT / "data"))
    parser.add_argument("--abrufdatum", default=ABRUF_DATUM)
    args = parser.parse_args(argv)

    seasons = [args.season] if args.season else list(REFERENZTAGE)
    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        for season in seasons:
            day_text = REFERENZTAGE[season]
            day = date.fromisoformat(day_text)
            payload = prepare_day(
                raw_dir / f"swissgrid_heute_{season}.csv",
                raw_dir / f"energy_charts_heute_{season}.json",
                referenztag=day,
                quelle=(
                    "Swissgrid Energieübersicht Schweiz (Netzverbrauch, Import, "
                    "Export); energy-charts.info (Produktion nach Erzeugungsart)"
                ),
                quell_url=_quell_url(season),
                abrufdatum=args.abrufdatum,
                herleitung=_herleitung(season, day_text),
                hinweise=[PV_HINWEIS, NETTOIMPORT_HINWEIS, PUMP_HINWEIS, BESTAND_HINWEIS],
            )
            target = out_dir / f"heute_{season}.json"
            target.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(target)
    except PrepareError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
