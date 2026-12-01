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
die gedruckten 16 TWh.

Die Kernkraft bleibt eine Kategorie (A-04). Der publizierte Koexistenz-Balken
2050 enthält 9 TWh neue Kernenergie (zwei AP1000-Blöcke) und 0 TWh bestehende
Werke. Auf Nutzerentscheidung vom 2026-12-01 ergänzen wir die
Laufzeitverlängerung der bestehenden Werke: Synthese Folie 42, Abbildung
«Erneuerbare + Gas mit Langzeitbetrieb», weist für 2050 9 TWh Kernenergie
Bestand im Winterhalbjahr aus; der Text nennt 80 Jahre Laufzeit für Gösgen und
Leibstadt und die Stilllegung von Beznau ab 2033; Beznau liefert 3 TWh im
Winter und muss kompensiert werden. Damit ergibt sich Kernkraft
2050 = 9 TWh Bestand + 9 TWh neu = 18 TWh im Winter. Die Fachanalyse modelliert
2.2 GW neue Kernkraft, das sind die zwei AP1000-Blöcke (2 × 1.1 GW). Die
Ergänzung weicht bewusst vom publizierten Koexistenz-Balken ab; die
Basis-Summe von 46 TWh wird im Prepare-Skript ohne den LZB-Zusatz geprüft.

## Herleitung der Sommerwerte

Weil Axpo keine Stunden- oder Tageswerte publiziert, gilt das Rezept aus
`docs/design.md` (Stufe 2): Form aus EP2050+ ZERO Basis, Niveau aus Axpo.

Winterwerte sind direkt transkribiert. Sommerwerte folgen aus publizierten
Jahresanteilen im Winterhalbjahr (Synthese, Folie 16):

| Kategorie | Winter TWh | Winteranteil | Jahr TWh | Sommer TWh |
|---|---:|---:|---:|---:|
| Kernkraft (9 LZB + 9 neu) | 18 | 55 % | 32.73 | 14.73 |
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
- Der Bestand/Neubau-Split nutzt den publizierten Zubau 2025 bis 2050
  (`zubau_*_gw`, Synthese Folie 39) gegen den Anlagenpark 2024; Herleitung und
  Kostensätze in `data/raw/README_bestand_neubau.md`.
- Die Laufzeitverlängerung (9 TWh Winter) ist eine Nutzerentscheidung vom
  2026-12-01, nicht der publizierte Koexistenz-Balken (dort 0 TWh Bestand). Die
  Fundstelle ist Synthese Folie 42; die Basis-Summe 46 TWh bleibt ohne LZB.
- Das ETH/PSI-White Paper (29.06.2026) ordnet die Bandbreiten neutral ein.

## Reproduktion

1. `uv run python scripts/prepare_axpo.py`
2. `uv run python scripts/validate_data.py data/koexistenz_*.json`
3. `uv run python scripts/make_charts.py`
