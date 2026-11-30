# Axpo «Koexistenz» 2050 — Transkription und Herleitung

Grundlage der Datendateien `data/koexistenz_sommer.json` und
`data/koexistenz_winter.json` (FR-004, A-02 bis A-04, NFR-006). Keine
Digitisierung: Alle Werte unten sind gedruckte Zahlen aus Tabellen oder
beschrifteten Balken; jede Zeile in `axpo_koexistenz_2050.csv` nennt Dokument,
Abschnitt, Fundstelle und Zitat.

## Quellen

- Axpo Energy Reports, Synthese, 24. März 2026 (PDF, 64 Seiten):
  https://www.axpo.com/content/dam/axpo19/ch/energy-reports/reports/de/Axpo_Energy_Reports_Synthese_DE.pdf
- Axpo Energy Reports, Scenario Analysis with Focus on Winter Power Supply,
  24. März 2026 (PDF, 70 Seiten):
  https://www.axpo.com/content/dam/axpo19/ch/energy-reports/fachanalysen/Axpo%20Energy%20Reports_Scenario%20Analysis%20with%20Focus%20on%20Winter%20Power%20Supply.pdf
- Abrufdatum: 2026-11-30.

## Transkribierte Winterwerte 2050 (Synthese, Folie 39)

Balken «Koexistenz (Erneuerbare + Gas + Kern)», Stromerzeugung im
Winterhalbjahr, Total 46 TWh:

| Segment | TWh |
|---|---:|
| Importe | 6 |
| Andere | 4 |
| Neue Gaskraftwerke | 1 |
| Wind | 3 |
| PV | 7 |
| Hydro | 16 |
| Kernenergie Bestand | 0 |
| Neue Kernenergie | 9 |

Die Aufteilung von Hydro in Speicher- und Laufwasserkraft stammt aus der
Fachanalyse: Speicherwasserkraft 10.4 TWh Winter (Tabelle 3.1.3),
Laufwasserkraft 5.45 TWh Winter (Tabelle 3.1.3); die Summe 15.85 TWh rundet auf
die gedruckten 16 TWh. Die Kernkraft bleibt eine Kategorie (A-04): Bestand 0 +
neu 9 TWh. Der publizierte Koexistenz-Balken 2050 enthält keine verlängerten
bestehenden Blöcke; die Fachanalyse modelliert 2.2 GW Kernkraft, das sind die
zwei AP1000-Blöcke (2 × 1.1 GW). Die Synthese nennt die Laufzeitverlängerung
als politische Voraussetzung, nicht als Menge im Balken.

## Herleitung der Sommerwerte

Weil Axpo keine Stunden- oder Tageswerte publiziert, gilt das Rezept aus
`docs/design.md` (Stufe 2): Form aus EP2050+ ZERO Basis, Niveau aus Axpo.

Winterwerte sind direkt transkribiert. Sommerwerte folgen aus publizierten
Jahresanteilen im Winterhalbjahr (Synthese, Folie 16):

| Kategorie | Winter TWh | Winteranteil | Jahr TWh | Sommer TWh |
|---|---:|---:|---:|---:|
| Kernkraft | 9 | 55 % | 16.36 | 7.36 |
| Windkraft | 3 | 66 % | 4.55 | 1.55 |
| Photovoltaik | 7 | 27 % | 25.93 | 18.93 |
| Speicherwasserkraft | 10.4 | beide Halbjahre ~10 TWh | — | 10.4 |
| Laufwasserkraft | 5.45 | Jahreszufluss 17.2 TWh | 17.2 | 11.75 |
| Thermisch | 5 (Andere 4 + Gas 1) | Andere 50 %, Gas 100 % | — | 4 |

Der Szenariotag entsteht je Jahreszeit so:

1. ZERO-Basis-Stundenwerte der Kategorie als Form nehmen.
2. Form auf die Tagesenergie der Kategorie skalieren
   (`Halbjahres-TWh × 1000 / Tage`).
3. Kernkraft hat in ZERO Basis keine Form; sie wird als dokumentierte
   Grundlast mit konstanter Leistung über 24 Stunden abgebildet.
4. Netzverbrauch bleibt der ZERO-Basis-Wert (A-03: unterschiedliche
   Studienrahmen, gleicher Verbrauchsrahmen). Nettoimport = Netzverbrauch −
   Produktion je Stunde; so bleibt die Energieerhaltung gewahrt, und der
   Kernkraft-Zusatz verdrängt Importe bzw. erhöht Exporte, nicht den Verbrauch.

## Vorbehalte

- Die Szenarien «ohne» (BFE ZERO Basis) und «mit» (Axpo Koexistenz) stammen aus
  verschiedenen Studien mit unterschiedlichen Annahmen, insbesondere beim
  Strombedarf (A-03). Die Diagramme sind keine Vorhersage.
- Die Werte sind gerundete publizierte Grössen; die Aufteilung Hydro und die
  Sommerwerte sind dokumentierte Rechnungen, keine zusätzlichen Messwerte.
- Das ETH/PSI-White Paper (29.06.2026) ordnet die Bandbreiten neutral ein.

## Reproduktion

1. `uv run python scripts/prepare_axpo.py`
2. `uv run python scripts/validate_data.py data/koexistenz_*.json`
3. `uv run python scripts/make_charts.py`
