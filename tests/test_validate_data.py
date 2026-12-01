"""Validator: akzeptiert konforme Fixtures, lehnt Defekte ab (AC 4, NFR-006)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from generators.data_format import CATEGORIES, DataError, load, validate
from generators.prepare_common import BESTAND_HINWEIS
from scripts.validate_data import main


def _payload(**meta_updates: Any) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "quelle": "Testquelle",
        "quell_url": "https://example.org/daten",
        "abrufdatum": "2026-11-30",
        "herleitung": "Testherleitung",
        "hinweise": [BESTAND_HINWEIS],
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


def _fundstelle() -> dict[str, str]:
    return {
        "dokument": "Testdokument",
        "abschnitt": "Testabschnitt",
        "fundstelle": "Testseite 1",
        "zitat": "Testzitat",
    }


def _split_entry(
    payload: dict[str, Any],
    category: str,
    *,
    bestand_gw: float = 1.0,
    neubau_gw: float = 0.0,
    ersatzbau_gw: float | None = None,
) -> dict[str, Any]:
    series = payload["reihen"][category]
    parts: dict[str, float] = {"bestand": bestand_gw, "neubau": neubau_gw}
    if ersatzbau_gw is not None:
        parts["ersatzbau"] = ersatzbau_gw
    total = sum(parts.values())
    bands: dict[str, list[float]] = {}
    if total <= 0:
        for name in parts:
            bands[name] = [0.0] * 24
    else:
        for name, gw in parts.items():
            bands[name] = [round(value * gw / total, 3) for value in series]
        others = [name for name in bands if name != "neubau"]
        bands["neubau"] = [
            round(value - sum(bands[name][hour] for name in others), 3)
            for hour, value in enumerate(series)
        ]
    entry: dict[str, Any] = {
        "bestand_gw": bestand_gw,
        "neubau_gw": neubau_gw,
        "reihen": bands,
        "herleitung": "Testherleitung",
        "fundstellen": [_fundstelle()],
    }
    if ersatzbau_gw is not None:
        entry["ersatzbau_gw"] = ersatzbau_gw
    return entry


def _split_payload() -> dict[str, Any]:
    payload = _payload()
    payload["bestand_neubau"] = {
        category: _split_entry(payload, category) for category in CATEGORIES
    }
    return payload


def _cost(wert: float | None = None, **overrides: Any) -> dict[str, Any]:
    chf_pro_kw: dict[str, float] = (
        {"wert": wert} if wert is not None else {"von": 1000, "bis": 2000}
    )
    entry: dict[str, Any] = {
        "chf_pro_kw": chf_pro_kw,
        "quelle": "Testquelle",
        "fundstelle": "Teststelle",
        "preisstand": "2020",
    }
    entry.update(overrides)
    return entry


def _nuclear_cost() -> dict[str, Any]:
    return _cost(None, von=5000, bis=12000, anker={"wert": 8780, "quelle": "Axpo"})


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


def test_bestand_neubau_sums_to_category_series() -> None:
    payload = _split_payload()
    assert validate(payload) == []

    # Drei-Band-Kernkraft (Bestand, Ersatzbau, Neubau) ebenfalls akzeptiert.
    kern = _split_entry(payload, "Kernkraft", bestand_gw=0.5, neubau_gw=0.3, ersatzbau_gw=0.2)
    payload["bestand_neubau"]["Kernkraft"] = kern
    payload["investitionskosten"] = {"Kernkraft": _nuclear_cost()}
    assert validate(payload) == []


def test_bestand_neubau_sum_violation_is_rejected() -> None:
    payload = _split_payload()
    payload["bestand_neubau"]["Kernkraft"]["reihen"]["neubau"][3] += 0.002
    errors = validate(payload)
    assert any("Kernkraft" in error for error in errors)

    # Genau die 1-MW-Rundung bleibt zulaessig, ein halber MW nicht.
    payload = _split_payload()
    payload["bestand_neubau"]["Kernkraft"]["reihen"]["neubau"][3] += 0.001
    assert validate(payload) == []

    payload = _split_payload()
    payload["bestand_neubau"]["Kernkraft"]["reihen"]["neubau"][3] = 0.0005
    errors = validate(payload)
    assert any("1 MW" in error for error in errors)


def test_ersatzbau_only_for_nuclear_is_rejected() -> None:
    payload = _split_payload()
    payload["bestand_neubau"]["Thermisch"]["ersatzbau_gw"] = 0.1
    payload["bestand_neubau"]["Thermisch"]["reihen"]["ersatzbau"] = [0.1] * 24
    errors = validate(payload)
    assert any("Thermisch" in error and "ersatzbau" in error for error in errors)

    payload = _split_payload()
    payload["bestand_neubau"]["Kernkraft"] = _split_entry(
        payload, "Kernkraft", bestand_gw=0.5, neubau_gw=0.3, ersatzbau_gw=0.2
    )
    payload["investitionskosten"] = {"Kernkraft": _nuclear_cost()}
    assert validate(payload) == []


def test_unknown_or_non_finite_split_values_are_rejected() -> None:
    payload = _split_payload()
    payload["bestand_neubau"]["Braunkohle"] = payload["bestand_neubau"].pop("Thermisch")
    assert any("unbekannte Kategorien" in error for error in validate(payload))

    payload = _split_payload()
    payload["bestand_neubau"]["Kernkraft"]["bestand_gw"] = -0.5
    assert validate(payload)

    for bad in (float("nan"), float("inf")):
        payload = _split_payload()
        payload["bestand_neubau"]["Kernkraft"]["reihen"]["bestand"][0] = bad
        assert validate(payload)


def test_investitionskosten_only_with_neubau_above_zero() -> None:
    payload = _split_payload()
    payload["investitionskosten"] = {"Thermisch": _cost(755.0)}
    assert any("Thermisch" in error for error in validate(payload))

    payload = _split_payload()
    payload["bestand_neubau"]["Photovoltaik"] = _split_entry(
        payload, "Photovoltaik", bestand_gw=1.0, neubau_gw=1.0
    )
    errors = validate(payload)
    assert any("investitionskosten.Photovoltaik fehlt" in error for error in errors)

    payload["investitionskosten"] = {"Photovoltaik": _cost(1525.0)}
    assert validate(payload) == []


def test_kernkraft_costs_require_band_and_anker() -> None:
    payload = _split_payload()
    payload["bestand_neubau"]["Kernkraft"] = _split_entry(
        payload, "Kernkraft", bestand_gw=0.5, neubau_gw=0.5
    )
    payload["investitionskosten"] = {"Kernkraft": _cost(8780.0)}
    assert validate(payload)

    payload["investitionskosten"] = {
        "Kernkraft": _cost(None, von=5000, bis=12000, anker={"wert": 8780, "quelle": "Axpo"})
    }
    assert validate(payload) == []

    payload = _split_payload()
    payload["bestand_neubau"]["Photovoltaik"] = _split_entry(
        payload, "Photovoltaik", bestand_gw=1.0, neubau_gw=1.0
    )
    payload["investitionskosten"] = {"Photovoltaik": _cost(None, von=800, bis=4420)}
    assert validate(payload) == []


def test_investitionskosten_citation_fields_are_required() -> None:
    for key in ("quelle", "fundstelle", "preisstand"):
        payload = _split_payload()
        payload["bestand_neubau"]["Photovoltaik"] = _split_entry(
            payload, "Photovoltaik", bestand_gw=1.0, neubau_gw=1.0
        )
        entry = _cost(1525.0)
        entry[key] = ""
        payload["investitionskosten"] = {"Photovoltaik": entry}
        errors = validate(payload)
        assert any(f"investitionskosten.Photovoltaik.{key}" in error for error in errors)


def test_payload_without_split_requires_bestand_hinweis() -> None:
    assert validate(_payload()) == []

    payload = _payload(hinweise=[])
    errors = validate(payload)
    assert any("Bestand-Hinweis" in error for error in errors)

    payload = _payload(hinweise=["Photovoltaik: Erwartungswerte."])
    assert validate(payload)

    payload = _payload()
    payload["investitionskosten"] = {"Photovoltaik": _cost(1525.0)}
    assert any("nur mit bestand_neubau" in error for error in validate(payload))
