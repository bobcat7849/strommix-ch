"""CLI: Schema- und Metapruefung der Diagramm-Datendateien (NFR-006).

Schema und Validator liegen in ``generators.data_format``; dieses Modul ist der
duenne CLI-Einstieg fuer die Pruefung der committeten Dateien.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.data_format import validate_file  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        args = [str(path) for path in sorted(Path("data").glob("*.json"))]
    if not args:
        print("Keine Datendateien gefunden.", file=sys.stderr)
        return 1

    ok = True
    for name in args:
        path = Path(name)
        if not path.exists():
            print(f"{path}: Datei nicht gefunden.", file=sys.stderr)
            ok = False
            continue
        errors = validate_file(path)
        for error in errors:
            print(f"{path}: {error}", file=sys.stderr)
        ok = ok and not errors

    if ok:
        print(f"{len(args)} Datendatei(en) gueltig.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
