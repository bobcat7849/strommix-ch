"""Gemeinsamer PageParser für die Seiten-Tests (kein Testmodul)."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
STYLE = ROOT / "assets" / "style.css"
CHARTS = ROOT / "assets" / "charts"

SECTION_IDS = [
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

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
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
        if tag == "figcaption":
            self.in_figcaption = True
        if tag == "a" and self.current_figure is not None and attributes.get("href"):
            links = self.current_figure["links"]
            assert isinstance(links, list)
            links.append(attributes["href"])
        if tag == "script":
            self.scripts.append(attributes)
        for attribute in ("src", "href"):
            value = attributes.get(attribute)
            if value:
                self.resource_refs.append((tag, attribute, value))

    def handle_endtag(self, tag: str) -> None:
        if tag == "p":
            self.paragraph_class = ""
            if self.current_paragraph is not None and self.current_section:
                self.section_intros[self.current_section].append(" ".join(self.current_paragraph))
                self.current_paragraph = None
        if tag == "figcaption":
            self.in_figcaption = False
        if tag == "figure":
            self.current_figure = None
        if tag == "section":
            self.current_section = None

    def handle_data(self, data: str) -> None:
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
