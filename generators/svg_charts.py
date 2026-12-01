"""Diagrammgenerator: Datendatei -> barrierefreies, responsives SVG.

Der Generator kennt die Palette, die Muster und die Kategorienreihenfolge je
genau einmal; alle Diagramme erben diese Definition (FR-005, NFR-004). Er nimmt
nur Datendateien, die ``generators.data_format`` akzeptiert (AC 4, NFR-006).
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from generators.data_format import CATEGORIES, DataError, validate

# Geometrie: 640 x 620 entspricht bei 320 px Breite 310 px Hoehe (NFR-003).
WIDTH = 640
HEIGHT = 620
PLOT_LEFT = 72
PLOT_RIGHT = 616
PLOT_TOP = 24
PLOT_BOTTOM = 336
STRIP_TOP = 368
STRIP_BOTTOM = 472
STRIP_ZERO = (STRIP_TOP + STRIP_BOTTOM) / 2
X_LABEL_Y = 500
LEGEND_ROWS = (516, 540, 564, 588)
PARTIAL_LEGEND_Y = 610
PARTIAL_SWATCH_Y = 595
PARTIAL_SWATCH_SIZE = 16
PARTIAL_PATTERN_SIZE = 14
MIN_FONT_SIZE = 20
NETZVERBRAUCH_STROKE_WIDTH = 3
AREA_STROKE_WIDTH = 1.5

# Seitentext und Hintergrund nach design.md.
TEXT_COLOR = "#1A1A1A"
BACKGROUND_COLOR = "#FFFFFF"

# Zentrale Definition (FR-005, NFR-004): je Kategorie genau ein Eintrag.
PALETTE: dict[str, dict[str, str]] = {
    "Kernkraft": {"fill": "#0072B2", "label": BACKGROUND_COLOR},
    "Thermisch": {"fill": "#D55E00", "label": TEXT_COLOR},
    "Laufwasserkraft": {"fill": "#56B4E9", "label": TEXT_COLOR},
    "Speicherwasserkraft": {"fill": "#009E73", "label": TEXT_COLOR},
    "Windkraft": {"fill": "#8C8C8C", "label": TEXT_COLOR},
    "Photovoltaik": {"fill": "#F0E442", "label": TEXT_COLOR},
    "Netzverbrauch": {"stroke": TEXT_COLOR},
    "Nettoimport": {"fill": "#4D4D4D"},
}

# Muster zusaetzlich zur Farbe (NFR-004); None heisst "keine".
PATTERNS: dict[str, str | None] = {
    "Kernkraft": "horizontal",
    "Thermisch": "dots",
    "Laufwasserkraft": None,
    "Speicherwasserkraft": "diagonal_up",
    "Windkraft": "diagonal_down",
    "Photovoltaik": "vertical",
}

# Aufhellung als feste 55-%-Weiss-Mischung je Kategorie (Design, kein
# fill-opacity): dieselbe Kategoriefarbe, opak als Untergrund des Teilbands.
LIGHTENED: dict[str, str] = {
    "Kernkraft": "#8CC0DC",
    "Thermisch": "#ECB78C",
    "Laufwasserkraft": "#B3DDF5",
    "Speicherwasserkraft": "#8CD3C0",
    "Windkraft": "#CBCBCB",
    "Photovoltaik": "#F8F3AA",
}

# Teilbaender je Kategorie, unten nach oben (FR-011, A-04). Nur Kernkraft im
# "mit"-Szenario kennt ersatzbau; sonst fehlt die Reihe einfach.
PARTIAL_ORDER = ("bestand", "ersatzbau", "neubau")
PARTIAL_LABELS = {"bestand": "Bestand", "ersatzbau": "Ersatzbau", "neubau": "Neubau"}
# Neutralgraue Beispielschwabe der Teilband-Legende (Design, Abschnitt #7).
NEUTRAL_GREY = PALETTE["Windkraft"]["fill"]
PARTIAL_EXAMPLE_FILL = LIGHTENED["Windkraft"]


def stack_bands(reihen: Mapping[str, Sequence[float]]) -> list[list[tuple[float, float]]]:
    """Bänder je Stunde: (untere Kante, obere Kante) in GW, unten nach oben."""
    bands: list[list[tuple[float, float]]] = []
    for hour in range(24):
        bottom = 0.0
        hour_bands: list[tuple[float, float]] = []
        for category in CATEGORIES:
            top = bottom + float(reihen[category][hour])
            hour_bands.append((bottom, top))
            bottom = top
        bands.append(hour_bands)
    return bands


def stack_partial_bands(
    reihen: Mapping[str, Sequence[float]],
    split: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, list[tuple[str, float, float]]]]:
    """Teilbaender je Stunde: (Zustand, untere Kante, obere Kante), unten nach oben.

    Der Split aendert keine Kategoriesumme: das erste Teilband startet an der
    unteren Kante des Kategorienschlitzes, das letzte endet an seiner oberen
    Kante. Nullreihen (kein Bestand/Neubau/Ersatzbau in dieser Kategorie)
    entfallen, damit kein degenerierter Pfad entsteht (FR-011, A-07).
    """
    stacked = stack_bands(reihen)
    result: list[dict[str, list[tuple[str, float, float]]]] = []
    for hour in range(24):
        per_category: dict[str, list[tuple[str, float, float]]] = {}
        for index, category in enumerate(CATEGORIES):
            lower, upper = stacked[hour][index]
            entry = split.get(category)
            if entry is None:
                per_category[category] = [("bestand", lower, upper)]
                continue
            rows = entry["reihen"]
            bands: list[tuple[str, float, float]] = []
            bottom = lower
            for band in PARTIAL_ORDER:
                values = rows.get(band)
                if values is None or not any(float(value) > 0 for value in values):
                    continue
                top = bottom + float(values[hour])
                bands.append((band, bottom, top))
                bottom = top
            per_category[category] = bands
        result.append(per_category)
    return result


def season_y_max(datasets: Iterable[Mapping[str, Any]]) -> float:
    """Gemeinsames, aufgerundetes y-Maximum einer Jahreszeit (FR-005)."""
    peak = 0.0
    for data in datasets:
        reihen = data["reihen"]
        for hour in range(24):
            stacked = sum(float(reihen[category][hour]) for category in CATEGORIES)
            peak = max(peak, stacked, float(reihen["Netzverbrauch"][hour]))
    if peak <= 0:
        raise DataError("Kein positiver Leistungswert in den Daten.")
    return float(math.ceil(peak))


def _x(hour: float) -> float:
    return PLOT_LEFT + (PLOT_RIGHT - PLOT_LEFT) * hour / 24


def _y(value: float, y_max: float) -> float:
    return PLOT_BOTTOM - (PLOT_BOTTOM - PLOT_TOP) * value / y_max


def _points(path: Sequence[tuple[float, float]]) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in path)


def _number(value: float) -> str:
    return f"{value:g}"


def _add_text(
    parent: ET.Element,
    text: str,
    *,
    x: float,
    y: float,
    anchor: str = "start",
    color: str = TEXT_COLOR,
    extra: dict[str, str] | None = None,
) -> ET.Element:
    attributes = {
        "x": f"{x:.2f}",
        "y": f"{y:.2f}",
        "font-size": str(MIN_FONT_SIZE),
        "font-family": "system-ui, sans-serif",
        "fill": color,
        "text-anchor": anchor,
    }
    if extra:
        attributes.update(extra)
    element = ET.SubElement(parent, "text", attributes)
    element.text = text
    return element


def _add_split_patterns(defs: ET.Element) -> None:
    """Genau zwei Teilbandmuster, ueber alle Kategorien gleich (Design, #7).

    Die Muster tragen nur das Motiv; den kategorieeigenen Aufhellungston legt
    der Generator als opake Untergrundflaeche darunter. So bleibt ein Muster
    fuer alle Kategorien nutzbar, ohne Transparenz (kein fill-opacity).
    """
    neubau = ET.SubElement(
        defs,
        "pattern",
        {
            "id": "muster-neubau",
            "width": str(PARTIAL_PATTERN_SIZE),
            "height": str(PARTIAL_PATTERN_SIZE),
            "patternUnits": "userSpaceOnUse",
        },
    )
    for x1, y1, x2, y2 in (
        (0, 0, PARTIAL_PATTERN_SIZE, PARTIAL_PATTERN_SIZE),
        (0, PARTIAL_PATTERN_SIZE, PARTIAL_PATTERN_SIZE, 0),
    ):
        ET.SubElement(
            neubau,
            "line",
            {
                "x1": str(x1),
                "y1": str(y1),
                "x2": str(x2),
                "y2": str(y2),
                "stroke": TEXT_COLOR,
                "stroke-width": "2",
            },
        )
    ersatzbau = ET.SubElement(
        defs,
        "pattern",
        {
            "id": "muster-ersatzbau",
            "width": str(PARTIAL_PATTERN_SIZE),
            "height": str(PARTIAL_PATTERN_SIZE),
            "patternUnits": "userSpaceOnUse",
        },
    )
    ET.SubElement(
        ersatzbau,
        "circle",
        {
            "cx": str(PARTIAL_PATTERN_SIZE / 2),
            "cy": str(PARTIAL_PATTERN_SIZE / 2),
            "r": "3",
            "fill": TEXT_COLOR,
        },
    )


def _add_patterns(defs: ET.Element, *, split: bool = False) -> None:
    for category in CATEGORIES:
        kind = PATTERNS[category]
        if kind is None:
            continue
        pattern = ET.SubElement(
            defs,
            "pattern",
            {
                "id": f"muster-{category}",
                "width": "10",
                "height": "10",
                "patternUnits": "userSpaceOnUse",
            },
        )
        ET.SubElement(
            pattern,
            "rect",
            {"width": "10", "height": "10", "fill": PALETTE[category]["fill"]},
        )
        stroke = PALETTE[category]["label"]
        if kind == "horizontal":
            ET.SubElement(
                pattern, "line", {"x1": "0", "y1": "5", "x2": "10", "y2": "5", "stroke": stroke}
            )
        elif kind == "dots":
            ET.SubElement(pattern, "circle", {"cx": "5", "cy": "5", "r": "2", "fill": stroke})
        elif kind == "diagonal_up":
            ET.SubElement(
                pattern, "line", {"x1": "0", "y1": "10", "x2": "10", "y2": "0", "stroke": stroke}
            )
        elif kind == "diagonal_down":
            ET.SubElement(
                pattern, "line", {"x1": "0", "y1": "0", "x2": "10", "y2": "10", "stroke": stroke}
            )
        elif kind == "vertical":
            ET.SubElement(
                pattern, "line", {"x1": "5", "y1": "0", "x2": "5", "y2": "10", "stroke": stroke}
            )
    if split:
        _add_split_patterns(defs)


def _area_path(lower: Sequence[float], upper: Sequence[float], y_max: float) -> str:
    top = [(_x(hour), _y(upper[hour], y_max)) for hour in range(24)]
    top.append((_x(24), _y(upper[23], y_max)))
    bottom = [(_x(hour), _y(lower[hour], y_max)) for hour in range(24)]
    bottom.append((_x(24), _y(lower[23], y_max)))
    points = top + list(reversed(bottom))
    return "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in points) + " Z"


def _add_axes(root: ET.Element, y_max: float) -> None:
    grid = ET.SubElement(root, "g", {"class": "grid"})
    for fraction in (0.0, 0.5, 1.0):
        value = y_max * fraction
        y = _y(value, y_max)
        ET.SubElement(
            grid,
            "line",
            {
                "x1": str(PLOT_LEFT),
                "y1": f"{y:.2f}",
                "x2": str(PLOT_RIGHT),
                "y2": f"{y:.2f}",
                "stroke": "#CCCCCC",
                "stroke-width": "1",
            },
        )
        _add_text(
            grid,
            _number(value),
            x=PLOT_LEFT - 8,
            y=y,
            anchor="end",
            extra={"dominant-baseline": "middle"},
        )

    axis = ET.SubElement(root, "g", {"class": "x-axis"})
    for hour in (0, 6, 12, 18, 24):
        _add_text(axis, str(hour), x=_x(hour), y=X_LABEL_Y, anchor="middle")
    _add_text(root, "Leistung (GW)", x=PLOT_LEFT, y=PLOT_TOP - 4, anchor="start")


def _category_fill(category: str) -> str:
    """Unveraenderte Bestand-Kodierung: Grundton plus Kategorienmuster (FR-005)."""
    return PALETTE[category]["fill"] if PATTERNS[category] is None else f"url(#muster-{category})"


def _add_band(
    parent: ET.Element,
    category: str,
    band: str,
    lower: Sequence[float],
    upper: Sequence[float],
    y_max: float,
) -> None:
    path = _area_path(lower, upper, y_max)
    if band == "bestand":
        ET.SubElement(
            parent,
            "path",
            {
                "class": f"area area-{category} band-bestand",
                "data-category": category,
                "data-band": band,
                "d": path,
                "fill": _category_fill(category),
                "stroke": TEXT_COLOR,
                "stroke-width": str(AREA_STROKE_WIDTH),
            },
        )
        return
    # Aufhellung opak als Untergrund (kein fill-opacity); das gemeinsame Muster
    # legt eine <use>-Kopie derselben Geometrie darueber. So bleibt ein Pfad
    # je Teilband im Dokument, das Muster braucht keine sechs Varianten.
    group = ET.SubElement(
        parent,
        "g",
        {
            "class": f"band band-{band} band-fill",
            "data-category": category,
            "data-band": band,
            "fill": LIGHTENED[category],
        },
    )
    ET.SubElement(
        group,
        "path",
        {
            "class": f"area area-{category} band-{band} band-shape",
            "data-category": category,
            "data-band": band,
            "id": f"band-{category}-{band}",
            "d": path,
            # Teilbandgrenzen wie Kategoriengrenzen (Design, #7).
            "stroke": TEXT_COLOR,
            "stroke-width": str(AREA_STROKE_WIDTH),
        },
    )
    ET.SubElement(
        parent,
        "use",
        {
            "class": f"area area-{category} band-{band} band-motif",
            "data-category": category,
            "data-band": band,
            "href": f"#band-{category}-{band}",
            "fill": f"url(#muster-{band})",
            # Teilbandgrenzen wie Kategoriengrenzen (Design, #7).
            "stroke": TEXT_COLOR,
            "stroke-width": str(AREA_STROKE_WIDTH),
        },
    )


def _add_stack(
    root: ET.Element,
    reihen: Mapping[str, Sequence[float]],
    y_max: float,
    split: Mapping[str, Mapping[str, Any]],
) -> None:
    bands = stack_bands(reihen)
    partial = stack_partial_bands(reihen, split)
    stack = ET.SubElement(root, "g", {"class": "stack"})
    for index, category in enumerate(CATEGORIES):
        if max(float(value) for value in reihen[category]) <= 0:
            # Nullserie (z. B. Kernkraft "ohne"): keine Flaeche, kein Teilband.
            continue
        if category not in split:
            # Heute-SVGs (ohne bestand_neubau-Block): eine Flaeche, bewusst ohne
            # data-band und band-bestand.
            lower = [bands[hour][index][0] for hour in range(24)]
            upper = [bands[hour][index][1] for hour in range(24)]
            ET.SubElement(
                stack,
                "path",
                {
                    "class": f"area area-{category}",
                    "data-category": category,
                    "d": _area_path(lower, upper, y_max),
                    "fill": _category_fill(category),
                    # Dunkle Randlinie: mindestens 3:1 gegen jede Flaeche und den Hintergrund.
                    "stroke": TEXT_COLOR,
                    "stroke-width": str(AREA_STROKE_WIDTH),
                },
            )
            continue
        names = [name for name, _, _ in partial[0][category]]
        for name in names:
            lower = []
            upper = []
            for hour in range(24):
                for band, low, high in partial[hour][category]:
                    if band == name:
                        lower.append(low)
                        upper.append(high)
                        break
            _add_band(stack, category, name, lower, upper, y_max)


def _add_direct_labels(
    root: ET.Element,
    reihen: Mapping[str, Sequence[float]],
    y_max: float,
    split: Mapping[str, Mapping[str, Any]],
) -> None:
    bands = stack_bands(reihen)
    partial = stack_partial_bands(reihen, split)
    labels = ET.SubElement(root, "g", {"class": "direct-labels"})
    for index, category in enumerate(CATEGORIES):
        thickness = [
            (bands[hour][index][1] - bands[hour][index][0]) / y_max * (PLOT_BOTTOM - PLOT_TOP)
            for hour in range(24)
        ]
        best_hour = max(range(24), key=lambda hour: thickness[hour])
        if thickness[best_hour] < 26:
            continue
        lower, upper = bands[best_hour][index]
        middle = (lower + upper) / 2
        color = PALETTE[category]["label"]
        if category in split:
            # Auf Aufhellungen immer dunkel; Bestand behaelt seine Beschriftungsfarbe.
            color = TEXT_COLOR
            for band, low, high in partial[best_hour][category]:
                if low <= middle <= high:
                    color = PALETTE[category]["label"] if band == "bestand" else TEXT_COLOR
                    break
        _add_text(
            labels,
            category,
            x=_x(best_hour),
            y=_y(middle, y_max),
            anchor="middle",
            color=color,
            extra={"dominant-baseline": "middle"},
        )


def _add_netzverbrauch(root: ET.Element, values: Sequence[float], y_max: float) -> None:
    points = [(_x(hour), _y(float(values[hour]), y_max)) for hour in range(24)]
    points.append((_x(24), _y(float(values[23]), y_max)))
    ET.SubElement(
        root,
        "polyline",
        {
            "class": "netzverbrauch",
            "points": _points(points),
            "fill": "none",
            "stroke": PALETTE["Netzverbrauch"]["stroke"],
            "stroke-width": str(NETZVERBRAUCH_STROKE_WIDTH),
        },
    )
    best_hour = max(range(24), key=lambda hour: float(values[hour]))
    _add_text(
        root,
        "Netzverbrauch",
        x=_x(best_hour),
        y=max(_y(float(values[best_hour]), y_max) - 8, PLOT_TOP + MIN_FONT_SIZE),
        anchor="middle",
    )


def _add_nettoimport(root: ET.Element, values: Sequence[float]) -> None:
    panel = ET.SubElement(root, "g", {"class": "nettoimport-panel"})
    ET.SubElement(
        panel,
        "rect",
        {
            "x": str(PLOT_LEFT),
            "y": str(STRIP_TOP),
            "width": str(PLOT_RIGHT - PLOT_LEFT),
            "height": str(STRIP_BOTTOM - STRIP_TOP),
            "fill": BACKGROUND_COLOR,
            "stroke": "#CCCCCC",
            "stroke-width": "1",
        },
    )
    ET.SubElement(
        panel,
        "line",
        {
            "class": "nettoimport-zero",
            "x1": str(PLOT_LEFT),
            "y1": f"{STRIP_ZERO:.2f}",
            "x2": str(PLOT_RIGHT),
            "y2": f"{STRIP_ZERO:.2f}",
            "stroke": "#777777",
            "stroke-width": "1",
        },
    )
    peak = max(abs(float(value)) for value in values) or 1.0
    half = (STRIP_BOTTOM - STRIP_TOP) / 2
    curve = [(_x(hour), STRIP_ZERO - float(values[hour]) / peak * half) for hour in range(24)]
    curve.append((_x(24), STRIP_ZERO - float(values[23]) / peak * half))
    points = [(curve[0][0], STRIP_ZERO), *curve, (curve[-1][0], STRIP_ZERO)]
    ET.SubElement(
        panel,
        "path",
        {
            "class": "nettoimport",
            "d": "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in points) + " Z",
            "fill": PALETTE["Nettoimport"]["fill"],
        },
    )
    _add_text(panel, "Nettoimport (GW)", x=PLOT_LEFT, y=STRIP_TOP - 6, anchor="start")
    _add_text(panel, f"+{_number(peak)}", x=PLOT_LEFT - 8, y=STRIP_TOP + 12, anchor="end")
    _add_text(panel, f"-{_number(peak)}", x=PLOT_LEFT - 8, y=STRIP_BOTTOM - 4, anchor="end")


def _present_states(split: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Vorkommende Teilband-Zustaende in fester Reihenfolge (Design, #7)."""
    states: list[str] = []
    for band in PARTIAL_ORDER:
        present = False
        for entry in split.values():
            values = entry["reihen"].get(band)
            if values is not None and any(float(value) > 0 for value in values):
                present = True
                break
        if present:
            states.append(band)
    return states


def _add_partial_legend_row(legend: ET.Element, split: Mapping[str, Mapping[str, Any]]) -> None:
    """Volle Breite genutzte Teilband-Zeile, nur mit vorkommenden Zustaenden."""
    states = _present_states(split)
    if not states:
        return
    slot = (WIDTH - 2 * 24) / 3
    for index, band in enumerate(states):
        x = 24 + index * slot
        fill = NEUTRAL_GREY if band == "bestand" else PARTIAL_EXAMPLE_FILL
        ET.SubElement(
            legend,
            "rect",
            {
                "class": f"legend-band legend-band-{band}",
                "x": f"{x:.2f}",
                "y": str(PARTIAL_SWATCH_Y),
                "width": str(PARTIAL_SWATCH_SIZE),
                "height": str(PARTIAL_SWATCH_SIZE),
                "fill": fill,
                "stroke": TEXT_COLOR,
                "stroke-width": str(AREA_STROKE_WIDTH),
            },
        )
        if band != "bestand":
            ET.SubElement(
                legend,
                "rect",
                {
                    "class": f"legend-band-motif legend-band-{band}",
                    "x": f"{x:.2f}",
                    "y": str(PARTIAL_SWATCH_Y),
                    "width": str(PARTIAL_SWATCH_SIZE),
                    "height": str(PARTIAL_SWATCH_SIZE),
                    "fill": f"url(#muster-{band})",
                },
            )
        _add_text(legend, PARTIAL_LABELS[band], x=x + 24, y=PARTIAL_LEGEND_Y, anchor="start")


def _add_legend(root: ET.Element, split: Mapping[str, Mapping[str, Any]]) -> None:
    legend = ET.SubElement(root, "g", {"class": "legend"})
    entries: list[tuple[str, str | None]] = [
        (category, PATTERNS[category]) for category in CATEGORIES
    ]
    entries.extend([("Netzverbrauch", None), ("Nettoimport", None)])
    for index, (name, pattern) in enumerate(entries):
        column = index // 4
        row = LEGEND_ROWS[index % 4]
        x = 24 + column * 304
        if name == "Netzverbrauch":
            ET.SubElement(
                legend,
                "line",
                {
                    "x1": str(x),
                    "y1": str(row - 7),
                    "x2": str(x + 20),
                    "y2": str(row - 7),
                    "stroke": PALETTE[name]["stroke"],
                    "stroke-width": str(NETZVERBRAUCH_STROKE_WIDTH),
                },
            )
        else:
            fill = PALETTE[name]["fill"] if pattern is None else f"url(#muster-{name})"
            ET.SubElement(
                legend,
                "rect",
                {
                    "x": str(x),
                    "y": str(row - 15),
                    "width": "16",
                    "height": "16",
                    "fill": fill,
                    "stroke": TEXT_COLOR,
                    "stroke-width": str(AREA_STROKE_WIDTH),
                },
            )
        _add_text(legend, name, x=x + 24, y=row, anchor="start")
    _add_partial_legend_row(legend, split)


def generate_svg(
    data: Mapping[str, Any],
    *,
    y_max: float | None = None,
    kernaussage: str | None = None,
) -> str:
    """Erzeugt ein SVG; ungültige Daten werden abgelehnt (AC 4)."""
    errors = validate(data)
    if errors:
        raise DataError("; ".join(errors))

    if y_max is None:
        y_max = season_y_max([data])
    if y_max <= 0:
        raise DataError("y-Maximum muss positiv sein.")

    title_text = kernaussage or f"Strommix: {data['meta']['quelle']}"
    root = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "viewBox": f"0 0 {WIDTH} {HEIGHT}",
            "width": str(WIDTH),
            "height": str(HEIGHT),
            "role": "img",
            "class": "chart",
            "data-y-max": _number(y_max),
        },
    )
    split: Mapping[str, Mapping[str, Any]] = data.get("bestand_neubau") or {}
    title = ET.SubElement(root, "title")
    title.text = title_text
    desc = ET.SubElement(root, "desc")
    desc.text = "Gestapeltes Flächendiagramm der Stromproduktion mit Netzverbrauch und Nettoimport."
    defs = ET.SubElement(root, "defs")
    _add_patterns(defs, split=bool(split))

    ET.SubElement(
        root,
        "rect",
        {"width": str(WIDTH), "height": str(HEIGHT), "fill": BACKGROUND_COLOR},
    )
    _add_axes(root, y_max)
    _add_stack(root, data["reihen"], y_max, split)
    _add_direct_labels(root, data["reihen"], y_max, split)
    _add_netzverbrauch(root, data["reihen"]["Netzverbrauch"], y_max)
    _add_nettoimport(root, data["reihen"]["Nettoimport"])
    _add_legend(root, split)

    return ET.tostring(root, encoding="unicode")
