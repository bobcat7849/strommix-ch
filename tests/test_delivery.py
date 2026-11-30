"""Auslieferung: statisches Groessenbudget und Seiten-Vollstaendigkeit.

Vorabcheck zu NFR-002 (erste Auslieferung hoechstens 2 MB) und Vollstaendigkeit
der veroeffentlichten Seite (AC 5, AC 6, FR-009, FR-010). Die formelle Messung
per Lighthouse und Live-URL bleibt Abnahme.
"""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
STYLE = ROOT / "assets" / "style.css"
CHARTS = ROOT / "assets" / "charts"
README = ROOT / "README.md"

BUDGET_BYTES = 2_000_000
SECTION_IDS = [
    "einleitung",
    "heute",
    "ohne-neue-kernkraftwerke",
    "mit-neuen-kernkraftwerken",
    "methodik",
    "impressum",
]
CHART_NAMES = {
    "heute_sommer.svg",
    "heute_winter.svg",
    "zero_basis_sommer.svg",
    "zero_basis_winter.svg",
    "koexistenz_sommer.svg",
    "koexistenz_winter.svg",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.section_ids: list[str] = []
        self.section_text: dict[str, list[str]] = {}
        self.current_section: str | None = None
        self.images: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        section_id = attributes.get("id")
        if tag == "section" and section_id:
            self.current_section = section_id
            self.section_ids.append(section_id)
            self.section_text.setdefault(section_id, [])
        image_src = attributes.get("src")
        if tag == "img" and image_src:
            self.images.append(image_src)
        link_href = attributes.get("href")
        if tag == "a" and link_href:
            self.links.append(link_href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "section":
            self.current_section = None

    def handle_data(self, data: str) -> None:
        if self.current_section:
            self.section_text[self.current_section].append(data)


def _parse() -> PageParser:
    parser = PageParser()
    parser.feed(INDEX.read_text(encoding="utf-8"))
    return parser


def _section_text(section_id: str) -> str:
    return " ".join(" ".join(_parse().section_text[section_id]).split())


def _delivered_files() -> list[Path]:
    return [INDEX, STYLE, *sorted(CHARTS.glob("*.svg"))]


def test_first_delivery_is_within_two_megabytes() -> None:
    total = sum(path.stat().st_size for path in _delivered_files())
    assert total <= BUDGET_BYTES, f"Erste Auslieferung: {total} Bytes > {BUDGET_BYTES} Bytes"


def test_delivery_uses_no_scripts_and_no_webfonts() -> None:
    assert "<script" not in INDEX.read_text(encoding="utf-8").lower()

    style = STYLE.read_text(encoding="utf-8").lower()
    assert "@font-face" not in style
    assert "@import" not in style

    suffixes = {path.suffix for path in (ROOT / "assets").rglob("*") if path.is_file()}
    assert suffixes <= {".css", ".svg"}


def test_page_has_all_six_sections_in_order() -> None:
    assert _parse().section_ids == SECTION_IDS


def test_page_references_all_six_charts() -> None:
    parser = _parse()
    assert set(parser.images) == {f"assets/charts/{name}" for name in CHART_NAMES}
    for src in parser.images:
        assert (ROOT / src).is_file()
    assert {path.name for path in CHARTS.glob("*.svg")} == CHART_NAMES


def test_impressum_names_operator_contact_and_non_commercial() -> None:
    impressum = _section_text("impressum")
    assert "Betreiber" in impressum
    assert "Kontakt" in impressum
    assert "privat" in impressum
    assert "nicht kommerziell" in impressum
    assert "https://github.com/bobcat7849" in _parse().links


def test_methodik_covers_all_derivations_and_caveat() -> None:
    methodik = _section_text("methodik")
    for needle in (
        "Referenztage",
        "Werktag",
        "24 Stundenwerte",
        "Szenariotag",
        "Saisonfenster",
        "1. April",
        "Stufe-2-Rezept",
        "Form aus",
        "Niveau aus",
        "unterschiedlichen Annahmen",
        "keine Vorhersage",
        "ETH/PSI",
    ):
        assert needle in methodik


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
