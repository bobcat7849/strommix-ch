"""Seite: Abschnittsfolge, Einleitung, keine externen Requests, Pfade (AC 1, AC 6)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests._page import INDEX, SECTION_IDS, STYLE, parse_index

ROOT = Path(__file__).resolve().parents[1]

_parse = parse_index


def _chart_refs() -> list[str]:
    return [src for src in _parse().images if src.startswith("assets/charts/")]


def test_section_sequence_is_fixed() -> None:
    assert _parse().section_ids == SECTION_IDS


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


def _heute_figures() -> list[dict[str, object]]:
    return [figure for figure in _parse().figures if figure.get("section") == "heute"]


def _text(figure: dict[str, object], key: str) -> str:
    parts = figure[key]
    assert isinstance(parts, list)
    return " ".join(str(part) for part in parts)


def test_heute_shows_two_diagrams() -> None:
    figures = _heute_figures()
    assert len(figures) == 2
    assert {figure["src"] for figure in figures} == {
        "assets/charts/heute_sommer.svg",
        "assets/charts/heute_winter.svg",
    }
    for figure in figures:
        assert (ROOT / str(figure["src"])).is_file()


def test_heute_alt_texts_are_not_empty() -> None:
    for figure in _heute_figures():
        assert str(figure["alt"]).strip()


def test_heute_source_line_per_diagram() -> None:
    for figure in _heute_figures():
        caption = _text(figure, "caption")
        assert "Swissgrid" in caption
        assert "energy-charts" in caption
        assert "Stand:" in caption
        assert re.search(r"\d{4}-\d{2}-\d{2}", caption)
        links = figure["links"]
        assert isinstance(links, list)
        assert any(str(link).startswith("https://") for link in links)


def test_heute_kurzerklaerung_is_short_and_has_a_number() -> None:
    for figure in _heute_figures():
        text = _text(figure, "kurerklaerung").strip()
        assert text
        assert len(text.split()) <= 60
        assert re.search(r"\d", text)


def test_heute_reference_day_is_shown_as_iso_date() -> None:
    for figure in _heute_figures():
        assert re.search(r"Referenztag: \d{4}-\d{2}-\d{2}", _text(figure, "caption"))


def test_methodik_documents_reference_day_rule() -> None:
    methodik = " ".join(_parse().section_text["methodik"])
    for keyword in (
        "Referenztage",
        "Werktag",
        "Feiertag",
        "Zeitumstellung",
        "Extremwetterlage",
        "24 Stundenwerte",
    ):
        assert keyword in methodik


def _zero_basis_figures() -> list[dict[str, object]]:
    return [
        figure for figure in _parse().figures if figure.get("section") == "ohne-neue-kernkraftwerke"
    ]


def test_zero_basis_shows_two_diagrams() -> None:
    figures = _zero_basis_figures()
    assert len(figures) == 2
    assert {figure["src"] for figure in figures} == {
        "assets/charts/zero_basis_sommer.svg",
        "assets/charts/zero_basis_winter.svg",
    }
    for figure in figures:
        assert (ROOT / str(figure["src"])).is_file()


def test_zero_basis_alt_texts_are_not_empty() -> None:
    for figure in _zero_basis_figures():
        assert str(figure["alt"]).strip()


def test_zero_basis_source_line_per_diagram() -> None:
    for figure in _zero_basis_figures():
        caption = _text(figure, "caption")
        assert "BFE" in caption
        assert "Stand:" in caption
        links = figure["links"]
        assert isinstance(links, list)
        assert any("pubdb.bfe.admin.ch" in str(link) for link in links)


def test_zero_basis_kurzerklaerung_is_short_and_has_a_number() -> None:
    for figure in _zero_basis_figures():
        text = _text(figure, "kurerklaerung").strip()
        assert text
        assert len(text.split()) <= 60
        assert re.search(r"\d", text)


def test_methodik_documents_scenario_day_rule() -> None:
    methodik = " ".join(" ".join(_parse().section_text["methodik"]).split())
    for keyword in (
        "Szenariotag",
        "Saisonfenster",
        "1. April",
        "30. September",
        "unterschiedlichen Annahmen",
        "keine Vorhersage",
    ):
        assert keyword in methodik


def _koexistenz_figures() -> list[dict[str, object]]:
    return [
        figure
        for figure in _parse().figures
        if figure.get("section") == "mit-neuen-kernkraftwerken"
    ]


def test_koexistenz_shows_two_diagrams() -> None:
    figures = _koexistenz_figures()
    assert len(figures) == 2
    assert {figure["src"] for figure in figures} == {
        "assets/charts/koexistenz_sommer.svg",
        "assets/charts/koexistenz_winter.svg",
    }
    for figure in figures:
        assert (ROOT / str(figure["src"])).is_file()


def test_koexistenz_alt_texts_are_not_empty() -> None:
    for figure in _koexistenz_figures():
        assert str(figure["alt"]).strip()


def test_koexistenz_source_line_per_diagram() -> None:
    for figure in _koexistenz_figures():
        caption = _text(figure, "caption")
        assert "Axpo" in caption
        assert "Stand:" in caption
        assert re.search(r"\d{4}-\d{2}-\d{2}", caption)
        links = figure["links"]
        assert isinstance(links, list)
        assert any("axpo.com" in str(link) for link in links)


def test_koexistenz_kurzerklaerung_is_short_and_names_nuclear_composition() -> None:
    for figure in _koexistenz_figures():
        text = _text(figure, "kurerklaerung").strip()
        assert text
        assert len(text.split()) <= 60
        assert re.search(r"\d", text)
        assert "AP1000" in text
        assert "bestehenden" in text


def test_methodik_documents_axpo_recipe_and_caveat() -> None:
    methodik = " ".join(" ".join(_parse().section_text["methodik"]).split())
    for keyword in (
        "Stufe-2-Rezept",
        "Form aus",
        "Niveau aus",
        "Axpo",
        "Fundstelle",
        "Validator",
        "digitisiert",
        "ETH/PSI",
        "verschiedener Studien mit unterschiedlichen Annahmen",
        "Laufzeitverlängerung",
        "Gösgen",
        "Leibstadt",
        "Nutzerentscheidung vom 2026-12-01",
    ):
        assert keyword in methodik


def _links() -> list[str]:
    return [
        value
        for tag, attribute, value in _parse().resource_refs
        if tag == "a" and attribute == "href"
    ]


def test_impressum_names_operator_contact_and_non_commercial() -> None:
    impressum = " ".join(" ".join(_parse().section_text["impressum"]).split())
    assert "Betreiber" in impressum
    assert "Kontakt" in impressum
    assert "privat" in impressum
    assert "nicht kommerziell" in impressum
    assert "https://github.com/bobcat7849" in _links()


def test_all_used_sources_are_named_and_linked() -> None:
    links = " ".join(_links())
    for host_or_path in (
        "swissgrid.ch",
        "energy-charts.info",
        "pubdb.bfe.admin.ch",
        "axpo.com",
        "doi.org/10.3929/ethz-c-000801811",
        "ethz.ch/de/news-und-veranstaltungen",
    ):
        assert host_or_path in links
