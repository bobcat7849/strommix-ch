"""Seite: Abschnittsfolge, Einleitung, keine externen Requests, Pfade (AC 1, AC 6)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, cast

import pytest

from generators.prepare_common import BESTAND_HINWEIS
from tests import _vergleich
from tests._page import INDEX, SECTION_IDS, STYLE, parse_index

ROOT = Path(__file__).resolve().parents[1]

LAYOUT_SECTIONS = (
    "heute",
    "ohne-neue-kernkraftwerke",
    "mit-neuen-kernkraftwerken",
)
CHART_SECTION = {
    "heute_sommer.svg": "heute",
    "heute_winter.svg": "heute",
    "zero_basis_sommer.svg": "ohne-neue-kernkraftwerke",
    "zero_basis_winter.svg": "ohne-neue-kernkraftwerke",
    "koexistenz_sommer.svg": "mit-neuen-kernkraftwerken",
    "koexistenz_winter.svg": "mit-neuen-kernkraftwerken",
}


def _pairs(section: str) -> list[dict[str, object]]:
    return [pair for pair in _parse().diagram_pairs if pair.get("section") == section]


def _columns(pair: dict[str, object]) -> list[dict[str, object]]:
    columns = pair.get("columns")
    assert isinstance(columns, list)
    return cast(list[dict[str, object]], columns)


def _figures(column: dict[str, object]) -> list[dict[str, object]]:
    figures = column.get("figures")
    assert isinstance(figures, list)
    return cast(list[dict[str, object]], figures)


def _headings(column: dict[str, object]) -> list[str]:
    headings = column.get("h3")
    assert isinstance(headings, list)
    return [str(heading) for heading in headings]


def _media_body(style: str) -> tuple[str, str]:
    """Liefert (Media-Block, CSS ausserhalb des Blocks) der einzigen @media-Regel."""
    assert style.count("@media") == 1
    match = re.search(r"@media\s*\(\s*min-width:\s*48rem\s*\)\s*\{", style)
    assert match, style
    depth = 1
    index = match.end()
    while index < len(style) and depth:
        if style[index] == "{":
            depth += 1
        elif style[index] == "}":
            depth -= 1
        index += 1
    body = style[match.end() : index - 1]
    return body, style[: match.start()] + style[index:]


def test_layout_pair_per_section_with_two_columns_and_one_figure_each() -> None:
    parser = _parse()
    for section in LAYOUT_SECTIONS:
        pairs = [pair for pair in parser.diagram_pairs if pair.get("section") == section]
        assert len(pairs) == 1, section
        pair = pairs[0]
        children = pair.get("child_tags")
        assert isinstance(children, list)
        assert children == ["div", "div"], section
        columns = _columns(pair)
        assert len(columns) == 2, section
        for column in columns:
            assert len(_figures(column)) == 1, section
    for section in ("einleitung", "methodik", "impressum"):
        assert not [pair for pair in parser.diagram_pairs if pair.get("section") == section]


def test_layout_sommer_column_is_first_and_winter_second() -> None:
    for section in LAYOUT_SECTIONS:
        columns = _columns(_pairs(section)[0])
        assert len(columns) == 2, section
        first = str(_figures(columns[0])[0]["src"])
        second = str(_figures(columns[1])[0]["src"])
        assert first.endswith("_sommer.svg"), (section, first)
        assert second.endswith("_winter.svg"), (section, second)


def test_layout_headings_live_in_2050_columns_only() -> None:
    for section, sommer, winter in (
        ("ohne-neue-kernkraftwerke", "Typischer Sommertag", "Typischer Wintertag"),
        ("mit-neuen-kernkraftwerken", "Typischer Sommertag", "Typischer Wintertag"),
    ):
        columns = _columns(_pairs(section)[0])
        assert _headings(columns[0]) == [sommer], section
        assert _headings(columns[1]) == [winter], section
    for column in _columns(_pairs("heute")[0]):
        assert _headings(column) == []


def test_layout_has_six_unique_figures_in_unchanged_sections() -> None:
    parser = _parse()
    assert len(parser.figures) == 6
    srcs = [str(figure["src"]).rsplit("/", 1)[-1] for figure in parser.figures]
    assert len(set(srcs)) == 6
    assert set(srcs) == set(CHART_SECTION)
    for figure in parser.figures:
        name = str(figure["src"]).rsplit("/", 1)[-1]
        assert figure.get("section") == CHART_SECTION[name], name
    assert parser.nested_sections == 0


def test_layout_css_grid_rule_is_inside_the_single_48rem_media_query() -> None:
    style = STYLE.read_text(encoding="utf-8")
    body, outside = _media_body(style)
    assert "padding: 2rem" in body
    rule = re.search(r"\.diagramm-paar\s*\{([^}]*)\}", body)
    assert rule, body
    declarations = " ".join(rule.group(1).split())
    for token in (
        "display: grid",
        "grid-template-columns: repeat(2, minmax(0, 1fr))",
        "gap: 1rem",
    ):
        assert token in declarations
    for selector in (".diagramm-paar", ".diagramm-spalte"):
        assert selector not in outside
    assert "flex-wrap" not in style


def test_layout_chart_images_keep_640_by_620() -> None:
    figures = _parse().figures
    assert len(figures) == 6
    for figure in figures:
        assert figure.get("width") == "640"
        assert figure.get("height") == "620"


_parse = parse_index


def _sentence_count(text: str) -> int:
    """Zählt Sätze an . ! ?; «4,1 GW» und «1'000» enden keinen Satz."""
    return len([part for part in re.split(r"[.!?]+(?:\s+|$)", text) if part.strip()])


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
        assert len(text.split()) <= 30
        assert _sentence_count(text) <= 2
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
        assert len(text.split()) <= 30
        assert _sentence_count(text) <= 2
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
        assert len(text.split()) <= 30
        assert _sentence_count(text) <= 2
        assert re.search(r"\d", text)
        assert "AP1000" in text
        assert "bestehenden" in text


def _kosten(figure: dict[str, object]) -> str:
    return " ".join(_text(figure, "kosten").split())


def test_alt_texts_are_within_15_words_and_carry_a_number() -> None:
    figures = _parse().figures
    assert len(figures) == 6
    for figure in figures:
        alt = str(figure["alt"]).strip()
        assert alt
        assert len(alt.split()) <= 15, (figure["src"], alt)
        assert re.search(r"\d", alt), (figure["src"], alt)


def test_2050_alt_texts_name_the_partial_band_coding() -> None:
    for figure in [*_zero_basis_figures(), *_koexistenz_figures()]:
        alt = str(figure["alt"])
        assert "Bestand" in alt
        assert "Neubau" in alt
    for figure in _koexistenz_figures():
        assert "Ersatzbau" in str(figure["alt"])


def test_2050_figures_have_kosten_line() -> None:
    scenarios = (
        ("ohne-neue-kernkraftwerke", "Preisstand 2020"),
        ("mit-neuen-kernkraftwerken", "Preisstand 2025"),
    )
    for section, preisstand in scenarios:
        figures = [figure for figure in _parse().figures if figure.get("section") == section]
        assert len(figures) == 2
        for figure in figures:
            text = _kosten(figure)
            assert text
            assert "CHF/kW" in text
            assert preisstand in text


def test_kosten_values_ohne_scenario() -> None:
    text = " ".join(_kosten(figure) for figure in _zero_basis_figures())
    for value in ("755 (Gasturbine)", "5'694", "1'616–6'338", "2'533", "1'525"):
        assert value in text
    assert "800–4'420" not in text
    assert "5'000–12'000" not in text


def test_kosten_values_mit_scenario() -> None:
    text = " ".join(_kosten(figure) for figure in _koexistenz_figures())
    for value in ("5'000–12'000", "8'780", "800–4'420", "2'327", "1'578 (CCGT)"):
        assert value in text
    assert "Europa und den USA" in text
    assert "rund 12'000" in text
    for figure in _koexistenz_figures():
        links = figure["links"]
        assert isinstance(links, list)
        assert "#investitionskosten" in [str(link) for link in links]


def test_kosten_line_scoped_by_scenario() -> None:
    ohne = " ".join(_kosten(figure) for figure in _zero_basis_figures())
    mit = " ".join(_kosten(figure) for figure in _koexistenz_figures())
    assert "Kernkraft" not in ohne
    assert "5'000–12'000" not in ohne
    assert "8'780" not in ohne
    assert "Kernkraft 5'000–12'000" in mit
    for text in (ohne, mit):
        assert "Mrd." not in text
        for judgement in ("günstig", "teuer", "lohnt", "empfehlenswert"):
            assert judgement not in text


def test_heute_figures_have_no_kosten_line_but_bestand_hinweis() -> None:
    for figure in _heute_figures():
        caption = " ".join(_text(figure, "caption").split())
        assert _kosten(figure) == ""
        assert BESTAND_HINWEIS in caption


def test_methodik_documents_investitionskosten() -> None:
    parser = _parse()
    assert "investitionskosten" in parser.ids
    methodik = " ".join(" ".join(parser.section_text["methodik"]).split())
    for keyword in (
        "IEA PVPS",
        "BFE-Statistik Sonnenenergie",
        "8,2 GW",
        "Kapazitätsanteil",
        "0,69 GW",
        "1,37 GW",
        "2,06 GW",
        "Nant de Drance",
        "2'400 CHF/kW",
        "Gasturbine 755",
        "CCGT 1'578",
        "ETH/PSI-Bandbreite",
        "5'000–12'000",
        "Preisstand 2020",
        "Preisstand 2024",
        "Preisstand 2025",
    ):
        assert keyword in methodik


def test_2050_section_intros_name_the_coding() -> None:
    parser = _parse()
    ohne = " ".join(parser.section_intros["ohne-neue-kernkraftwerke"])
    mit = " ".join(parser.section_intros["mit-neuen-kernkraftwerken"])
    for intro in (ohne, mit):
        assert "Bestand" in intro
        assert "Neubau" in intro
    assert "Ersatzbau" in mit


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


DATA = ROOT / "data"
CAPTION_SOMMER = "Sommer"
CAPTION_WINTER = "Winter"
CAPTION_KOSTEN = "Investitionskosten der Neubauten (CHF/kW)"
SECTIONS_KOSTEN = {
    "ohne": "ohne-neue-kernkraftwerke",
    "mit": "mit-neuen-kernkraftwerken",
}


def _vergleich_tables() -> list[dict[str, object]]:
    return [table for table in _parse().tables if table.get("section") == "vergleich"]


def _table_text(table: dict[str, object], key: str) -> str:
    parts = table[key]
    assert isinstance(parts, list)
    return " ".join(" ".join(str(part) for part in parts).split())


def _table_by_caption(caption: str) -> dict[str, object]:
    captions = [_table_text(table, "caption") for table in _vergleich_tables()]
    assert captions.count(caption) == 1, captions
    return _vergleich_tables()[captions.index(caption)]


def _header_cells(table: dict[str, object]) -> list[dict[str, object]]:
    header = table["header"]
    assert isinstance(header, list)
    return cast(list[dict[str, object]], header)


def _row_cells(table: dict[str, object]) -> list[dict[str, object]]:
    rows = table["rows"]
    assert isinstance(rows, list)
    return cast(list[dict[str, object]], rows)


def _cells(row: dict[str, object]) -> list[str]:
    cells = row["cells"]
    assert isinstance(cells, list)
    return [str(cell) for cell in cells]


def _cell_spans(row: dict[str, object]) -> list[str]:
    spans = row["colspans"]
    assert isinstance(spans, list)
    return [str(span) for span in spans]


def _scenario_column(table: dict[str, object], header: str) -> int:
    texts = [str(cell["text"]) for cell in _header_cells(table)]
    assert header in texts, (header, texts)
    return texts.index(header) - 1


def test_vergleich_section_has_three_tables_with_captions() -> None:
    tables = _vergleich_tables()
    assert len(tables) == 3
    assert [_table_text(table, "caption") for table in tables] == [
        CAPTION_SOMMER,
        CAPTION_WINTER,
        CAPTION_KOSTEN,
    ]


def test_vergleich_season_tables_have_four_headers_and_criteria_groups() -> None:
    expected_headers = ["Grösse", *(header for header, _ in _vergleich.SCENARIOS.values())]
    summer_criteria = [
        label for key, label in _vergleich.CRITERIA_ROWS.items() if key != "importspitze"
    ]
    for caption, criteria in (
        (CAPTION_SOMMER, summer_criteria),
        (CAPTION_WINTER, list(_vergleich.CRITERIA_ROWS.values())),
    ):
        table = _table_by_caption(caption)
        header = _header_cells(table)
        assert [str(cell["scope"]) for cell in header] == ["col"] * 4, caption
        assert [str(cell["text"]) for cell in header] == expected_headers, caption
        rows = _row_cells(table)
        assert len(rows) == 7 + 1 + len(criteria), caption
        season_rows = rows[:7]
        assert [str(row["scope"]) for row in season_rows] == ["row"] * 7, caption
        assert [str(row["label"]) for row in season_rows] == list(
            _vergleich.SEASON_ROWS.values()
        ), caption
        for row in season_rows:
            assert len(_cells(row)) == 3, (caption, row["label"])
        group = rows[7]
        assert str(group["label"]) == "", caption
        assert str(group["scope"]) == "", caption
        assert _cells(group) == [_vergleich.CRITERIA_HEADER], caption
        assert _cell_spans(group) == ["4"], caption
        criterion_rows = rows[8:]
        assert [str(row["label"]) for row in criterion_rows] == criteria, caption
        for row in criterion_rows:
            assert str(row["scope"]) == "row", (caption, row["label"])
            assert len(_cells(row)) == 3, (caption, row["label"])
        # Der Gruppenkopf ist die einzige Zeile der Saison-Tabelle ohne scope.
        assert [str(row["scope"]) for row in rows].count("") == 1, caption


def test_vergleich_season_cells_match_oracle() -> None:
    for season, caption in (("sommer", CAPTION_SOMMER), ("winter", CAPTION_WINTER)):
        expected = _vergleich.season_cells(DATA, season)
        table = _table_by_caption(caption)
        rows = {str(row["label"]): row for row in _row_cells(table)}
        for scenario, (header, _) in _vergleich.SCENARIOS.items():
            column = _scenario_column(table, header)
            for label, soll in expected[scenario].items():
                ist = _cells(rows[label])[column]
                assert ist == soll, (
                    f"Tabelle {caption}, Zeile {label}, Spalte {header}: Soll {soll!r}, Ist {ist!r}"
                )


def test_vergleich_criteria_cells_match_oracle() -> None:
    # Die 0/0/0-Sommer-Importstunden sind die Aussage (A-11 c): kein Fall
    # importiert am Sommertag; der Abgleich läuft über dieselbe Oracle-Zelle.
    for season, caption in (("sommer", CAPTION_SOMMER), ("winter", CAPTION_WINTER)):
        expected = _vergleich.criteria_rows(DATA, season)
        table = _table_by_caption(caption)
        rows = {str(row["label"]): row for row in _row_cells(table)}
        for scenario, (header, _) in _vergleich.SCENARIOS.items():
            column = _scenario_column(table, header)
            for label, soll in expected[scenario].items():
                ist = _cells(rows[label])[column]
                assert ist == soll, (
                    f"Tabelle {caption}, Zeile {label}, Spalte {header}: Soll {soll!r}, Ist {ist!r}"
                )


def test_vergleich_cost_table_has_nine_rows_and_heute_dash() -> None:
    table = _table_by_caption(CAPTION_KOSTEN)
    assert [str(cell["scope"]) for cell in _header_cells(table)] == ["col"] * 4
    rows = _row_cells(table)
    assert len(rows) == 9
    data_rows = rows[:8]
    labels = [str(row["label"]) for row in data_rows]
    assert labels == [
        *_vergleich.COST_ROWS,
        _vergleich.CAPACITY_ROW,
        _vergleich.TOTAL_ROW,
    ]
    assert labels.index(_vergleich.CAPACITY_ROW) + 1 == labels.index(_vergleich.TOTAL_ROW)
    for row in data_rows:
        assert str(row["scope"]) == "row"
        cells = _cells(row)
        assert len(cells) == 3
        assert cells[0] == _vergleich.DASH, (row["label"], cells[0])
    notice = rows[-1]
    assert str(notice["scope"]) == ""
    assert str(notice["label"]) == ""
    notice_cells = _cells(notice)
    assert len(notice_cells) == 1
    assert _cell_spans(notice) == ["4"]
    for keyword in (
        "keine Totalkosten-Studie",
        "Netzanschluss",
        "Bauzeit",
        "Zins",
        "Betriebskosten",
    ):
        assert keyword in notice_cells[0], keyword


def test_vergleich_total_cells_match_oracle() -> None:
    table = _table_by_caption(CAPTION_KOSTEN)
    rows = {str(row["label"]): row for row in _row_cells(table)}
    total = rows[_vergleich.TOTAL_ROW]
    for scenario, (header, _) in _vergleich.SCENARIOS.items():
        column = _scenario_column(table, header)
        soll = _vergleich.total_row(DATA, scenario)
        ist = _cells(total)[column]
        assert ist == soll, (
            f"Tabelle {CAPTION_KOSTEN}, Zeile {_vergleich.TOTAL_ROW}, Spalte {header}: "
            f"Soll {soll!r}, Ist {ist!r}"
        )


def test_vergleich_capacity_cells_match_oracle() -> None:
    table = _table_by_caption(CAPTION_KOSTEN)
    rows = {str(row["label"]): row for row in _row_cells(table)}
    capacity = rows[_vergleich.CAPACITY_ROW]
    for scenario, (header, _) in _vergleich.SCENARIOS.items():
        column = _scenario_column(table, header)
        soll = _vergleich.capacity_row(DATA, scenario)
        ist = _cells(capacity)[column]
        assert ist == soll, (
            f"Tabelle {CAPTION_KOSTEN}, Zeile {_vergleich.CAPACITY_ROW}, Spalte {header}: "
            f"Soll {soll!r}, Ist {ist!r}"
        )


def test_vergleich_importspitze_is_only_in_the_winter_table() -> None:
    label = _vergleich.CRITERIA_ROWS["importspitze"]
    summer = [str(row["label"]) for row in _row_cells(_table_by_caption(CAPTION_SOMMER))]
    winter = [str(row["label"]) for row in _row_cells(_table_by_caption(CAPTION_WINTER))]
    cost = [str(row["label"]) for row in _row_cells(_table_by_caption(CAPTION_KOSTEN))]
    assert label not in summer, CAPTION_SOMMER
    assert label not in cost, CAPTION_KOSTEN
    assert label in winter, CAPTION_WINTER


def test_vergleich_capacity_row_is_only_in_the_cost_table() -> None:
    label = _vergleich.CAPACITY_ROW
    for caption in (CAPTION_SOMMER, CAPTION_WINTER):
        labels = [str(row["label"]) for row in _row_cells(_table_by_caption(caption))]
        assert label not in labels, caption
    cost = [str(row["label"]) for row in _row_cells(_table_by_caption(CAPTION_KOSTEN))]
    assert label in cost, CAPTION_KOSTEN


def test_vergleich_total_is_not_duplicated_in_season_tables() -> None:
    for caption in (CAPTION_SOMMER, CAPTION_WINTER):
        labels = [str(row["label"]) for row in _row_cells(_table_by_caption(caption))]
        assert _vergleich.TOTAL_ROW not in labels, caption
    cost = [str(row["label"]) for row in _row_cells(_table_by_caption(CAPTION_KOSTEN))]
    assert cost.count(_vergleich.TOTAL_ROW) == 1


def test_vergleich_figure_kosten_lines_have_no_total() -> None:
    figures = _parse().figures
    for section in SECTIONS_KOSTEN.values():
        for figure in figures:
            if figure.get("section") == section:
                assert "Total" not in _kosten(figure), (section, figure["src"])


def test_vergleich_cost_cells_match_investitionskosten_block() -> None:
    expected = _vergleich.cost_cells(DATA)
    table = _table_by_caption(CAPTION_KOSTEN)
    rows = {str(row["label"]): row for row in _row_cells(table)}
    for category, per_scenario in expected.items():
        for scenario, (header, _) in _vergleich.SCENARIOS.items():
            column = _scenario_column(table, header)
            ist = _cells(rows[category])[column]
            soll = per_scenario[scenario]
            assert ist == soll, (
                f"Tabelle {CAPTION_KOSTEN}, Zeile {category}, Spalte {header}: "
                f"Soll {soll!r}, Ist {ist!r}"
            )


def test_vergleich_cost_cells_match_diagram_kosten_lines() -> None:
    figures = _parse().figures
    for scenario, section in SECTIONS_KOSTEN.items():
        kosten = " ".join(_kosten(figure) for figure in figures if figure.get("section") == section)
        block = _vergleich.investitionskosten(DATA, scenario, "winter")
        for category in _vergleich.COST_ROWS:
            entry = block.get(category)
            if entry is None:
                continue
            for part in _vergleich.cost_parts(entry):
                assert part in kosten, (
                    f"Kostenzeile {scenario}, Kategorie {category}: {part!r} fehlt"
                )


def _write_scenario_pair(
    tmp_path: Path,
    prefix: str,
    neubau: dict[str, dict[str, float]],
    kosten: dict[str, Any],
    *,
    winter_neubau: dict[str, dict[str, float]] | None = None,
) -> None:
    for season, block in (
        ("sommer", neubau),
        ("winter", winter_neubau if winter_neubau is not None else neubau),
    ):
        payload = {"bestand_neubau": block, "investitionskosten": kosten}
        (tmp_path / f"{prefix}_{season}.json").write_text(json.dumps(payload), encoding="utf-8")


def _write_criteria_pair(
    tmp_path: Path,
    prefix: str,
    rows: dict[str, list[float]],
    *,
    winter_rows: dict[str, list[float]] | None = None,
) -> None:
    for season, block in (
        ("sommer", rows),
        ("winter", winter_rows if winter_rows is not None else rows),
    ):
        (tmp_path / f"{prefix}_{season}.json").write_text(
            json.dumps({"reihen": block}), encoding="utf-8"
        )


def _write_criteria_scenarios(tmp_path: Path, rows: dict[str, list[float]]) -> None:
    for prefix in ("heute", "zero_basis", "koexistenz"):
        _write_criteria_pair(tmp_path, prefix, rows)


def _series_rows(**values: list[float]) -> dict[str, list[float]]:
    rows = {category: [0.0] for category in _vergleich.GENERATION_ROWS}
    rows.update({"Netzverbrauch": [0.0], "Nettoimport": [0.0]})
    rows.update(values)
    return rows


def test_vergleich_criteria_importstunden_counts_strictly_positive(tmp_path: Path) -> None:
    rows = _series_rows(Nettoimport=[0.0, 0.4, -0.4, 2.0])
    _write_criteria_scenarios(tmp_path, rows)
    expected = _vergleich.criteria_rows(tmp_path, "winter")
    label = _vergleich.CRITERIA_ROWS["importstunden"]
    for scenario in _vergleich.SCENARIOS:
        assert expected[scenario][label] == "2", scenario


def test_vergleich_criteria_importspitze_is_winter_only(tmp_path: Path) -> None:
    rows = _series_rows(Nettoimport=[-1.0, 2.04, 0.0])
    _write_criteria_scenarios(tmp_path, rows)
    label = _vergleich.CRITERIA_ROWS["importspitze"]
    winter = _vergleich.criteria_rows(tmp_path, "winter")
    summer = _vergleich.criteria_rows(tmp_path, "sommer")
    for scenario in _vergleich.SCENARIOS:
        assert winter[scenario][label] == "2,0", scenario
        assert label not in summer[scenario], scenario


def test_vergleich_criteria_percent_is_exact_before_rounding(tmp_path: Path) -> None:
    # 0,501 / 1,999 = 25,06 % → 25. Aus den gerundeten Zellen (1 / 2) wären es 50.
    rows = _series_rows(Kernkraft=[0.501], Thermisch=[1.498])
    _write_criteria_scenarios(tmp_path, rows)
    expected = _vergleich.criteria_rows(tmp_path, "winter")
    label = _vergleich.CRITERIA_ROWS["kernkraft_anteil"]
    for scenario in _vergleich.SCENARIOS:
        assert expected[scenario][label] == "25", scenario
        assert expected[scenario][_vergleich.CRITERIA_ROWS["eigenproduktion"]] == "2", scenario


def test_vergleich_criteria_eigenproduktion_uses_only_generation_rows(tmp_path: Path) -> None:
    rows = _series_rows(
        Netzverbrauch=[1000.0],
        Nettoimport=[500.0],
        **{category: [1.0] for category in _vergleich.GENERATION_ROWS},
    )
    _write_criteria_scenarios(tmp_path, rows)
    expected = _vergleich.criteria_rows(tmp_path, "winter")
    label = _vergleich.CRITERIA_ROWS["eigenproduktion"]
    for scenario in _vergleich.SCENARIOS:
        assert expected[scenario][label] == "6", scenario


def test_vergleich_capacity_counts_all_categories_and_ersatzbau(tmp_path: Path) -> None:
    neubau = {
        "Kernkraft": {"neubau_gw": 1.37, "ersatzbau_gw": 0.69},
        "Thermisch": {"neubau_gw": 1.0},
    }
    kosten = {"Kernkraft": {"chf_pro_kw": {"wert": 5000.0}}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.capacity_row(tmp_path, "mit") == "3,1"


def test_vergleich_capacity_season_identity_ignores_bestand(tmp_path: Path) -> None:
    neubau = {"Kernkraft": {"bestand_gw": 9.0, "neubau_gw": 1.0}}
    winter_neubau = {"Kernkraft": {"bestand_gw": 1.0, "neubau_gw": 1.0}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, {}, winter_neubau=winter_neubau)
    assert _vergleich.capacity_row(tmp_path, "mit") == "1,0"


def test_vergleich_capacity_formats_and_heute_dash(tmp_path: Path) -> None:
    assert _vergleich.capacity_row(tmp_path, "heute") == _vergleich.DASH
    _write_scenario_pair(tmp_path, "zero_basis", {"Kernkraft": {"neubau_gw": 34.914}}, {})
    assert _vergleich.capacity_row(tmp_path, "ohne") == "34,9"
    _write_scenario_pair(tmp_path, "koexistenz", {"Kernkraft": {"neubau_gw": 21.76}}, {})
    assert _vergleich.capacity_row(tmp_path, "mit") == "21,8"


def test_vergleich_total_ignores_bestand_and_missing_cost_entries(tmp_path: Path) -> None:
    neubau = {
        "Kernkraft": {"bestand_gw": 8.0, "neubau_gw": 0.0},
        "Thermisch": {"bestand_gw": 0.0, "neubau_gw": 1.0},
    }
    kosten = {"Kernkraft": {"chf_pro_kw": {"wert": 1000.0}}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.total_row(tmp_path, "mit") == f"0,0{_vergleich.EN_DASH}0,0"


def test_vergleich_total_counts_ersatzbau_as_neubau(tmp_path: Path) -> None:
    neubau = {"Kernkraft": {"neubau_gw": 1.37, "ersatzbau_gw": 0.69}}
    kosten = {"Kernkraft": {"chf_pro_kw": {"wert": 5000.0}}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.total_row(tmp_path, "mit") == f"10,3{_vergleich.EN_DASH}10,3"


def test_vergleich_total_wert_counts_in_both_bounds(tmp_path: Path) -> None:
    neubau = {"Kernkraft": {"neubau_gw": 1.0}}
    kosten = {"Kernkraft": {"chf_pro_kw": {"wert": 1000.0}}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.total_row(tmp_path, "mit") == f"1,0{_vergleich.EN_DASH}1,0"


def test_vergleich_total_band_and_wert_mix_bounds(tmp_path: Path) -> None:
    neubau = {
        "Kernkraft": {"neubau_gw": 1.0},
        "Thermisch": {"neubau_gw": 1.0},
    }
    kosten = {
        "Kernkraft": {"chf_pro_kw": {"von": 100.0, "bis": 200.0}},
        "Thermisch": {"chf_pro_kw": {"wert": 1000.0}},
    }
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.total_row(tmp_path, "mit") == f"1,1{_vergleich.EN_DASH}1,2"


def test_vergleich_total_rounds_only_the_total(tmp_path: Path) -> None:
    neubau = {
        "Kernkraft": {"neubau_gw": 0.1},
        "Thermisch": {"neubau_gw": 0.1},
    }
    kosten = {
        "Kernkraft": {"chf_pro_kw": {"wert": 500.0}},
        "Thermisch": {"chf_pro_kw": {"wert": 500.0}},
    }
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.total_row(tmp_path, "mit") == f"0,1{_vergleich.EN_DASH}0,1"


def test_vergleich_total_half_up_on_0_1_mrd_boundary(tmp_path: Path) -> None:
    neubau = {"Kernkraft": {"neubau_gw": 0.1}}
    _write_scenario_pair(
        tmp_path,
        "koexistenz",
        neubau,
        {"Kernkraft": {"chf_pro_kw": {"wert": 2500.0}}},
    )
    assert _vergleich.total_row(tmp_path, "mit") == f"0,3{_vergleich.EN_DASH}0,3"
    _write_scenario_pair(
        tmp_path,
        "zero_basis",
        neubau,
        {"Kernkraft": {"chf_pro_kw": {"wert": 1400.0}}},
    )
    assert _vergleich.total_row(tmp_path, "ohne") == f"0,1{_vergleich.EN_DASH}0,1"


def test_vergleich_total_formats_comma_dash_and_apostrophe(tmp_path: Path) -> None:
    neubau = {"Kernkraft": {"neubau_gw": 1.0}}
    kosten = {"Kernkraft": {"chf_pro_kw": {"von": 999_900.0, "bis": 1_000_100.0}}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten)
    assert _vergleich.total_row(tmp_path, "mit") == f"999,9{_vergleich.EN_DASH}1'000,1"


def test_vergleich_total_season_identity_uses_neubau_capacities(tmp_path: Path) -> None:
    neubau = {"Kernkraft": {"bestand_gw": 9.0, "neubau_gw": 1.0}}
    winter_neubau = {"Kernkraft": {"bestand_gw": 1.0, "neubau_gw": 1.0}}
    kosten = {"Kernkraft": {"chf_pro_kw": {"wert": 1000.0}}}
    _write_scenario_pair(tmp_path, "koexistenz", neubau, kosten, winter_neubau=winter_neubau)
    assert _vergleich.total_row(tmp_path, "mit") == f"1,0{_vergleich.EN_DASH}1,0"


def test_vergleich_cost_blocks_and_lines_are_identical_between_seasons() -> None:
    for scenario in SECTIONS_KOSTEN:
        sommer = _vergleich.investitionskosten(DATA, scenario, "sommer")
        winter = _vergleich.investitionskosten(DATA, scenario, "winter")
        assert sommer == winter, scenario
    figures = _parse().figures
    for section in SECTIONS_KOSTEN.values():
        lines = [_kosten(figure) for figure in figures if figure.get("section") == section]
        assert len(lines) == 2
        assert lines[0] == lines[1], section


def test_vergleich_intro_links_methodik_and_names_reference_days() -> None:
    parser = _parse()
    assert "#methodik" in parser.section_links.get("vergleich", [])
    intro = " ".join(" ".join(parser.section_intros["vergleich"]).split())
    assert "2024-08-20" in intro, intro
    assert "2024-01-23" in intro, intro


def test_methodik_documents_vergleich_aggregation_and_rounding() -> None:
    methodik = " ".join(" ".join(_parse().section_text["methodik"]).split())
    for keyword in (
        "Vergleichstabellen",
        "Maximum der 24 Stundenwerte",
        "Tagessumme",
        "1 GW über eine Stunde = 1 GWh",
        "Nettoimport-Spanne",
        "kaufmännisch",
        "ROUND_HALF_UP",
        "0,1 GW",
        "ganze GWh",
        "unter 0,5 GWh",
        "gerundet 0",
        "massgebend",
        "Kurerklärung",
        "alt-Text",
        "Kapazität × Kostensatz",
        "Bandbreiten",
        "Ersatzbau",
        "0,1 Mrd.",
        "keine Totalkosten-Studie",
        "Importspitze",
        "Wintertabelle",
        "Exportüberschuss",
        "Importstunden",
        "strikt über null",
        "Eigenproduktion",
        "sechs Tagessummen",
        "Kernkraft-Anteil",
        "exakt gerechnet",
        "ganze Prozent",
        "Neubau-Kapazität",
        "Neubau plus Ersatzbau",
        "Kapazitätsbasis des Totals",
        "Versorgungssicherheit-Risiko",
        "CO2",
        "Netzstabilität",
        "keine publizierten Werte",
    ):
        assert keyword in methodik, keyword


def test_vergleich_table_css_keeps_four_columns_without_cards() -> None:
    style = STYLE.read_text(encoding="utf-8")
    table_rule = re.search(r"(?<![-\w.])table\s*\{([^}]*)\}", style)
    assert table_rule, "keine table-Regel in style.css"
    declarations = " ".join(table_rule.group(1).split())
    assert "width: 100%" in declarations
    assert "border-collapse: collapse" in declarations
    cell_rule = re.search(r"th,\s*td\s*\{([^}]*)\}", style)
    assert cell_rule, "keine th/td-Regel in style.css"
    relevant = f"{declarations} {' '.join(cell_rule.group(1).split())}"
    assert "min-width" not in relevant
    assert "nowrap" not in relevant
    assert "white-space" not in relevant


def test_vergleich_oracle_rounds_half_up_away_from_zero() -> None:
    assert _vergleich.format_peak(0.15) == "0,2"
    assert _vergleich.format_peak(-0.15) == "\u22120,2"
    assert _vergleich.format_peak(14.44) == "14,4"
    assert _vergleich.format_energy([0.5]) == "1"
    assert _vergleich.format_energy([0.4]) == "0"
    assert _vergleich.format_energy([-0.4]) == "0"
    assert _vergleich.format_percent(24.5) == "25"
    assert _vergleich.format_percent(24.4) == "24"
    assert _vergleich.format_percent(-0.4) == "0"


def test_vergleich_oracle_formats_de_ch() -> None:
    assert _vergleich.format_peak(-5.2) == "\u22125,2"
    assert _vergleich.format_energy([1234.0]) == "1'234"
    assert _vergleich.format_energy([-1234.0]) == "\u22121'234"
    assert _vergleich.format_percent(1234.0) == "1'234"
    assert _vergleich.format_percent(-5.5) == "\u22126"
    assert _vergleich.format_span([-5.2, -0.3]) == "\u22125,2 bis \u22120,3 GW"
    entry = {
        "chf_pro_kw": {"von": 5000.0, "bis": 12000.0},
        "anker": {"wert": 8780.0},
    }
    assert _vergleich.format_cost_entry(entry) == "5'000\u201312'000 (Anker 8'780)"
    assert _vergleich.cost_parts({"chf_pro_kw": {"wert": 755.0}}) == ("755",)
