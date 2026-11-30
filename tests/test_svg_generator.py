"""Generator: Stapelmathematik, Achsen, Muster, Barrierefreiheit (FR-005/006, NFR-003/004)."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

from generators import svg_charts
from generators.svg_charts import CATEGORIES, DataError, generate_svg, stack_bands
from scripts.validate_data import load, validate_file

NS = "{http://www.w3.org/2000/svg}"
ROOT = Path(__file__).resolve().parents[1]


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
            "hinweise": [],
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


def test_seasonal_axis_is_identical_across_committed_charts() -> None:
    for season in ("sommer", "winter"):
        charts = sorted((ROOT / "assets" / "charts").glob(f"*_{season}.svg"))
        assert len(charts) >= 2
        maxima: set[str] = set()
        for chart in charts:
            match = re.search(r'data-y-max="(\d+)"', chart.read_text(encoding="utf-8"))
            assert match is not None, chart
            maxima.add(match.group(1))
        assert len(maxima) == 1, (season, maxima)
