# Strommix Schweiz: heute und 2050

Statische Website, die den Schweizer Strommix an zwei echten Tagen von 2024
und an typischen Szenariotagen 2050 zeigt — ohne neue und mit neuen
Kernkraftwerken. Kein Server, kein JavaScript, kein Tracking.

Live: <https://bobcat7849.github.io/strommix-ch/>. GitHub Pages liefert den Root
des `main`-Branches aus; `.nojekyll` schaltet die Jekyll-Verarbeitung ab.

## Repo-Aufbau

| Pfad | Inhalt |
|---|---|
| `index.html`, `assets/style.css` | Seite mit sechs Abschnitten |
| `assets/charts/*.svg` | sechs fertige Diagramme |
| `data/*.json` | sechs Datendateien mit Quelle, URL und Abrufdatum |
| `data/raw/` | committete Rohdaten-Auszüge mit Herleitung |
| `scripts/prepare_*.py` | Rohdaten → `data/*.json` |
| `generators/prepare_common.py` | gemeinsame Prepare-Bausteine |
| `generators/data_format.py` | Schema und Validator der Datendateien |
| `scripts/validate_data.py` | CLI-Aufruf des Validators |
| `generators/svg_charts.py` | Diagramm-Logik |
| `scripts/make_charts.py` | `data/*.json` → `assets/charts/*.svg` |
| `tests/` | pytest-Suiten |
| `docs/` | Spezifikation (nicht Teil der Website) |

## Regenerieren

```sh
uv sync
uv run python -m scripts.prepare_swissgrid
uv run python -m scripts.prepare_ep2050
uv run python -m scripts.prepare_axpo
uv run python -m scripts.validate_data
uv run python -m scripts.make_charts
```

`prepare_axpo` braucht die ZERO-Basis-Datendateien, deshalb diese Reihenfolge.
`make_charts` regeneriert immer alle sechs Diagramme und hält die y-Achse je
Jahreszeit identisch.

Gates: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`,
`uv run pyright`.

## Quellen

- Heute: [Swissgrid Energieübersicht Schweiz](https://www.swissgrid.ch/de/home/customers/topics/energy-data-ch.html)
  (Netzverbrauch, Importe, Exporte) und
  [energy-charts.info](https://energy-charts.info/charts/power/chart.htm?l=de&c=CH)
  (Produktion nach Erzeugungsart).
- 2050 ohne neue Kernkraftwerke:
  [BFE Energieperspektiven 2050+ (EP2050+), Szenario ZERO Basis](https://pubdb.bfe.admin.ch/de/publication/download/11142),
  stündliche Werte Stromerzeugung und -verbrauch.
- 2050 mit neuen Kernkraftwerken:
  [Axpo Energy Reports, Synthese](https://www.axpo.com/content/dam/axpo19/ch/energy-reports/reports/de/Axpo_Energy_Reports_Synthese_DE.pdf)
  und [Fachanalyse Winterstromversorgung](https://www.axpo.com/content/dam/axpo19/ch/energy-reports/fachanalysen/Axpo%20Energy%20Reports_Scenario%20Analysis%20with%20Focus%20on%20Winter%20Power%20Supply.pdf).
- Einordnung: [ETH Zürich/PSI, White Paper «Kernkraft und das zukünftige
  Schweizer Energiesystem»](https://doi.org/10.3929/ethz-c-000801811) und
  [SWEET EDGE, Renewable Energy Outlook II](https://ethz.ch/de/news-und-veranstaltungen/eth-news/news/2025/05/woher-der-strom-im-jahr-2050-kommt.html).

Jede Datendatei in `data/` nennt Quelle, Quell-URL und Abrufdatum; die
Rohdaten-Auszüge in `data/raw/` dokumentieren die Herleitung.

## Kontakt

Privat und nicht kommerziell. Kontakt:
<https://github.com/bobcat7849>.
