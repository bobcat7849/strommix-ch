"""Validator: akzeptiert konforme Fixtures, lehnt Defekte ab (AC 4, NFR-006)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from generators.data_format import CATEGORIES, DataError, load, validate
from scripts.validate_data import main


def _payload(**meta_updates: Any) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "quelle": "Testquelle",
        "quell_url": "https://example.org/daten",
        "abrufdatum": "2026-11-30",
        "herleitung": "Testherleitung",
        "hinweise": [],
        "kategorien": list(CATEGORIES),
        "einheit": "GW",
    }
    meta.update(meta_updates)
    return {
        "meta": meta,
        "stunden": list(range(24)),
        "reihen": {
            "Kernkraft": [1.0] * 24,
            "Thermisch": [0.4] * 24,
            "Laufwasserkraft": [0.5] * 24,
            "Speicherwasserkraft": [0.3] * 24,
            "Windkraft": [0.2] * 24,
            "Photovoltaik": (
                [0.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.3, 0.6]
                + [0.8] * 9
                + [0.5, 0.3, 0.1, 0.0, 0.0, 0.0, 0.0]
            ),
            "Netzverbrauch": [3.0] * 24,
            "Nettoimport": [0.1] * 6 + [0.0] * 6 + [-0.2] * 6 + [0.3] * 6,
        },
    }


def test_valid_payload_is_accepted() -> None:
    assert validate(_payload()) == []


def test_negative_nettoimport_is_accepted() -> None:
    payload = _payload()
    payload["reihen"]["Nettoimport"] = [-0.5] * 24
    assert validate(payload) == []


@pytest.mark.parametrize("key", ["quelle", "quell_url", "abrufdatum", "herleitung"])
def test_missing_required_meta_is_rejected(key: str) -> None:
    payload = _payload()
    del payload["meta"][key]
    errors = validate(payload)
    assert any(f"meta.{key}" in error for error in errors)


def test_wrong_series_length_is_rejected() -> None:
    payload = _payload()
    payload["reihen"]["Kernkraft"] = payload["reihen"]["Kernkraft"][:-1]
    assert validate(payload)


def test_wrong_category_order_is_rejected() -> None:
    payload = _payload()
    payload["meta"]["kategorien"] = list(reversed(CATEGORIES))
    assert validate(payload)


def test_negative_production_is_rejected() -> None:
    payload = _payload()
    payload["reihen"]["Kernkraft"][0] = -0.1
    assert validate(payload)


def test_cli_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    valid = tmp_path / "valid.json"
    valid.write_text(json.dumps(_payload()), encoding="utf-8")
    assert main([str(valid)]) == 0

    invalid = tmp_path / "invalid.json"
    payload = _payload()
    payload["reihen"]["Photovoltaik"] = payload["reihen"]["Photovoltaik"][:-1]
    invalid.write_text(json.dumps(payload), encoding="utf-8")
    assert main([str(invalid)]) == 1
    assert "24 Werte" in capsys.readouterr().err


def test_load_reports_broken_json(tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(DataError):
        load(broken)
