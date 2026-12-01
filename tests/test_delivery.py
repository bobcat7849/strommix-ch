"""Auslieferung: statisches Groessenbudget und Regenerations-Anleitung.

Vorabcheck zu NFR-002 (erste Auslieferung hoechstens 2 MB) und zur im README
dokumentierten Reproduktion (AC 5, AC 6, FR-009, FR-010). Die formelle Messung
per Lighthouse und Live-URL bleibt Abnahme. Seitenstruktur und Quellenzeilen
prueft ``test_page_structure``.
"""

from __future__ import annotations

from pathlib import Path

from tests._page import CHARTS, INDEX, STYLE, parse_index

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"

BUDGET_BYTES = 2_000_000
CHART_NAMES = {
    "heute_sommer.svg",
    "heute_winter.svg",
    "zero_basis_sommer.svg",
    "zero_basis_winter.svg",
    "koexistenz_sommer.svg",
    "koexistenz_winter.svg",
}


def _delivered_files() -> list[Path]:
    return [INDEX, STYLE, *sorted(CHARTS.glob("*.svg"))]


def test_first_delivery_is_within_two_megabytes() -> None:
    total = sum(path.stat().st_size for path in _delivered_files())
    assert total <= BUDGET_BYTES, f"Erste Auslieferung: {total} Bytes > {BUDGET_BYTES} Bytes"


def test_delivery_uses_no_webfonts_and_only_css_and_svg_assets() -> None:
    style = STYLE.read_text(encoding="utf-8").lower()
    assert "@font-face" not in style

    suffixes = {path.suffix for path in (ROOT / "assets").rglob("*") if path.is_file()}
    assert suffixes <= {".css", ".svg"}


def test_page_references_exactly_the_six_charts() -> None:
    parser = parse_index()
    assert set(parser.images) == {f"assets/charts/{name}" for name in CHART_NAMES}
    assert {path.name for path in CHARTS.glob("*.svg")} == CHART_NAMES


def test_readme_documents_regeneration_sources_and_live_url() -> None:
    assert README.is_file()
    readme = README.read_text(encoding="utf-8")
    for needle in (
        "https://bobcat7849.github.io/strommix-ch/",
        "uv run python -m scripts.make_charts",
        "data/raw/",
        "Swissgrid",
        "EP2050",
        "Axpo",
        "ETH",
    ):
        assert needle in readme
