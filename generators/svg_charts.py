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
LEGEND_ROWS = (528, 552, 576, 600)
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


def _add_patterns(defs: ET.Element) -> None:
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


def _add_stack(root: ET.Element, reihen: Mapping[str, Sequence[float]], y_max: float) -> None:
    bands = stack_bands(reihen)
    stack = ET.SubElement(root, "g", {"class": "stack"})
    for index, category in enumerate(CATEGORIES):
        lower = [bands[hour][index][0] for hour in range(24)]
        upper = [bands[hour][index][1] for hour in range(24)]
        fill = (
            PALETTE[category]["fill"] if PATTERNS[category] is None else f"url(#muster-{category})"
        )
        ET.SubElement(
            stack,
            "path",
            {
                "class": f"area area-{category}",
                "data-category": category,
                "d": _area_path(lower, upper, y_max),
                "fill": fill,
                # Dunkle Randlinie: mindestens 3:1 gegen jede Flaeche und den Hintergrund.
                "stroke": TEXT_COLOR,
                "stroke-width": str(AREA_STROKE_WIDTH),
            },
        )


def _add_direct_labels(
    root: ET.Element, reihen: Mapping[str, Sequence[float]], y_max: float
) -> None:
    bands = stack_bands(reihen)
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
        _add_text(
            labels,
            category,
            x=_x(best_hour),
            y=_y((lower + upper) / 2, y_max),
            anchor="middle",
            color=PALETTE[category]["label"],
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


def _add_legend(root: ET.Element) -> None:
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
    title = ET.SubElement(root, "title")
    title.text = title_text
    desc = ET.SubElement(root, "desc")
    desc.text = "Gestapeltes Flächendiagramm der Stromproduktion mit Netzverbrauch und Nettoimport."
    defs = ET.SubElement(root, "defs")
    _add_patterns(defs)

    ET.SubElement(
        root,
        "rect",
        {"width": str(WIDTH), "height": str(HEIGHT), "fill": BACKGROUND_COLOR},
    )
    _add_axes(root, y_max)
    _add_stack(root, data["reihen"], y_max)
    _add_direct_labels(root, data["reihen"], y_max)
    _add_netzverbrauch(root, data["reihen"]["Netzverbrauch"], y_max)
    _add_nettoimport(root, data["reihen"]["Nettoimport"])
    _add_legend(root)

    return ET.tostring(root, encoding="unicode")
