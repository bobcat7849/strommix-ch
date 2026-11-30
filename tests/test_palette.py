"""Palette und Muster sind je Kategorie genau einmal definiert (AC 5, FR-005, NFR-004)."""

from __future__ import annotations

from pathlib import Path

from generators import svg_charts
from generators.svg_charts import CATEGORIES

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "generators" / "svg_charts.py"

CATEGORY_COLORS = {
    "Kernkraft": "#0072B2",
    "Thermisch": "#D55E00",
    "Laufwasserkraft": "#56B4E9",
    "Speicherwasserkraft": "#009E73",
    "Windkraft": "#8C8C8C",
    "Photovoltaik": "#F0E442",
}
EXTRA_COLORS = {"Netzverbrauch": "#1A1A1A", "Nettoimport": "#4D4D4D"}


def test_palette_matches_design() -> None:
    assert set(svg_charts.PALETTE) == set(CATEGORIES) | set(EXTRA_COLORS)
    for category, color in CATEGORY_COLORS.items():
        assert svg_charts.PALETTE[category]["fill"] == color
    assert svg_charts.PALETTE["Netzverbrauch"]["stroke"] == EXTRA_COLORS["Netzverbrauch"]
    assert svg_charts.PALETTE["Nettoimport"]["fill"] == EXTRA_COLORS["Nettoimport"]
    assert svg_charts.PALETTE["Kernkraft"]["label"] == "#FFFFFF"
    for category in CATEGORIES:
        if category != "Kernkraft":
            assert svg_charts.PALETTE[category]["label"] == "#1A1A1A"


def test_patterns_match_design() -> None:
    assert svg_charts.PATTERNS == {
        "Kernkraft": "horizontal",
        "Thermisch": "dots",
        "Laufwasserkraft": None,
        "Speicherwasserkraft": "diagonal_up",
        "Windkraft": "diagonal_down",
        "Photovoltaik": "vertical",
    }


def test_each_palette_color_is_literal_once_in_generator() -> None:
    source = GENERATOR.read_text(encoding="utf-8")
    colors = set(CATEGORY_COLORS.values()) | set(EXTRA_COLORS.values()) | {"#FFFFFF"}
    for color in colors:
        assert source.count(color) == 1, color


def test_category_palette_has_one_source() -> None:
    category_colors = set(CATEGORY_COLORS.values()) | {EXTRA_COLORS["Nettoimport"]}
    for path in [*sorted(ROOT.glob("scripts/*.py")), *sorted(ROOT.glob("generators/*.py"))]:
        if path == GENERATOR:
            continue
        source = path.read_text(encoding="utf-8")
        for color in category_colors:
            assert color not in source, (path.name, color)
