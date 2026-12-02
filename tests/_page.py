"""Gemeinsamer PageParser für die Seiten-Tests (kein Testmodul)."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
STYLE = ROOT / "assets" / "style.css"
CHARTS = ROOT / "assets" / "charts"

SECTION_IDS = [
    "einleitung",
    "heute",
    "ohne-neue-kernkraftwerke",
    "mit-neuen-kernkraftwerken",
    "vergleich",
    "methodik",
    "impressum",
]

VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}


def _classes(element: dict[str, object]) -> set[str]:
    classes = element.get("classes")
    assert isinstance(classes, set)
    return cast(set[str], classes)


def _children(element: dict[str, object], key: str) -> list[object]:
    value = element.get(key)
    assert isinstance(value, list)
    return cast(list[object], value)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.section_ids: list[str] = []
        self.section_text: dict[str, list[str]] = {}
        self.section_intros: dict[str, list[str]] = {}
        self.current_section: str | None = None
        self.section_has_figure = False
        self.current_paragraph: list[str] | None = None
        self.images: list[str] = []
        self.ids: list[str] = []
        self.figures: list[dict[str, object]] = []
        self.current_figure: dict[str, object] | None = None
        self.in_figcaption = False
        self.paragraph_class = ""
        self.resource_refs: list[tuple[str, str, str]] = []
        self.scripts: list[dict[str, str | None]] = []
        self.links: list[str] = []
        self.element_stack: list[dict[str, object]] = []
        self.diagram_pairs: list[dict[str, object]] = []
        self.current_heading: list[str] | None = None
        self.heading_column: dict[str, object] | None = None
        self.nested_sections = 0
        self.section_depth = 0
        self.tables: list[dict[str, object]] = []
        self.current_table: dict[str, object] | None = None
        self.current_row: dict[str, object] | None = None
        self.current_cell: dict[str, object] | None = None
        self.in_table_head = False
        self.in_caption = False
        self.section_links: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "section":
            self.section_depth += 1
            if self.section_depth > 1:
                self.nested_sections += 1
        parent = self.element_stack[-1] if self.element_stack else None
        if (
            parent is not None
            and parent.get("tag") == "div"
            and "diagramm-paar" in _classes(parent)
        ):
            _children(parent, "child_tags").append(tag)
        section_id = attributes.get("id")
        if section_id:
            self.ids.append(section_id)
        if tag == "section" and section_id:
            self.current_section = section_id
            self.section_ids.append(section_id)
            self.section_text.setdefault(section_id, [])
            self.section_intros.setdefault(section_id, [])
            self.section_has_figure = False
        if tag == "figure":
            self.section_has_figure = True
            self.current_figure = {
                "section": self.current_section,
                "src": "",
                "alt": "",
                "caption": [],
                "kurerklaerung": [],
                "kosten": [],
                "links": [],
            }
            self.figures.append(self.current_figure)
            for element in reversed(self.element_stack):
                if element.get("tag") == "div" and "diagramm-spalte" in _classes(element):
                    _children(element, "figures").append(self.current_figure)
                    break
        if tag == "p":
            self.paragraph_class = attributes.get("class") or ""
            if self.current_section and not self.in_figcaption and not self.section_has_figure:
                self.current_paragraph = []
            else:
                self.current_paragraph = None
        image_src = attributes.get("src")
        if tag == "img" and image_src:
            self.images.append(image_src)
            if self.current_figure is not None:
                self.current_figure["src"] = image_src
                self.current_figure["alt"] = attributes.get("alt") or ""
                self.current_figure["width"] = attributes.get("width")
                self.current_figure["height"] = attributes.get("height")
        if tag == "h3":
            self.current_heading = []
            self.heading_column = None
            for element in reversed(self.element_stack):
                if element.get("tag") == "div" and "diagramm-spalte" in _classes(element):
                    self.heading_column = element
                    break
        if tag == "figcaption":
            self.in_figcaption = True
        if tag == "a" and self.current_figure is not None and attributes.get("href"):
            links = self.current_figure["links"]
            assert isinstance(links, list)
            links.append(attributes["href"])
        section_href = attributes.get("href")
        if tag == "a" and self.current_section and section_href:
            self.section_links.setdefault(self.current_section, []).append(section_href)
        if tag == "table":
            self.current_table = {
                "section": self.current_section,
                "caption": [],
                "header": [],
                "rows": [],
            }
            self.tables.append(self.current_table)
        if tag == "caption" and self.current_table is not None:
            self.in_caption = True
        if tag == "thead":
            self.in_table_head = True
        if tag == "tbody":
            self.in_table_head = False
        if tag == "tr" and self.current_table is not None:
            self.current_row = {
                "header": self.in_table_head,
                "label": "",
                "scope": "",
                "cells": [],
                "colspans": [],
            }
        if tag in ("th", "td") and self.current_row is not None:
            self.current_cell = {
                "tag": tag,
                "scope": attributes.get("scope") or "",
                "colspan": attributes.get("colspan") or "",
                "parts": [],
            }
        if tag == "script":
            self.scripts.append(attributes)
        for attribute in ("src", "href"):
            value = attributes.get(attribute)
            if value:
                self.resource_refs.append((tag, attribute, value))
        if tag not in VOID_TAGS:
            classes = set((attributes.get("class") or "").split())
            element: dict[str, object] = {
                "tag": tag,
                "classes": classes,
                "section": self.current_section,
            }
            if tag == "div":
                element.update({"child_tags": [], "columns": [], "figures": [], "h3": []})
                if "diagramm-paar" in classes:
                    self.diagram_pairs.append(element)
                if "diagramm-spalte" in classes:
                    for parent_element in reversed(self.element_stack):
                        if parent_element.get("tag") == "div" and "diagramm-paar" in _classes(
                            parent_element
                        ):
                            _children(parent_element, "columns").append(element)
                            element["pair"] = parent_element
                            break
            self.element_stack.append(element)

    def handle_endtag(self, tag: str) -> None:
        if tag == "p":
            self.paragraph_class = ""
            if self.current_paragraph is not None and self.current_section:
                self.section_intros[self.current_section].append(" ".join(self.current_paragraph))
                self.current_paragraph = None
        if tag == "h3":
            if self.current_heading is not None and self.heading_column is not None:
                text = " ".join(" ".join(self.current_heading).split())
                _children(self.heading_column, "h3").append(text)
            self.current_heading = None
            self.heading_column = None
        if tag in ("th", "td") and self.current_cell is not None:
            parts = _children(self.current_cell, "parts")
            text = " ".join(" ".join(str(part) for part in parts).split())
            scope = str(self.current_cell.get("scope") or "")
            table = self.current_table
            row = self.current_row
            if table is not None and row is not None:
                if bool(row.get("header")):
                    _children(table, "header").append({"text": text, "scope": scope})
                elif tag == "th":
                    row["label"] = text
                    row["scope"] = scope
                else:
                    _children(row, "cells").append(text)
                    _children(row, "colspans").append(str(self.current_cell.get("colspan") or ""))
            self.current_cell = None
        if tag == "tr" and self.current_row is not None:
            table = self.current_table
            if table is not None and not bool(self.current_row.get("header")):
                _children(table, "rows").append(self.current_row)
            self.current_row = None
        if tag == "caption":
            self.in_caption = False
        if tag == "thead":
            self.in_table_head = False
        if tag == "table":
            self.current_table = None
        if tag == "figcaption":
            self.in_figcaption = False
        if tag == "figure":
            self.current_figure = None
        if tag == "section":
            self.current_section = None
            self.section_depth -= 1
        if tag not in VOID_TAGS and self.element_stack:
            self.element_stack.pop()

    def handle_data(self, data: str) -> None:
        if self.current_cell is not None:
            _children(self.current_cell, "parts").append(data)
        if self.in_caption and self.current_table is not None:
            _children(self.current_table, "caption").append(data)
        if self.current_heading is not None:
            self.current_heading.append(data)
        if self.current_paragraph is not None:
            self.current_paragraph.append(data)
        if self.current_section:
            self.section_text[self.current_section].append(data)
        if self.in_figcaption and self.current_figure is not None:
            caption = self.current_figure["caption"]
            assert isinstance(caption, list)
            caption.append(data)
            if "kurerklaerung" in self.paragraph_class:
                kurerklaerung = self.current_figure["kurerklaerung"]
                assert isinstance(kurerklaerung, list)
                kurerklaerung.append(data)
            if "kosten" in self.paragraph_class:
                kosten = self.current_figure["kosten"]
                assert isinstance(kosten, list)
                kosten.append(data)


def parse_index() -> PageParser:
    parser = PageParser()
    parser.feed(INDEX.read_text(encoding="utf-8"))
    return parser


def section_text(section_id: str) -> str:
    """Abschnittstext mit normalisierten Leerzeichen."""
    return " ".join(" ".join(parse_index().section_text[section_id]).split())
