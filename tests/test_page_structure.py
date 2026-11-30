"""Seite: Abschnittsfolge, Einleitung, keine externen Requests, Pfade (AC 1, AC 6)."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
STYLE = ROOT / "assets" / "style.css"

EXPECTED_SECTIONS = [
    "einleitung",
    "heute",
    "ohne-neue-kernkraftwerke",
    "mit-neuen-kernkraftwerken",
    "methodik",
    "impressum",
]


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.section_ids: list[str] = []
        self.section_text: dict[str, list[str]] = {}
        self.current_section: str | None = None
        self.images: list[str] = []
        self.resource_refs: list[tuple[str, str, str]] = []
        self.scripts: list[dict[str, str | None]] = []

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
        if tag == "script":
            self.scripts.append(attributes)
        for attribute in ("src", "href"):
            value = attributes.get(attribute)
            if value:
                self.resource_refs.append((tag, attribute, value))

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


def _chart_refs() -> list[str]:
    return [src for src in _parse().images if src.startswith("assets/charts/")]


def test_section_sequence_is_fixed() -> None:
    assert _parse().section_ids == EXPECTED_SECTIONS


def test_introduction_is_present() -> None:
    intro = " ".join(_parse().section_text["einleitung"]).strip()
    assert len(intro.split()) >= 20
    assert "2050" in intro
    assert "Swissgrid" in intro


@pytest.mark.parametrize("src", _chart_refs())
def test_diagram_references_exist(src: str) -> None:
    assert (ROOT / src).is_file()


def test_no_external_resource_requests() -> None:
    parser = _parse()
    html = INDEX.read_text(encoding="utf-8").lower()

    assert parser.scripts == []
    for tag, attribute, value in parser.resource_refs:
        if tag == "a" and attribute == "href":
            # Quellenlinks (FR-008) sind Navigation und laden nichts nach.
            continue
        assert not value.startswith(("http://", "https://", "//")), (tag, attribute, value)

    for marker in ("cookie", "analytics", "googletagmanager", "gtag("):
        assert marker not in html

    style = STYLE.read_text(encoding="utf-8").lower()
    assert "http://" not in style
    assert "https://" not in style
    assert "@import" not in style


def test_internal_paths_are_relative() -> None:
    parser = _parse()
    for tag, attribute, value in parser.resource_refs:
        if value.startswith(("http://", "https://", "//", "mailto:", "tel:", "#", "data:")):
            continue
        assert not value.startswith("/"), (tag, attribute, value)
        assert not re.match(r"^[a-z]+:", value), (tag, attribute, value)


def test_nojekyll_exists_at_repository_root() -> None:
    assert (ROOT / ".nojekyll").is_file()


def test_no_eszett_in_page_or_style() -> None:
    assert "ß" not in INDEX.read_text(encoding="utf-8")
    assert "ß" not in STYLE.read_text(encoding="utf-8")
