"""Generator: Stapelmathematik, Achsen, Muster, Barrierefreiheit (FR-005/006, NFR-003/004)."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

from generators import svg_charts
from generators.data_format import load, validate, validate_file
from generators.prepare_common import BESTAND_HINWEIS
from generators.svg_charts import CATEGORIES, DataError, generate_svg, stack_bands

NS = "{http://www.w3.org/2000/svg}"


def _pv(peak: float) -> list[float]:
    shape = [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.1,
        0.2,
        0.4,
        0.6,
        0.8,
        0.95,
        1.0,
        1.0,
        0.95,
        0.85,
        0.7,
        0.55,
        0.4,
        0.25,
        0.1,
        0.0,
        0.0,
        0.0,
        0.0,
    ]
    return [round(value * peak, 3) for value in shape]


def _payload(pv_peak: float = 1.4) -> dict[str, Any]:
    return {
        "meta": {
            "quelle": "Testquelle",
            "quell_url": "https://example.org/daten",
            "abrufdatum": "2026-11-30",
            "herleitung": "Testherleitung",
            "hinweise": [BESTAND_HINWEIS],
            "kategorien": list(CATEGORIES),
            "einheit": "GW",
        },
        "stunden": list(range(24)),
        "reihen": {
            "Kernkraft": [1.2] * 24,
            "Thermisch": [0.4] * 24,
            "Laufwasserkraft": [0.5] * 24,
            "Speicherwasserkraft": [0.3] * 24,
            "Windkraft": [0.2] * 24,
            "Photovoltaik": _pv(pv_peak),
            "Netzverbrauch": [3.2] * 24,
            "Nettoimport": [-0.3] * 6 + [0.0] * 6 + [0.5] * 6 + [0.2] * 6,
        },
    }


def _root(svg: str) -> ET.Element:
    return ET.fromstring(svg)


def _texts(root: ET.Element) -> list[str]:
    return [element.text or "" for element in root.iter(NS + "text")]


def test_stack_bands_sum_to_upper_edge() -> None:
    reihen = _payload()["reihen"]
    bands = stack_bands(reihen)
    assert len(bands) == 24
    for hour, hour_bands in enumerate(bands):
        assert hour_bands[0][0] == 0
        for index, (lower, upper) in enumerate(hour_bands):
            if index:
                assert lower == hour_bands[index - 1][1]
            assert upper - lower == pytest.approx(reihen[CATEGORIES[index]][hour])
        assert hour_bands[-1][1] == pytest.approx(
            sum(reihen[category][hour] for category in CATEGORIES)
        )


def test_category_order_bottom_to_top() -> None:
    assert CATEGORIES == (
        "Kernkraft",
        "Thermisch",
        "Laufwasserkraft",
        "Speicherwasserkraft",
        "Windkraft",
        "Photovoltaik",
    )
    root = _root(generate_svg(_payload()))
    areas = [path for path in root.iter(NS + "path") if path.get("data-category")]
    assert [area.get("data-category") for area in areas] == list(CATEGORIES)


def test_viewbox_and_minimum_font_size() -> None:
    root = _root(generate_svg(_payload()))
    assert root.get("viewBox") == "0 0 640 620"
    sizes = []
    for element in root.iter():
        raw_size = element.get("font-size")
        if raw_size:
            sizes.append(float(raw_size))
    assert sizes
    assert min(sizes) >= 20


def test_x_axis_runs_from_zero_to_twentyfour() -> None:
    root = _root(generate_svg(_payload()))
    axis = next(group for group in root.iter(NS + "g") if group.get("class") == "x-axis")
    assert [text.text for text in axis.iter(NS + "text")] == ["0", "6", "12", "18", "24"]


def test_netzverbrauch_line_and_nettoimport_strip() -> None:
    root = _root(generate_svg(_payload()))
    lines = [line for line in root.iter(NS + "polyline") if line.get("class") == "netzverbrauch"]
    assert len(lines) == 1
    assert lines[0].get("stroke-width") == "3"
    assert any(path.get("class") == "nettoimport" for path in root.iter(NS + "path"))
    assert any(line.get("class") == "nettoimport-zero" for line in root.iter(NS + "line"))
    assert "Netzverbrauch" in _texts(root)
    assert "Nettoimport (GW)" in _texts(root)


def test_patterns_and_area_borders() -> None:
    assert svg_charts.PATTERNS == {
        "Kernkraft": "horizontal",
        "Thermisch": "dots",
        "Laufwasserkraft": None,
        "Speicherwasserkraft": "diagonal_up",
        "Windkraft": "diagonal_down",
        "Photovoltaik": "vertical",
    }
    root = _root(generate_svg(_payload()))
    expected_ids = [
        f"muster-{category}" for category in CATEGORIES if svg_charts.PATTERNS[category]
    ]
    assert [pattern.get("id") for pattern in root.iter(NS + "pattern")] == expected_ids

    areas = [path for path in root.iter(NS + "path") if path.get("data-category")]
    for area in areas:
        category = area.get("data-category")
        assert category is not None
        assert area.get("stroke-width") == "1.5"
        if svg_charts.PATTERNS[category] is None:
            assert area.get("fill") == svg_charts.PALETTE[category]["fill"]
        else:
            assert area.get("fill") == f"url(#muster-{category})"


def test_seasonal_axis_is_identical_across_three_fixtures() -> None:
    datasets = [_payload(pv_peak=peak) for peak in (1.0, 2.0, 1.4)]
    individual = {_root(generate_svg(data)).get("data-y-max") for data in datasets}
    assert len(individual) > 1

    y_max = svg_charts.season_y_max(datasets)
    shared = {_root(generate_svg(data, y_max=y_max)).get("data-y-max") for data in datasets}
    assert shared == {str(int(y_max))}


def test_output_is_valid_xml() -> None:
    root = _root(generate_svg(_payload()))
    assert root.tag == NS + "svg"


def test_invalid_data_is_rejected() -> None:
    payload = _payload()
    payload["reihen"]["Kernkraft"] = payload["reihen"]["Kernkraft"][:-1]
    with pytest.raises(DataError):
        generate_svg(payload)


def test_fixture_roundtrip_from_data_file_to_svg_file(tmp_path: Path) -> None:
    data_path = tmp_path / "heute_sommer.json"
    data_path.write_text(json.dumps(_payload()), encoding="utf-8")
    assert validate_file(data_path) == []

    svg_path = tmp_path / "heute_sommer.svg"
    svg_path.write_text(generate_svg(load(data_path)), encoding="utf-8")
    assert svg_path.is_file()
    assert _root(svg_path.read_text(encoding="utf-8")).get("data-y-max") is not None


# --- Teilband-Kodierung Bestand/Neubau/Ersatzbau (#7.2, FR-011, NFR-004) ---

LIGHTENED_BY_DESIGN = {
    "Kernkraft": "#8CC0DC",
    "Thermisch": "#ECB78C",
    "Laufwasserkraft": "#B3DDF5",
    "Speicherwasserkraft": "#8CD3C0",
    "Windkraft": "#CBCBCB",
    "Photovoltaik": "#F8F3AA",
}


def _split_entry(bands: dict[str, list[float]], **extra: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "bestand_gw": 1.0,
        "neubau_gw": 0.5,
        "reihen": bands,
        "herleitung": "Testherleitung",
        "fundstellen": [{"fundstelle": "Testfundstelle", "zitat": "Testzitat"}],
    }
    entry.update(extra)
    return entry


def _kosten_entry(category: str) -> dict[str, Any]:
    if category == "Kernkraft":
        return {
            "chf_pro_kw": {"von": 5000, "bis": 12000},
            "quelle": "Testquelle",
            "fundstelle": "Testfundstelle",
            "preisstand": "2025",
            "anker": {"wert": 8780, "quelle": "Testanker"},
        }
    return {
        "chf_pro_kw": {"wert": 1000},
        "quelle": "Testquelle",
        "fundstelle": "Testfundstelle",
        "preisstand": "2020",
    }


def _split_payload(
    *, ersatzbau: bool = False, all_bestand: str | None = "Laufwasserkraft"
) -> dict[str, Any]:
    payload = _payload()
    reihen = payload["reihen"]
    split: dict[str, Any] = {}
    kosten: dict[str, Any] = {}
    for category in CATEGORIES:
        series = [float(value) for value in reihen[category]]
        if category == all_bestand:
            bands = {"bestand": series, "neubau": [0.0] * 24}
            bestand_gw, neubau_gw = 4.0, 0.0
        elif category == "Kernkraft" and ersatzbau:
            bands = {
                "bestand": [0.6] * 24,
                "ersatzbau": [0.2] * 24,
                "neubau": [0.4] * 24,
            }
            bestand_gw, neubau_gw = 0.6, 0.4
        else:
            bestand = [round(value * 0.6, 3) for value in series]
            neubau = [round(value - lower, 3) for value, lower in zip(series, bestand, strict=True)]
            bands = {"bestand": bestand, "neubau": neubau}
            bestand_gw, neubau_gw = 1.0, 0.5
        extra: dict[str, Any] = {}
        if category == "Kernkraft" and ersatzbau:
            extra["ersatzbau_gw"] = 0.2
        split[category] = _split_entry(bands, bestand_gw=bestand_gw, neubau_gw=neubau_gw, **extra)
        if neubau_gw > 0:
            kosten[category] = _kosten_entry(category)
    payload["bestand_neubau"] = split
    payload["investitionskosten"] = kosten
    return payload


def _group(root: ET.Element, class_name: str) -> ET.Element:
    return next(group for group in root.iter(NS + "g") if group.get("class") == class_name)


def _paths(root: ET.Element) -> list[ET.Element]:
    return list(root.iter(NS + "path"))


def _luminance(color: str) -> float:
    raw = color.lstrip("#")
    channels = [int(raw[index : index + 2], 16) / 255 for index in (0, 2, 4)]

    def linear(value: float) -> float:
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(value) for value in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_partial_bands_stack_inside_category_slot() -> None:
    payload = _split_payload(ersatzbau=True)
    reihen = payload["reihen"]
    stacked = stack_bands(reihen)
    partial = svg_charts.stack_partial_bands(reihen, payload["bestand_neubau"])

    for hour in range(24):
        for index, category in enumerate(CATEGORIES):
            bands = partial[hour][category]
            assert bands
            assert bands[0][1] == pytest.approx(stacked[hour][index][0])
            assert bands[-1][2] == pytest.approx(stacked[hour][index][1])
            for lower_band, upper_band in zip(bands, bands[1:], strict=False):
                assert upper_band[1] == pytest.approx(lower_band[2])

    kernkraft = partial[0]["Kernkraft"]
    assert [band for band, _, _ in kernkraft] == ["bestand", "ersatzbau", "neubau"]

    root = _root(generate_svg(payload))
    drawn = {
        path.get("data-band")
        for path in _paths(root)
        if path.get("data-category") == "Kernkraft" and path.get("data-band")
    }
    assert drawn == {"bestand", "ersatzbau", "neubau"}


def test_upper_edges_unchanged_by_split() -> None:
    base = _payload()
    split = _split_payload(ersatzbau=True)
    assert stack_bands(base["reihen"]) == stack_bands(split["reihen"])
    assert svg_charts.season_y_max([base]) == svg_charts.season_y_max([split])


def test_bestand_band_reuses_category_encoding() -> None:
    root = _root(generate_svg(_split_payload(ersatzbau=True)))
    bestand = [
        path
        for path in _paths(root)
        if path.get("data-band") == "bestand" and path.get("data-category")
    ]
    assert len(bestand) == len(CATEGORIES)
    for path in bestand:
        category = path.get("data-category")
        assert category is not None
        expected = (
            svg_charts.PALETTE[category]["fill"]
            if svg_charts.PATTERNS[category] is None
            else f"url(#muster-{category})"
        )
        assert path.get("fill") == expected
        assert path.get("stroke-width") == "1.5"

    patterns = {pattern.get("id"): pattern for pattern in root.iter(NS + "pattern")}
    for category in CATEGORIES:
        if svg_charts.PATTERNS[category]:
            assert patterns[f"muster-{category}"].get("width") == "10"
            assert patterns[f"muster-{category}"].get("height") == "10"


def test_heute_payload_has_no_partial_bands() -> None:
    root = _root(generate_svg(_payload()))
    assert not [path for path in _paths(root) if path.get("data-band")]
    pattern_ids = {pattern.get("id") for pattern in root.iter(NS + "pattern")}
    assert "muster-neubau" not in pattern_ids
    assert "muster-ersatzbau" not in pattern_ids

    legend = _group(root, "legend")
    rows = {float(text.get("y", "0")) for text in legend.iter(NS + "text")}
    assert {516, 540, 564, 588} <= rows
    assert 610 not in rows
    assert not {"Bestand", "Ersatzbau", "Neubau"} & set(_texts(root))


def test_neubau_and_ersatzbau_use_design_lightened_fills() -> None:
    assert svg_charts.LIGHTENED == LIGHTENED_BY_DESIGN
    root = _root(generate_svg(_split_payload(ersatzbau=True, all_bestand=None)))

    fills = {
        group.get("fill")
        for group in root.iter(NS + "g")
        if "band-fill" in (group.get("class") or "").split()
    }
    assert set(LIGHTENED_BY_DESIGN.values()) <= fills

    patterns = {pattern.get("id"): pattern for pattern in root.iter(NS + "pattern")}
    category_ids = {
        f"muster-{category}" for category in CATEGORIES if svg_charts.PATTERNS[category]
    }
    assert set(patterns) - category_ids == {"muster-neubau", "muster-ersatzbau"}
    for pattern_id in ("muster-neubau", "muster-ersatzbau"):
        assert patterns[pattern_id].get("width") == "14"
        assert patterns[pattern_id].get("height") == "14"
    assert len(list(patterns["muster-neubau"].iter(NS + "line"))) == 2
    assert len(list(patterns["muster-ersatzbau"].iter(NS + "circle"))) == 1

    motifs = {
        element.get("data-band"): element.get("fill")
        for element in root.iter()
        if "band-motif" in (element.get("class") or "").split()
    }
    assert motifs == {
        "neubau": "url(#muster-neubau)",
        "ersatzbau": "url(#muster-ersatzbau)",
    }


def test_motif_lines_and_borders_meet_contrast() -> None:
    for lightened in LIGHTENED_BY_DESIGN.values():
        assert _contrast(lightened, svg_charts.TEXT_COLOR) >= 3

    root = _root(generate_svg(_split_payload(ersatzbau=True, all_bestand=None)))
    boundaries = [
        element
        for element in root.iter()
        if {"band-shape", "band-motif"} & set((element.get("class") or "").split())
    ]
    assert boundaries
    for element in boundaries:
        assert element.get("stroke") == svg_charts.TEXT_COLOR
        assert element.get("stroke-width") == "1.5"

    patterns = {pattern.get("id"): pattern for pattern in root.iter(NS + "pattern")}
    for line in patterns["muster-neubau"].iter(NS + "line"):
        assert line.get("stroke") == svg_charts.TEXT_COLOR
    for dot in patterns["muster-ersatzbau"].iter(NS + "circle"):
        assert dot.get("fill") == svg_charts.TEXT_COLOR


def test_labels_on_lightened_fills_are_dark() -> None:
    payload = _split_payload(ersatzbau=False)
    entry = payload["bestand_neubau"]["Kernkraft"]
    entry["reihen"] = {"bestand": [0.1] * 24, "neubau": [1.1] * 24}
    entry["bestand_gw"] = 0.1
    entry["neubau_gw"] = 1.1

    root = _root(generate_svg(payload))
    labels = _group(root, "direct-labels")
    kernkraft = next(text for text in labels.iter(NS + "text") if text.text == "Kernkraft")
    assert kernkraft.get("fill") == svg_charts.TEXT_COLOR


def test_legend_rows_moved_and_partial_row_only_in_2050() -> None:
    today = _root(generate_svg(_payload()))
    two_band = _root(generate_svg(_split_payload(ersatzbau=False)))
    three_band = _root(generate_svg(_split_payload(ersatzbau=True)))

    for root, expected in (
        (two_band, {"Bestand", "Neubau"}),
        (three_band, {"Bestand", "Ersatzbau", "Neubau"}),
    ):
        legend = _group(root, "legend")
        state_texts = [
            text
            for text in legend.iter(NS + "text")
            if text.text in {"Bestand", "Ersatzbau", "Neubau"}
        ]
        assert {text.text for text in state_texts} == expected
        assert all(float(text.get("y", "0")) == 610 for text in state_texts)

    legend = _group(three_band, "legend")
    bestand_swatch = next(
        rect
        for rect in legend.iter(NS + "rect")
        if "legend-band-bestand" in (rect.get("class") or "")
    )
    assert bestand_swatch.get("fill") == "#8C8C8C"
    for band in ("neubau", "ersatzbau"):
        base = next(
            rect
            for rect in legend.iter(NS + "rect")
            if (rect.get("class") or "") == f"legend-band legend-band-{band}"
        )
        assert base.get("fill") == "#CBCBCB"
        motif = next(
            rect
            for rect in legend.iter(NS + "rect")
            if f"legend-band-{band}" in (rect.get("class") or "")
            and "legend-band-motif" in (rect.get("class") or "")
        )
        assert motif.get("fill") == f"url(#muster-{band})"

    today_legend = _group(today, "legend")
    assert not [
        rect
        for rect in today_legend.iter(NS + "rect")
        if "legend-band" in (rect.get("class") or "")
    ]


def test_partial_band_row_inside_viewbox_and_min_font() -> None:
    root = _root(generate_svg(_split_payload(ersatzbau=True)))
    assert root.get("viewBox") == "0 0 640 620"

    legend = _group(root, "legend")
    for element in legend.iter():
        raw_size = element.get("font-size")
        if raw_size:
            assert float(raw_size) >= 20
        if element.tag == NS + "text":
            assert 0 <= float(element.get("x", "0")) <= 640
            assert 0 <= float(element.get("y", "0")) <= 620
        elif element.tag == NS + "rect":
            x = float(element.get("x", "0"))
            y = float(element.get("y", "0"))
            width = float(element.get("width", "0"))
            height = float(element.get("height", "0"))
            assert x >= 0 and y >= 0
            assert x + width <= 640 and y + height <= 620


def test_null_neubau_draws_no_degenerate_path() -> None:
    payload = _split_payload(all_bestand="Laufwasserkraft")
    root = _root(generate_svg(payload))
    drawn = [path for path in _paths(root) if path.get("data-category") == "Laufwasserkraft"]
    assert len(drawn) == 1
    assert drawn[0].get("data-band") == "bestand"


def test_zero_nuclear_ohne_draws_nothing() -> None:
    payload = _split_payload(ersatzbau=False, all_bestand=None)
    payload["reihen"]["Kernkraft"] = [0.0] * 24
    entry = payload["bestand_neubau"]["Kernkraft"]
    entry["bestand_gw"] = 0.0
    entry["neubau_gw"] = 0.0
    entry["reihen"] = {"bestand": [0.0] * 24, "neubau": [0.0] * 24}
    payload["investitionskosten"].pop("Kernkraft", None)
    assert validate(payload) == []

    svg = generate_svg(payload)
    root = _root(svg)
    assert not [path for path in _paths(root) if path.get("data-category") == "Kernkraft"]
    labels = _group(root, "direct-labels")
    assert "Kernkraft" not in [text.text for text in labels.iter(NS + "text")]
    assert "CHF" not in svg
    assert "investitionskosten" not in svg
    assert "chf_pro_kw" not in svg


def test_split_fixture_svg_stays_in_budget() -> None:
    svg = generate_svg(_split_payload(ersatzbau=True))
    size = len(svg.encode("utf-8"))
    assert size <= 25 * 1024


def test_committed_charts_show_partial_bands_and_stay_in_budget() -> None:
    root = Path(__file__).resolve().parents[1]
    charts = root / "assets" / "charts"
    names_2050 = [
        "zero_basis_sommer.svg",
        "zero_basis_winter.svg",
        "koexistenz_sommer.svg",
        "koexistenz_winter.svg",
    ]
    names_heute = ["heute_sommer.svg", "heute_winter.svg"]

    for name in names_2050:
        path = charts / name
        size = path.stat().st_size
        assert 10 * 1024 <= size <= 25 * 1024, name
        svg_root = ET.parse(path).getroot()
        pattern_ids = {pattern.get("id") for pattern in svg_root.iter(NS + "pattern")}
        assert "muster-neubau" in pattern_ids, name
        assert any(path_.get("data-band") for path_ in svg_root.iter(NS + "path")), name
        legend = _group(svg_root, "legend")
        assert any(text.get("y") == "610.00" for text in legend.iter(NS + "text")), name

    for name in names_heute:
        context = ET.parse(charts / name)
        svg_root = context.getroot()
        assert not [path_ for path_ in svg_root.iter(NS + "path") if path_.get("data-band")]
        pattern_ids = {pattern.get("id") for pattern in svg_root.iter(NS + "pattern")}
        assert "muster-neubau" not in pattern_ids
        assert "muster-ersatzbau" not in pattern_ids
