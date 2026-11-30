"""CLI: data/*.json -> assets/charts/*.svg; regeneriert immer alle Diagramme.

Die Jahreszeit steht im Dateinamen (``*_sommer.json`` / ``*_winter.json``).
Alle Diagramme einer Jahreszeit teilen sich das y-Maximum (FR-005). Der
Generator nimmt nur Dateien, die ``scripts.validate_data`` akzeptiert.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators import svg_charts  # noqa: E402
from scripts import validate_data  # noqa: E402

DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "assets" / "charts"


def season_of(path: Path) -> str:
    stem = path.stem.lower()
    for season in ("sommer", "winter"):
        if season in stem:
            return season
    raise ValueError(f"{path.name}: Jahreszeit sommer/winter fehlt im Dateinamen.")


def main(argv: list[str] | None = None, *, out_dir: Path | None = None) -> int:
    paths = sorted(DATA_DIR.glob("*.json")) if argv is None else [Path(name) for name in argv]
    if not paths:
        print("Keine Datendateien in data/ gefunden.")
        return 0

    datasets: dict[str, list[tuple[Path, dict]]] = {}
    ok = True
    for path in paths:
        errors = validate_data.validate_file(path)
        for error in errors:
            print(f"{path}: {error}", file=sys.stderr)
        if errors:
            ok = False
            continue
        try:
            season = season_of(path)
        except ValueError as exc:
            print(exc, file=sys.stderr)
            ok = False
            continue
        datasets.setdefault(season, []).append((path, validate_data.load(path)))

    if not ok:
        return 1

    target_dir = OUT_DIR if out_dir is None else Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    for _season, entries in datasets.items():
        y_max = svg_charts.season_y_max(data for _, data in entries)
        for path, data in entries:
            target = target_dir / f"{path.stem}.svg"
            target.write_text(svg_charts.generate_svg(data, y_max=y_max), encoding="utf-8")
            print(target)

    print(f"{len(paths)} Datendatei(en) verarbeitet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
