# Design — Strommix Schweiz: heute vs. 2050

Technisches Design zu `docs/requirements.md` (FR-001 bis FR-016, NFR-001 bis NFR-007, C-001 bis C-008, A-01 bis A-11); Begriffe aus `docs/glossary.md`. Das Design ändert keine Anforderungen. Stand: 30.11.2026; Abschnitt «Erweiterung Bestand/Neubau (#7)» ergänzt am 01.12.2026; Abschnitt «Erweiterung Nebeneinander + Vergleich (#11)» ergänzt am 02.12.2026; Unterabschnitt «Investitionskosten-Total (#14)» ergänzt am 02.12.2026; Unterabschnitt «Vergleichskriterien (#15)» ergänzt am 02.12.2026.

## Lösungsidee

Eine einzige statische HTML-Seite mit sechs vorgefertigten SVG-Diagrammen: Referenztag Sommer und Winter («heute») sowie Szenariotag Sommer und Winter je 2050-Szenario (A-05). Der Weg ins Repository: Rohdaten-Auszüge → Prepare-Skripte → Datendateien → Generator → SVG → Seite. Kein Laufzeit-Build, kein JavaScript im Browser, keine externen Requests (C-002, C-007, C-008).

## Architektur

```text
data/raw/…                 Rohdaten-Auszüge je Quelle (klein, committet)
scripts/prepare_*.py       Rohdaten → data/*.json (Prepare-Skripte)
generators/prepare_common.py  Gemeinsame Prepare-Bausteine (Fehler, Saisonfenster, Zahlparser)
data/*.json                6 Diagramm-Datensätze, je mit Quelle, URL, Abrufdatum (NFR-006)
generators/data_format.py  Schema und Validator der Datendateien
scripts/validate_data.py   CLI-Shim um generators/data_format.py
generators/svg_charts.py   Diagramm-Logik (Python-stdlib, keine Abhängigkeiten)
scripts/make_charts.py     CLI: data/*.json → assets/charts/*.svg (regeneriert immer alle)
assets/charts/*.svg        6 committete Diagramme
index.html, assets/style.css   Seite (Abschnittsfolge nach A-05)
docs/…                     Spezifikation (nicht Teil der Website)
```

Alle Zahlen entstehen offline vor dem Commit; die Website liest keine Daten zur Laufzeit (C-002). Die Skripte machen die Artefakte reproduzierbar, ersetzen aber nicht die Momentaufnahme (A-01).

### Entscheidung: GitHub Pages aus dem Root, nicht aus /docs

`docs/` ist das Zuhause der Spezifikation (requirements, glossary, design). Als Pages-Quelle würde `/docs` die Spezifikation mit der Website ausliefern und Website- und Spec-Inhalte vermischen. Root-Veröffentlichung: Website-Artefakte liegen im Repo-Root, `docs/` bleibt reine Spezifikation, keine Jekyll-Verarbeitung (`.nojekyll`). Nachteil: Pages liefert den ganzen Repo-Inhalt unter der Live-URL aus, `docs/*.md` also als Klartext erreichbar — akzeptiert, das Repo ist öffentlich und die Seite verlinkt nichts davon.

### Entscheidung: vorgebaute SVGs statt Chart.js vom CDN

- NFR-001 (LCP höchstens 2,5 s, mobil gedrosselt): SVG ist beim HTML-Paint fertig; Chart.js bräuchte einen CDN-Request plus JS-Parsen plus Canvas-Rendering — der klassische LCP-Killer.
- C-003 verbietet Interaktivität — der einzige Mehrwert von Chart.js entfällt.
- NFR-004: SVG trägt Direktbeschriftung, Muster und alt-Text; Canvas ist für Screenreader eine Blackbox.
- NFR-002, C-007: keine rund 200 kB Bibliothek und kein Request an einen Dritten.

Nachteil: bei Datenänderung müssen die SVGs neu erzeugt werden, und die Diagramme bleiben dauerhaft nicht-interaktiv — akzeptiert (Momentaufnahme nach A-01; Generator liegt im Repo).

### Einbettung: SVG-Dateien als `<img>`, nicht inline

Der Generator schreibt ganze Dateien statt `index.html` zu ergänzen, und die Diagramme sind einzeln cachebar. Die Textalternative läuft über den alt-Text (Kernaussage) plus den Kurerklärungstext daneben (NFR-004, FR-007).

## Diagramm-Baustein (einer pro Datendatei, FR-005)

Ein SVG enthält: (a) ein Hauptpanel mit sechs gestapelten Flächen in fester Reihenfolge, (b) die Netzverbrauch-Linie (3 px, direkt beschriftet, FR-006), (c) darunter einen Nettoimport-Streifen mit gleicher x-Achse: Fläche um die Nulllinie, Vorzeichen und Achsenbeschriftung tragen die Aussage, nicht die Farbe (FR-006, NFR-004).

Regeln, die der Generator erzwingt:

- viewBox 640×620 (Höhe/Breite ≈ 0,97): bei 320 px Containerbreite bleibt das Diagramm über 300 px hoch (NFR-003); Einbettung mit width- und height-Attribut (Layoutplatz reserviert).
- Kleinste Schrift 20 px bei 640 Breite, also mindestens 10 px gerendert bei 320 px (NFR-003 lesbar).
- x-Achse 0 bis 24 Uhr (Ticks 0/6/12/18/24), y-Achse Leistung in GW.
- y-Maximum je Jahreszeit identisch über die drei Diagramme dieser Jahreszeit (FR-005): gerundetes Maximum über alle drei Datendateien. `make_charts` regeneriert immer alle Diagramme, daher bleibt die Skalierung konsistent, wenn Datentickets nacheinander landen.
- Kategorienreihenfolge (unten nach oben): Kernkraft, Thermisch, Laufwasserkraft, Speicherwasserkraft, Windkraft, Photovoltaik — stabile Grundlast unten, der PV-Mittagsbuckel oben.
- Direktbeschriftung auf grossen Flächen; geordnete Mini-Legende im SVG für schmale Bänder; Muster je Kategorie zusätzlich zur Farbe; jede Fläche mit 1,5 px Randlinie (mindestens 3:1 gegen Nachbar und Hintergrund, WCAG 1.4.11) — alles NFR-004.
- `<img>`-alt-Text = Kernaussage des Diagramms (NFR-004).

## Farben und Muster je Kategorie (FR-005, NFR-004)

Palette in Anlehnung an Okabe-Ito (farbenblind-sicher); die Muster machen die Kategorien auch ohne Farbe unterscheidbar; die Beschriftungsfarbe je Fläche hält Kontrast mindestens 4,5:1 zur Fläche.

| Kategorie | Fläche | Muster | Beschriftung auf der Fläche |
|---|---|---|---|
| Kernkraft | #0072B2 (Blau) | horizontale Linien | weiss |
| Thermisch (KVA, Biomasse, Gas) | #D55E00 (Vermillion) | Punkte | dunkel |
| Laufwasserkraft | #56B4E9 (Hellblau) | keine | dunkel |
| Speicherwasserkraft | #009E73 (Blaugrün) | Diagonalen aufsteigend | dunkel |
| Windkraft | #8C8C8C (Grau) | Diagonalen absteigend | dunkel |
| Photovoltaik | #F0E442 (Gelb) | vertikale Striche | dunkel |
| Netzverbrauch (Linie) | #1A1A1A | — | direkt an der Linie |
| Nettoimport (Streifen) | #4D4D4D | — | Achsenbeschriftung (Vorzeichen) |

Seitentext #1A1A1A auf #FFFFFF, Links #0B5394 (über 4,5:1), System-Schriftstapel ohne Webfonts (C-007, NFR-001, NFR-002). Die Definition liegt genau einmal im Generator; alle sechs Diagramme erben sie (FR-005).

## Datenformat (NFR-006)

Eine JSON-Datei pro Diagramm:

- `meta`: `quelle`, `quell_url`, `abrufdatum` (ISO), `herleitung` (Referenztag-Wahlregel bzw. Szenario-Formel), `hinweise` (Liste; bei den Heute-Dateien der PV-Erwartungswerte-Hinweis nach A-06), `kategorien` (die sechs, feste Reihenfolge), `einheit: "GW"`.
- `stunden`: 0 bis 23.
- `reihen`: je Kategorie, `Netzverbrauch` und `Nettoimport` — je 24 Werte in GW, gerundet auf 1 MW.

`generators/data_format.py` prüft Pflichtmeta, 24 Werte je Reihe, feste Kategorienreihenfolge; Produktionswerte dürfen nicht negativ sein, Nettoimport darf es. Der Generator nimmt nur validierte Dateien. Committete Daten werden nur über das Validator-Urteil geprüft, nie Wert für Wert in Tests (DoR: keine Shipped-Data-Assertions).

Kategorien-Mapping je Quelle, dokumentiert je Datendatei und in der Methodik-Sektion: Swissgrid «thermische Erzeugung» → Thermisch; EP2050+ Gas/KVA/Biomasse → Thermisch; Pumpspeicher-Turbinieren → Speicherwasserkraft, Pumpstrom → Netzverbrauch (glossarykonform: «beides erscheint im Tagesverlauf»).

Rohdaten: nur kleine Auszüge committen (eine Swissgrid-Tagesdatei, ZERO-Basis-Auszug der Stundendatei, transkribierte Axpo-Werte mit Fundstellen-Spalte); das 23,5-MB-ZIP bleibt draussen — URL und Abrufdatum genügen (NFR-006).

## Datenpipeline je Quelle (C-005: keine erfundenen Werte)

### Heute — Referenztage (FR-002, A-01, OQ-02)

Quelle: Swissgrid Energieübersicht Schweiz (Stundenwerte je Erzeugungsart, Netzverbrauch, Import/Export); Nettoimport = Import − Export direkt aus den Rohdaten. Referenztagwahl nach A-01: normaler Werktag, kein Feiertag, nicht im Umfeld der Zeitumstellung, keine Extremwetterlage, vollständige 24 Stundenwerte; ein Tag aus Juli/August, ein Tag aus November bis Januar; Datum und Quelle am Diagramm. Ausweichoption energy-charts-API, falls der Swissgrid-Export manuell klemmt (C-005 erlaubt sie ausdrücklich). PV-Werte sind Erwartungswerte — Hinweis am Diagramm (A-06).

### 2050 ohne neue Kernkraftwerke — EP2050+ ZERO Basis (FR-003, A-02)

Schritt 1: die Stundendatei «Stündliche Werte Stromerzeugung und -verbrauch» (pubdb download 11142; Abruf geprüft, Auslieferung als ZIP bestätigt) inventarisieren: enthaltene Szenarien, Kategorien, Jahre. Szenariotag-Regel: Stundenwert-Mittel je Kategorie und Stunde über ein dokumentiertes Saisonfenster (Sommer 1.4.–30.9., Winter 1.10.–31.3., alle Kalendertage). Mittel statt Median, damit die Tagesenergie des Szenariotags zu den publizierten Saison- und Jahreswerten passt; die Regel steht offen in der Methodik. Nettoimport aus den Werten, falls enthalten, sonst als dokumentierte Differenz Netzverbrauch minus Gesamtproduktion je Stunde. Nur dokumentierte Aggregationen (Kategorien-Mapping), niemals synthetische Formen.

### 2050 mit neue Kernkraftwerke — Axpo «Koexistenz» (FR-004, A-02, A-03, A-04)

Priorität:

1. Tabellierte Tages- oder Stundenwerte aus der Axpo-Fachanalyse «Scenario Analysis with Focus on Winter Power Supply», falls dort tabelliert.
2. Sonst Herleitungsrezept «Form aus EP2050+, Niveau aus Axpo»: normalisierte Stundenform je Kategorie aus den ZERO-Basis-Stundenwerten (geliefert vom Ticket ohne-KKW), je Kategorie skaliert auf die publizierten Koexistenz-Werte (Axpo Synthese; tieferer PV-, Wind- und Gas-Zubau als in Szenario 1). Kernkraft nach A-04 als eine Kategorie: verlängerte bestehende Werke plus zwei neue Blöcke; Leistung aus den publizierten Jahres- und Winterwerten hergeleitet, Rechnung in der Methodik, Zusammensetzung im Kurerklärungstext. Der Sommer mangels publizierter Axpo-Stundenwerte über dasselbe Rezept.

Belastbarkeits-Regeln: jede Eingangszelle der transkribierten Axpo-Tabelle trägt eine Fundstelle (Dokument, Seite oder Abbildung); der Validator lehnt Zeilen ohne Fundstelle ab. Ablesung aus Grafiken (Digitisieren) ist verboten. Die Methodik nennt den Vorbehalt: Szenarien aus verschiedenen Studien mit unterschiedlichen Annahmen, unter anderem Strombedarf (A-03); ETH/PSI-White Paper als neutrale Bandbreiten-Einordnung; Szenarien sind keine Vorhersage.

### Fallback-Hierarchie (kurz)

1. Publizierte Stundenwerte → Stundenwert-Mittel über Saisonfenster (dokumentiert).
2. Keine Stundenwerte → publizierte Form (EP2050+) plus publiziertes Niveau (Axpo), je mit Fundstelle.

Niemals: erfundene Profile, Werte ohne Fundstelle, Digitisierungen.

## Pages-Setup (C-001)

Quelle: Root des main-Branches mit `.nojekyll`; Aktivierung über die Repo-Einstellungen (Pages) oder die GitHub-API. Alle internen Pfade relativ, damit der Basispfad `/strommix-ch/` funktioniert. Verifikation: Live-URL und alle Diagramm- und Datendateien antworten mit 200; Lighthouse mobil misst LCP höchstens 2,5 s (NFR-001); erste Auslieferung höchstens 2 MB (NFR-002). Grössenbudget: HTML rund 40 kB, CSS rund 10 kB, je SVG 10 bis 25 kB, Datendateien zusammen rund 30 kB — deutlich unter 300 kB.

## Testentscheidungen

Seams — einer je Artefaktart, alle mit synthetischen Fixtures (`tmp_path`), keine Werte-Assertions gegen committete Daten:

- Generator: Stapelmathematik (Summe der Bänder je Stunde = obere Kante), identische Saison-Achse über Fixture-Sets, Muster und Randlinien je Kategorie, Mindestschrift und viewBox-Regeln, valides XML.
- Prepare-Skripte: Kategorien-Mapping; Mittel-Regel an drei Synthetic-Tagen (händisch nachrechenbar); Nettoimport-Differenz; Skalierungsrezept mit Energieerhaltung (Tagesenergie nach Skalierung = publizierter Tageswert); Fundstellen-Pflicht bei Axpo-Eingaben.
- Validator: lehnt Defekte ab (fehlendes Meta, 23 Werte, falsche Reihenfolge).
- Seite (stdlib html.parser): Abschnittsfolge nach A-05, jede Diagramm-Referenz existiert, alt-Text und Quellenzeile je Diagramm.

Lighthouse, 320-px-Darstellung und Browsermatrix (NFR-003, NFR-005) sind End-to-End-Prüfungen der Test-Design- und Abnahmestufe, nicht der Implementierungstickets. Werkzeuge: pytest und stdlib, keine neuen Abhängigkeiten. Vorlage im Repo: keine (leeres Repo); Fixtures entstehen mit den Tickets.

## Erweiterung Bestand/Neubau (#7)

Stand: 01.12.2026 (Ticket #7). Umgesetzt werden FR-005 (geändert), FR-011, FR-012, NFR-004/NFR-006/NFR-007 (geändert), C-005 (geändert), A-04 (geändert), A-07, A-08. Das Design ändert keine Anforderungen — der Katalog (Commit af1cbc0) trägt jede Entscheidung. Eine Setzung innerhalb A-08: Wo der Katalog für Speicherwasserkraft zwei publizierte EP2050+-Sätze nennt (Speicherkraftwerke 6'338, Pumpspeicher 1'616), zeigt die Seite die Bandbreite 1'616–6'338 als Anlagentyp-Annahme — die Form, die FR-012 für Spannen ausdrücklich erlaubt und die der Photovoltaik-Logik folgt.

### Entscheidung: Teilband-Kodierung — Bestand bleibt exakt die heutige Fläche, Neubau und Ersatzbau hell mit je einem eigenen Muster

Reihenfolge je Kategoriefläche (FR-011, A-04): unten Bestand, oben Neubau; bei Kernkraft im «mit»-Szenario liegt Ersatzbau dazwischen.

- **Bestand** behält die unveränderte Kategoriefläche: Grundton plus bestehendes Kategorienmuster. Die Heute-Diagramme zeigen damit exakt die heutige Optik, und «Bestand» ist in allen sechs Diagrammen dieselbe visuelle Referenz.
- **Neubau** und **Ersatzbau** erscheinen in einem aufgehellten Ton derselben Kategoriefarbe und tragen je genau ein Teilbandmuster, das über alle Kategorien gleich ist: Neubau Kreuzdiagonalen, Ersatzbau grobe Punkte (14er-Raster, Strichfarbe dunkel, mind. 3:1 auf jeder Aufhellung, WCAG 1.4.11). Beide Muster sind von allen sechs Kategorienmustern (Linien und Punkte im 10er-Raster) verschieden.
- **Aufhellung als feste Hex-Mischwerte** (55 % Weiss-Anteil), nicht als `fill-opacity`: Musterflächen sind opake Rects — Transparenz fadet auch die Motivlinien, und Kontraste wären gegen den Untergrund statt gegen die definierte Mischung zu rechnen. Werte: Kernkraft #8CC0DC, Thermisch #ECB78C, Laufwasserkraft #B3DDF5, Speicherwasserkraft #8CD3C0, Windkraft #CBCBCB, Photovoltaik #F8F3AA. Beschriftung auf Aufhellung immer dunkel (nachgerechnet über 8,8:1); Teilbandgrenzen wie Kategoriengrenzen als eigener Pfad mit TEXT_COLOR, 1,5 px.
- **Warum nicht Ton allein:** NFR-004 verlangt für die Unterteilung ein nicht-farbiges Merkmal; Direktbeschriftung je Teilband scheitert an der Bandhöhe (26-px-Regel). **Warum nicht Schraffur über dem Kategorienmuster:** bei 320 px Breite (NFR-003) halbiert das Raster (10er auf 5 px, 14er auf 7 px), und zwei Liniensysteme im selben Band verschmelzen. Trade-off akzeptiert: Auf Neubau-Flächen fehlt das Kategorienmuster; die Kategorie bleibt dort über Farbton, feste Stackposition und Direktbeschriftung erkennbar (NFR-004 nennt Direktbeschriftung als gleichwertiges Mittel). FR-005 «Kodierung je Kategorie» ist damit: Farbton je Kategorie, Muster je Zustand.
- **Legende:** LEGEND_ROWS rückt einheitlich für alle sechs Diagramme auf (516, 540, 564, 588); darunter eine volle Breite genutzte Teilband-Zeile (Textgrundlinie 610, Schwaben ab y 595) nur in den vier 2050-SVGs und nur mit vorkommenden Zuständen: Bestand (Neutralgrau #8C8C8C), Ersatzbau (#CBCBCB mit Punkten), Neubau (#CBCBCB mit Kreuz). Neutralgraue Beispielschwaben lehren die Kodierung, ohne eine Kategorie zu behaupten. viewBox bleibt 640×620: 610 plus Unterlängen bleibt unter 620, und die Schwaben kollidieren weder mit den x-Ticks (y 500) noch mit der Legende. Die Heute-SVGs erhalten keine Teilband-Zeile — der Bestand-Hinweis steht als Seitentext (FR-011).
- SVG-Budget: rund 2 bis 4 kB mehr je 2050-SVG (Muster-Defs, Teilbandpfade, Legende) — bleibt im 10-25-kB-Rahmen (NFR-002).

### Entscheidung: Investitionskosten als HTML-Zeile unter dem Diagramm, nicht im SVG

Der Rand rechts der Plotfläche ist 24 px breit (PLOT_RIGHT 616 bis WIDTH 640) — «5'000–12'000» ist bei 20 px Schrift über 100 px breit. Eine Kostenspalte im Plot verengte die Fläche und kollidierte mit der Direktbeschriftung; Legende und Nettoimport-Streifen sind belegt, und die viewBox bleibt 640×620. FR-012 erlaubt «am oder neben jedem 2050-Diagramm»: Die Kostengrösse steht als HTML-Textzeile (`<p class="kosten">`) in der figcaption — echter Text statt SVG-Text für Screenreader und verlinkbar auf die Methodik.

Regeln der Zeile (A-08):

- Nur Kategorien mit Neubau > 0. Einheit einmal je Zeile: CHF/kW installierter Leistung, ohne Betriebs- und Kapitalkosten. Je Kategorie genau eine Grösse: der Satz der Szenario-Studie («ohne»: EP2050+ Technischer Bericht, Preisstand 2020; «mit»: Axpo Makroökonomische Analyse, Kostensätze 2025; wo Axpo keinen Satz druckt — Wasserkraft —, gilt der EP2050+-Satz, ebenfalls nur bei Neubau > 0).
- Wo nur Anlagentyp-Spannen existieren, die Bandbreite als Annahme markiert: Photovoltaik «mit» 800–4'420 (Dach, Alpin, Freifläche); Speicherwasserkraft 1'616–6'338 (EP2050+ druckt Speicherkraftwerke und Pumpspeicher getrennt; der Zubau-Mix ist nicht publiziert; die Methodik nennt Nant de Drance rund 2'400 CHF/kW als realen Anker).
- Kernkraft «mit»: 5'000–12'000 CHF/kW (ETH/PSI-Bandbreite), Anker 8'780 (Axpo), Hinweis auf beobachtete rund 12'000 CHF/kW in Europa und den USA, Link auf den Methodik-Anker; gilt für den gesamten Neubau inklusive Ersatzbau (Ersatzbau ist Neubau-Leistung, Glossar). Kernkraft «ohne» hat 2050 keine Anlagen und damit keine Kostenzeile.
- Thermisch nennt den Anlagentyp in der Quellzeile (Gasturbine 755 im «ohne», CCGT 1'578 im «mit»).
- Keine Totalsummen, keine Kostenurteile (Katalog «Nicht im Umfang»).
- Methodik: neuer Unterabschnitt mit Anker id="investitionskosten" — Anlagenpark-2024-Quellen, Herleitungen nach A-07, Kostensätze mit Fundstellen und Preisständen.

### Datenformat: zwei additive Blöcke je 2050-Datei, ein Hinweis je Heute-Datei (NFR-006)

- `bestand_neubau` je Kategorie mit Split: `bestand_gw`, `neubau_gw`, nur Kernkraft «mit» zusätzlich `ersatzbau_gw`; `reihen` mit 24 Werten je vorhandenem Teilband; `herleitung` (Rechnung in Worten); `fundstellen` (dokument, abschnitt, fundstelle, zitat — Muster der Axpo-Transkription). Kategorien ohne Neubau stehen als Eintrag mit Null-Neubau-Reihe darin («alles Bestand», A-07) — der Fall ist Datenlage, kein Sondercode.
- `investitionskosten` nur für Kategorien mit `neubau_gw > 0`: `chf_pro_kw` als `{"wert": …}` oder `{"von": …, "bis": …}` plus `quelle`, `fundstelle`, `preisstand`, optional `annahme`; nur Kernkraft zusätzlich `anker: {wert, quelle}` (Bandbreiten-Pflicht).
- Validator: nur bekannte Kategorien; endliche, nicht-negative GW-Werte; `ersatzbau` nur bei Kernkraft; je Stunde bestand (+ ersatzbau) + neubau == Kategorieserie, exakt nach 1-MW-Rundung (das Prepare rundet ein Teilband und setzt das andere als Rest); `investitionskosten` nur mit Split-Eintrag und `neubau_gw > 0`.
- Neue Rohdaten mit Fundstellen-Pflicht: `data/raw/anlagenpark_2024.csv` (kategorie, gw, quelle, fundstelle, zitat; Werte aus der Datenquellen-Sektion: IEA PVPS, BFE Statistik Sonnenenergie 8,2 GW PV, Lauf-/Speicher-Aufteilung aus der BFE-Elektrizitätsstatistik) und `data/raw/investitionskosten.csv` (szenario, kategorie, wert oder von/bis, quelle, fundstelle, preisstand, anmerkung — zeilenweise die Kostensatz-Tabelle des Katalogs). Der Fundstellen-Tabellenleser wird aus prepare_axpo in prepare_common verallgemeinert. Die Zuordnung der Tabelle-11-Kapazitätszeilen zu den Kategorien (fossile und gekoppelte Erzeugung zu Thermisch; Wasserkraft-Summe auf Lauf und Speicher) ist Teil der dokumentierten Herleitung mit Fundstelle.
- Heute-Dateien: unverändert, plus standardisierter `meta.hinweise`-Eintrag (Konstante in prepare_common): «Alle Anlagen sind Bestand (Anlagenpark 2024); Neubau-Teilbänder zeigen nur die 2050-Diagramme.»

### Pipeline: Split nach der Skalierung, Summen unverändert

Die Skalierung (Form aus ZERO Basis, Niveau aus Axpo; Energieerhaltung: Tagesenergie == publizierter Halbjahreswert) bleibt unberührt. Der Split wird aus der fertigen Kategorieserie abgeleitet und ändert keine Kategoriesumme:

- Nicht-Kernkraft: konstanter Kapazitätsanteil (A-07): bestand[h] = serie[h] × bestand_gw / (bestand_gw + neubau_gw); neubau[h] = serie[h] − bestand[h]. Beide Teilbänder folgen der Tagesform, der Bestandsanteil liegt unten.
- Kernkraft «mit»: Ersatzbau 0,69 GW und Neubau 1,37 GW konstant über 24 Stunden, in beiden Szenariotagen; bestand[h] = serie[h] − 2,06 GW. Anker: Winter 4,12 GW Serie → 2,06 GW Bestand ≈ 9 TWh, plus 3 TWh Ersatzbau plus 6 TWh Neubau = 18 TWh (A-04 unverändert); Sommer 3,35 GW Serie → 1,29 GW Bestand.
- Stapel-Invariante: Die obere Kante jeder Kategorie bleibt identisch — season_y_max, Netzverbrauch, Nettoimport und die bestehenden Energieerhaltungs-Tests bleiben gültig. Neu geprüft wird je Stunde: Teilbandsumme == Kategorieserie (Prepare und Validator). Der Stacked-Aufbau erhält keine neuen Reihen; die Teilbänder stapeln innerhalb des Kategorienschlitzes.

### Seite und Texte (FR-007, NFR-007)

- Kurerklärungen: höchstens zwei Sätze und 30 Wörter (rund 150–200 Zeichen), mindestens eine konkrete Zahl. Alt-Texte: höchstens 15 Wörter (rund 80–120 Zeichen), ebenfalls mit Zahl. NFR-007 nennt Wörter, nicht Zeichen — die Zeichenwerte sind Zielgrössen, die Tests zählen Wörter.
- Pflichtwörter: Die einzigen Stichwort-Assertions der Kurerklärungs-Tests betreffen die Koexistenz-Figuren («AP1000», «bestehenden»); beide passen mit Zahl in 30 Wörtern — Wintertag-Beispiel mit 19 Wörtern: «Die Kernkraft liefert 4,1 GW Grundlast aus den bestehenden (verlängerten) Werken plus zwei AP1000-Blöcken; davon ersetzen 3 TWh Beznau.» Kein Pflichtwort fällt weg. Die Seiten-Tests ändern nur die Längenregel (60 → 30 Wörter) und ergänzen die alt-Regel (15 Wörter plus Zahl). Die Methodik-Stichwort-Tests bleiben unberührt (FR-009: Methodik bleibt ausführlich).
- Die Zusammensetzung der Kernkraft erklärt nicht mehr allein der Kurerklärungstext (A-04): Teilband-Legende, alt-Text und Sektionsintro tragen sie; die Methodik führt die Rechnungen. Die Sektionsintros der beiden 2050-Abschnitte erhalten je einen Kodierungs-Satz (von NFR-007 nicht begrenzt, da sie keine Kurerklärungen sind).
- Je 2050-Figur eine Kostenzeile (identisch je Szenario), je Heute-Figur der standardisierte Bestand-Hinweis. Die Abschnittsfolge nach A-05 bleibt.

### Aufwand und Abfolge

| Layer | Umfang |
|---|---|
| Rohdaten (zwei CSVs plus README-Doku) | M — rund 20 transkribierte Zeilen mit Fundstellen; alle Werte stehen im Katalog |
| data_format (Validator) | S bis M — additive Blöcke, Summen- und Kreuzprüfungen |
| prepare_ep2050, prepare_axpo | M je — Share-Regel bzw. Kernkraft-Dreiband, Kostenblock je Szenario |
| prepare_swissgrid | S — eine Hinweis-Konstante |
| svg_charts | M — Teilband-Stacking, Muster-Defs, Legende, Beschriftungsfarben |
| Seite | M — sechs Kurerklärungen und sechs alt-Texte kürzen, vier Kostenzeilen, zwei Hinweise, Methodik-Absatz |
| Tests | verteilt auf die drei Tickets — Synthetic-Fixtures (tmp_path), keine Shipped-Data-Assertions |

Drei Tickets in linearer Abfolge: #7.1 Prepare und Daten (liefert den Vertrag: Schema und Split-Daten), #7.2 Generator und Legende (braucht #7.1), #7.3 Seite und Textkürzung (braucht die #7.1-Werte und die #7.2-SVGs für alt-Texte und Legenden-Hinweis).

## Erweiterung Nebeneinander + Vergleich (#11)

Stand: 02.12.2026 (Ticket #11; Katalog-Commit 4ef723f). Umgesetzt werden FR-013, FR-014, FR-009 (geändert), NFR-003/NFR-006 (geändert), A-05 (geändert), A-09 — inklusive der Nutzer-Setzung, dass der Heute-Abschnitt das Nebeneinander ebenfalls bekommt (A-09 a). Das Design ändert keine Anforderungen. Wichtig für die Aufwandsschätzung: #11 ist reine Seiten-Schicht — kein Prepare-Skript, kein Generator, keine SVG-Regeneration.

### Entscheidung Layout: CSS-Grid im bestehenden 48-rem-Breakpoint, Spaltenpaare als div-Wrapper

- **Struktur:** Je Abschnitt (Heute, 2050 ohne, 2050 mit) ein `<div class="diagramm-paar">` mit zwei `<div class="diagramm-spalte">`; jede Spalte enthält bei den 2050-Abschnitten das bestehende `<h3>` und die komplette `figure` (Bild plus figcaption mit Kurerklärung, Kostenzeile, Quelle, Hinweisen), beim Heute-Abschnitt nur die Figuren (wie bisher ohne h3). Keine `<section>`-Elemente als Wrapper: Der Seiten-Parser und A-05 zählen Sektionen — die Abschnittsfolge und alle section-Ids bleiben unangetastet.
- **Reihenfolge im HTML:** Sommer zuerst, Winter danach (A-09 c) — unter 48 rem bleibt damit die heutige Lesefolge, ab 48 rem steht Sommer links, Winter rechts.
- **CSS (style.css, mobile-first):** Unter 48 rem keine neue Regel — die Spalten stapeln wie heute. Ab 48 rem gilt im bestehenden `@media (min-width: 48rem)`-Block (demselben, der heute das main-Padding schaltet, also kein zweiter Breakpoint):

  ```css
  .diagramm-paar {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1rem;
  }
  ```

- **Mass-Rechnung (A-09 b):** 768 px Viewport − 2 × 32 px main-Padding (2 rem) − 16 px Lücke (1 rem) = 688 px, also 344 px je Spalte — über der 320-px-Grenze. Grid statt Flex: zwei gleich breite Spalten ohne Wrap-Logik, und `minmax(0, 1fr)` statt `1fr` verhindert, dass lange Captions (Quellzeilen) eine Spalte aufspreizen; `flex-wrap` bräuchte `min-width`-Fallbacks mit derselben Rechnung.
- **.chart-Masse und Legende unverändert:** `img` behält width/height 640/620, CSS `width: 100%; height: auto` skaliert proportional — bei 344 px Spaltenbreite ist das Diagramm 333 px hoch (über 300, NFR-003) und die kleinste SVG-Schrift (20 px auf 640 Breite) rendert 10,75 px (über der 10-px-Regel). Die Legende liegt im SVG und skaliert mit. Deshalb kein Generator-Lauf und keine neue SVG-Datei; Ticket #11.1 verändert nur index.html und style.css.
- Unter 48 rem ändert sich nichts am heutigen Verhalten, auch nicht an der bestehenden Randlage bei 320 px Viewport (Figur = Viewport − 2 × 1 rem Padding = 288 px, wie vor #11).

### Entscheidung Vergleichstabelle: drei semantische Tabellen im eigenen Abschnitt «vergleich»

- **Position:** Neuer `<section id="vergleich" aria-labelledby="vergleich-titel">` mit `<h2>Vergleich</h2>` nach dem letzten Diagramm-Abschnitt und vor «Methodik und Quellen» (A-05, A-09 d). Einleitungssatz über den Tabellen: verweist auf die Methodik (`#methodik`, Szenario-Vorbehalt FR-009) und nennt die Referenztage der Heute-Spalte (2024-08-20 Sommer, 2024-01-23 Winter, A-01).
- **Drei `<table>`:** «Sommer», «Winter» und einmal nach den beiden Saison-Tabellen «Investitionskosten der Neubauten (CHF/kW)» (A-09 e: Die Sätze sind saisonal identisch, deshalb keine Wiederholung je Jahreszeit). Jede Tabelle semantisch vollständig: `<caption>`, `<thead>` mit vier `<th scope="col">` (Zeilenlabel-Spalte plus «Heute», «2050 ohne neue Kernkraftwerke», «2050 mit neuen Kernkraftwerken»), `<tbody>` mit `<th scope="row">` je Zeile.
- **Saison-Tabellen, sieben Zeilen (FR-014):** Netzverbrauch-Spitze, Kernkraft-Spitze, Photovoltaik-Spitze (jeweils GW); Wasserkraft (Lauf- plus Speicherwasserkraft), Windkraft, Thermisch (jeweils GWh/Tag); Nettoimport Tagessumme (GWh/Tag) mit Spanne der Stundenwerte in GW. Einheiten stehen im Zeilenlabel (`th`), nicht in jeder Zelle — Zellen bleiben kurz und umbrechen sauber. Wasserkraft ist die Summe der Reihen Laufwasserkraft und Speicherwasserkraft.
- **Kostentabelle, sechs Zeilen** (Kategorien mit Neubau in mindestens einem Szenario — alle sechs): Kernkraft, Thermisch, Laufwasserkraft, Speicherwasserkraft, Windkraft, Photovoltaik. Heute-Spalte überall Strich «—» (kein Neubau); Strich auch, wo ein Szenario für die Kategorie keinen Neubau hat (Kernkraft «ohne», Lauf- und Speicherwasserkraft «mit»). Werte identisch zu den Kostenzeilen der Diagramme (FR-012, A-08): «ohne» Thermisch 755 (Gasturbine), Laufwasserkraft 5'694, Speicherwasserkraft 1'616–6'338 (Anlagentyp-Mix), Windkraft 2'533, Photovoltaik 1'525; «mit» Kernkraft 5'000–12'000 (Anker 8'780), Photovoltaik 800–4'420 (Anlagentyp-Mix), Windkraft 2'327, Thermisch 1'578 (CCGT).
- **Zellenwerte aus data/*.json (NFR-006, keine eigenen Datendateien):** Spitze = Maximum der 24 Stundenwerte der Reihe; Tagessumme = Summe der 24 Stundenwerte (1 GW über eine Stunde = 1 GWh); Nettoimport-Spanne = tiefster bis höchster Stundenwert; Kostenwerte = `investitionskosten`-Block der Szenario-Datei (Sommer- und Winter-Datei eines Szenarios müssen identisch sein — der Test prüft das mit).
- **Format:** Spitzen auf 0,1 GW mit Komma («14,4»); Tagessummen ganze GWh, Tausender mit Apostroph («1'234»), falls nötig; Rundung kaufmännisch (half away from zero, `ROUND_HALF_UP` — bewusst nicht Pythons `round()`, das banker's rounding macht); Tagessummen unter 0,5 GWh zeigen gerundet 0 (A-09 f, z. B. Windkraft am heutigen Sommertag). Negativzeichen U+2212 («−», wie «Import − Export» heute); Spannen mit Gedankenstrich «–» wie in den Kostenzeilen, die Nettoimport-Spanne mit «bis» («−63 (−5,2 bis −0,3 GW)»), weil Minus und Gedankenstrich aneinander unlesbar wären. Nettoimport negativ = Exportüberschuss (Glossar).
- **NFR-003 ohne Cards:** Die Tabellen behalten ab 320 px alle vier Spalten — `table { width: 100%; border-collapse: collapse; }`, enge Zellabstände, kein `min-width`, kein `white-space: nowrap`; Spaltenköpfe («2050 ohne neue Kernkraftwerke») und nötigenfalls Werte brechen mehrzeilig um (NFR-003 #11 erlaubt Umbruch ausdrücklich; Zahlen brechen wenn nötig am Gedankenstrich, keine Zahl wird abgeschnitten). Kein Card-Layout: NFR-003 (#11) verlangt «alle Spalten erhalten», eine echte Tabelle bleibt für Screenreader zeilenweise vergleichbar (FR-014 will eine Tabelle), Cards verdoppeln die Labels je Zelle.

### Entscheidung: Tabellenzahlen handgepflegt in index.html, Abgleich per Test — kein Skript

Die Tabelle ist redaktioneller Seiteninhalt wie die Kurerklärungen und Kostenzeilen, deren Zahlen heute schon von Hand im HTML stehen. Ein Skript müsste index.html zwischen Markern umschreiben und wäre eine zweite schreibende Instanz einer handformatierten Datei: C-001 verbietet Includes (`.nojekyll`) und C-003 jedes Nachladen — ein Laufzeit-Bau gibt es ohnehin nicht, ein Marker-Rewrite brächte aber einen HTML-Template-Mechanismus in die Pipeline plus Formatier- und Merge-Konflikte. Der Abweichungstest liefert dieselbe Garantie wie ein Generator: Er rechnet jede Zelle aus data/*.json nach und meldet Tabelle, Zeile, Spalte und Sollwert. Trade-off akzeptiert: Nach einer (seltenen, A-01) Datenänderung muss die Tabelle von Hand nachgezogen werden; der Test nennt die betroffenen Zellen mit Sollwert. Abgelehnt: `scripts/make_vergleich.py` — zweiter Schreiber ohne Mehrwert über den Test hinaus.

### Methodik (FR-009)

Neuer Unterabschnitt in der Methodik-Sektion (nach «Investitionskosten der Neubauten», vor «Quellen»): wie die Vergleichstabelle aus den sechs Datendateien entsteht — Spitze = Maximum der 24 Stundenwerte, Tagessumme = Summe (1 GW über eine Stunde = 1 GWh), Nettoimport-Spanne aus den Stundenwerten, Rundung kaufmännisch auf 0,1 GW beziehungsweise ganze GWh, unter 0,5 GWh gerundet 0; die Tabellenregel ist massgebend, weicht ein gerundeter Tabellenwert von einer Zahlennennung in Kurerklärung oder alt-Text ab (A-09 f).

### Tests

- **tests/_page.py** (ein Parser-Owner bleibt): PageParser erhält Tabellen-Tracking — je `<table>`: caption, Spaltenköpfe, Zeilen mit th/td-Text. SECTION_IDS bleibt in #11.1 unverändert; mit #11.2 rückt «vergleich» zwischen «mit-neuen-kernkraftwerke» und «methodik» (`test_section_sequence_is_fixed`).
- **tests/_vergleich.py** (neues gemeinsames Testmodul): die FR-014-Regeln als Oracle — Maximum, Summe, `ROUND_HALF_UP`, de-CH-Format (Komma, Apostroph, U+2212), <0,5 → 0 — über data/*.json geladen; wenige Dutzend Zeilen, von QA mit dem Taschenrechner nachrechenbar.
- **Warum der Zellen-Abgleich keine Shipped-Data-Assertion ist:** Der Test pinnt keinen Wert aus data/*.json; er prüft die dokumentierte Ableitung (FR-014) zwischen zwei committeten Artefakten desselben Repos — Datendatei → HTML-Zelle. Die Wahrheit der Daten bleibt beim Validator (Regel im Abschnitt Datenformat unverändert: committete Daten werden nie Wert für Wert getestet). Ein legitimer Datenwechsel darf den Test bewusst rot machen, bis die Momentaufnahme nachgezogen ist — das ist die garantierte Konsistenz zwischen Seite und Daten, kein Fehlalarm.
- **test_page_structure.py, neu für #11.1:** Je Abschnitt genau ein `.diagramm-paar` mit zwei `.diagramm-spalte`, je Spalte eine Figur, Sommer-Figur (`*_sommer.svg`) zuerst (A-09 c); Grid-Regel und Klassennamen in style.css, Regel innerhalb des bestehenden 48-rem-Media-Queries (Token-Check, kein zweiter Breakpoint); weiterhin keine verschachtelten section-Elemente.
- **test_page_structure.py, neu für #11.2:** Abschnitt «vergleich» an der A-05-Position; genau drei Tabellen mit Sommer-/Winter-/Investitionskosten-Caption; je Saison-Tabelle vier Spaltenköpfe (`scope="col"`) und sieben Zeilen (`scope="row"`); alle 42 Saison-Zellen gleich dem `_vergleich`-Oracle, Assert-Meldung mit Tabelle, Zeile, Spalte und Soll- und Istwert; Kosten-Tabelle: Heute-Spalte nur «—», Szenariozellen gleich `investitionskosten`-Block und gleich den Kostenzeilen der Diagramme (Doppel-Abgleich deckt Drift zum #7-Stand ab); Einleitungssatz mit `#methodik`-Link und beiden Referenztag-Daten; Methodik-Schlüsselwörter zur Aggregations- und Rundungsregel.
- **test_delivery.py unverändert:** Das bestehende Grössenbudget deckt das Wachstum (drei Tabellen plus Abschnitt, rund 8 kB, weit unter 2 MB); LCP-, 320-px- und 48-rem-Darstellung bleiben End-to-End-Prüfungen der Abnahme (Regel im Abschnitt «Testentscheidungen»).

### Aufwand und Abfolge

| Layer | Umfang |
|---|---|
| #11.1 index.html + style.css | S — drei Wrapper-Paare, eine Grid-Regel im bestehenden Media-Query |
| #11.1 Tests | S — Struktur-, Reihenfolge- und CSS-Token-Checks; SECTION_IDS unverändert |
| #11.2 index.html | M — neuer Abschnitt mit drei Tabellen (42 Saison- plus 12 Kostenzellen), Einleitungssatz, Methodik-Absatz |
| #11.2 _page.py + _vergleich.py | S bis M — Tabellen-Tracking im Parser, Oracle-Modul |
| #11.2 Tests | M — Zellen-Abgleich gegen data/*.json, Kosten-Doppel-Abgleich, Struktur- und Textprüfungen |

Zwei Tickets in linearer Abfolge: [#11.1] Layout (CSS + Struktur) — kein SECTION_IDS-Update, keine fachliche Kopplung an die Tabelle; [#11.2] Vergleichstabelle + Methodik + Tests — blocked auf #11.1, weil beide Tickets dieselben Dateien bearbeiten (index.html, test_page_structure.py) und die Reihenfolge Abstimmungs- und Merge-Konflikte verhindert. #11 bleibt bis zur Abnahme offen.

### Investitionskosten-Total (#14)

Stand: 02.12.2026 (Ticket #14; Katalog-Commit 91657a5). Umgesetzt werden FR-015 (neu), FR-009 (geändert) und NFR-006 (geändert) nach A-10; das Design ändert keine Anforderungen. Aufgesetzt auf den implementierten Vergleichs-Stand: Drei Tabellen und das Oracle-Modul existieren — #14 bleibt reine Seiten-Schicht (kein Prepare, kein Generator, keine SVG-Regeneration, keine eigene Datendatei; NFR-006: das Total ist eine dokumentierte Rechnung aus den committeten bestand_neubau- und investitionskosten-Blöcken).

- **Oracle `total_row`, Owner bleibt tests/_vergleich.py:** Labelkonstante `TOTAL_ROW` analog COST_ROWS. `total_row(data_dir, scenario)` rechnet je Kategorie des investitionskosten-Blocks die Kapazität aus bestand_neubau — `neubau_gw` plus `ersatzbau_gw` (Kernkraft «mit»: 1,37 + 0,69 = 2,06 GW inklusive Ersatzbau; Bestand/LZB zählt nie, A-10 a) — mal Kostensatz: wert-Sätze tragen in beide Grenzen gleich ein, von/bis-Sätze in unteres und oberes Total (A-10 b). Exakt in Decimal summiert (1 GW × 1 CHF/kW = 1 Mio. CHF), erst das Total kaufmännisch auf 0,1 Mrd. CHF gerundet (ROUND_HALF_UP, nie je Kategorie; A-10 d); Format mit Komma und Gedankenstrich «–» wie die Kostensatz-Bandbreiten («59,2–71,2»), Wertebereich 10–999, Tausender-Apostroph nicht erreicht (FR-015). Der Anker 8'780 bleibt Satz-Hinweis wie in cost_cells, kein zweiter Totalwert (A-10 c); Kategorien ohne Kostensatz-Eintrag (Kernkraft «ohne», Lauf- und Speicherwasserkraft «mit») tragen nichts bei — Datenlage, kein Sondercode. Saison-Assertion analog cost_cells: Sommer- und Winter-Datei müssen dasselbe Total ergeben; die Gleichheit gilt für die Neubau-Kapazitäten (neubau_gw/ersatzbau_gw), nicht für den ganzen bestand_neubau-Block — der Kernkraft-Bestand (LZB) ist saisonal verschieden (2,061 GW Winter, 1,293 GW Sommer, A-10 a), eine Block-Gleichheits-Assertion wäre falsch rot.
- **Siebte Zeile in der EINEN Kostentabelle:** Die Kostensätze sind saison-identisch, deshalb steht die Totalzeile einmal in der bestehenden Investitionskosten-Tabelle (A-09 e), nicht je Saison-Tabelle; die Drei-Tabellen-Struktur des Abschnitts bleibt. Zeile wie die sechs Kategorien mit `scope="row"`, Label «Total Neubauten (Mrd. CHF)» — Einheit im Zeilenlabel wie bei den Saison-Tabellen, die Caption «(CHF/kW)» bleibt unverändert —; Heute-Spalte «—» (kein Neubau), Szenario-Spalten aus dem Oracle, der Rechenweg steht in A-10 f. Unter den Diagrammen bleibt es bei den Stromtyp-Sätzen: keine Totalzeile in den Kostenzeilen der Figuren (A-10 e). Der Einleitungssatz des Vergleichs-Abschnitts bleibt unverändert.
- **Disclaimer in der Totalzeile (FR-015 wörtlich):** Eine Notizzeile direkt unter der Totalzeile in derselben Tabelle (`<td colspan="4">`) trägt den Disclaimer — das Total ist die Summe der Investitionskostensätze der Neubauten, keine Totalkosten-Studie: ohne Netzanschluss, Bauzeit, Zins und Betriebskosten. Trade-off gegen «Disclaimer nur in der Methodik»: FR-015 ordnet den kurzen Disclaimer ausdrücklich der Totalzeile zu; die 105,4 Mrd. CHF brauchen den Vorbehalt am Ort der Zahl, nicht erst im Methodik-Abschnitt. Die Notiz bricht bei 320 px mehrzeilig um (NFR-003 erlaubt Umbruch) und braucht weder eine CSS-Regel noch einen Eingriff in _page.py — sie läuft als normale tr ohne scope mit.
- **Methodik «Vergleichstabelle», 2–3 Sätze (FR-009):** die Rechenregel — Total je Szenario = Summe über die Neubau-Kategorien: Kapazität × Kostensatz, unteres und oberes Total aus den Bandbreiten-Sätzen, Kernkraft «mit» inklusive Ersatzbau, exakt summiert, erst das Total kaufmännisch auf 0,1 Mrd. CHF gerundet, Anker bleibt Satz-Hinweis — und der Disclaimer-Satz. Der bestehende Satz zur massgebenden Tabellenregel bleibt.
- **Tests — Zell-Abgleich gegen den Oracle, keine Literal-Pins, Abnahme bleibt Rendering:** Die Strukturprüfung `test_vergleich_cost_table_has_six_rows_and_heute_dash` wird zur Sieben-Zeilen-Prüfung erweitert: Labels gleich COST_ROWS + TOTAL_ROW, alle mit `scope="row"`, Heute-Spalte überall «—»; die Notizzeile ist die einzige Zeile ohne scope und trägt die Disclaimer-Schlüsselwörter. Neu der Zell-Abgleich beider Szenario-Zellen der Totalzeile gegen `total_row`, Assert-Meldung wie bei cost_cells (Tabelle, Zeile, Spalte, Soll, Ist) — keine Shipped-Data-Assertion aus demselben Grund wie bei #11: geprüft wird die dokumentierte Ableitung FR-015 zwischen zwei committeten Artefakten; ein Datenwechsel darf bewusst rot machen. Negative Prüfung der Setzung A-10 e: keine Kostenzeile der Figuren nennt «Total». Oracle-Einzelprüfungen mit synthetischen Werten (Rundungsgrenze auf der 0,1-Mrd.-Stufe, Komma- und «–»-Format) ergänzen die bestehenden Oracle-Tests; Methodik-Schlüsselwörter zur Total-Rechenregel ergänzen den bestehenden Methodik-Test. test_delivery.py bleibt unverändert — eine Zeile plus Notizzeile weit unter jedem Budget; 320-px- und Lighthouse-Prüfungen bleiben Abnahmestufe.
- **Ein Ticket, keine Child-Zerlegung:** Umfang S wie #11.1 — drei Dateien (index.html, tests/_vergleich.py, tests/test_page_structure.py), keine CSS-, Daten- oder Generator-Änderung, keine Layer-Kopplung; die Teile sind nicht einzeln landbar (Oracle ohne Zeile wäre toter Code, Zeile ohne Oracle ungetestet, Methodik ohne beides ohne Zahl). #14 bleibt ein einziges Umsetzungsticket; Label ready-for-qa, weitere Tickets sind nicht nötig.

### Vergleichskriterien (#15)

Stand: 02.12.2026 (Ticket #15; Katalog-Commit cb3c024). Umgesetzt werden FR-016 (neu), FR-009 (geändert) und NFR-006 (geändert) nach A-11; das Design ändert keine Anforderungen. Aufgesetzt auf den implementierten Vergleichs-Stand von #11 und #14: drei Tabellen, colspan-fähiger Parser und Oracle-Modul sind da — #15 bleibt reine Seiten-Schicht (kein Prepare, kein Generator, keine SVG-Regeneration, keine eigene Datendatei; NFR-006: jede Kriterienzelle ist eine dokumentierte Aggregation aus den committeten Datendateien). Erwartete Werte nach A-11 f, mit den committeten Datendateien nachgerechnet und bestätigt.

- **Oracle `criteria_rows`, Owner bleibt tests/_vergleich.py:** Konstanten im #14-Muster: `CRITERIA_ROWS` geordnet («Importspitze (GW)», «Importstunden (h/Tag)», «Eigenproduktion (GWh/Tag)», «Kernkraft-Anteil (%)»), `CAPACITY_ROW = "Neubau-Kapazität (GW)"` analog `TOTAL_ROW`, Gruppenkopf-Konstante «Kriterien». `criteria_rows(data_dir, season)` liefert Sollzellen in der Form von `season_cells` (Szenario → Label → formatierter Wert): Importspitze = `format_peak` des Maximums der Nettoimport-Stundenwerte, nur für «winter» — im Sommer-Ergebnis entfällt das Label (A-11 b); Importstunden = Anzahl Stundenwerte strikt über null, ganzzahliger Zellenwert; Eigenproduktion = `format_energy` über die 144 Stundenwerte der sechs Kategorien (Summe der Tagessummen); Kernkraft-Anteil = `format_percent` (neu, analog `format_peak`): exakter Quotient der Decimal-Tagessummen (Kernkraft ÷ Eigenproduktion × 100), erst das Ergebnis kaufmännisch auf ganze Prozent (ROUND_HALF_UP, A-11 e) — gerechnet aus den exakten Summen, nie aus gerundeten Tabellenzellen. `capacity_row(data_dir, scenario)`: Summe `neubau_gw + ersatzbau_gw` über alle sechs Kategorien der bestand_neubau-Blöcke (FR-016 wörtlich, nicht nur die Kostensatz-Träger; in den committeten Daten fallen beide gleich aus), Saison-Assertion analog `total_row`, Heute → DASH, Format `format_peak` (34,914 → «34,9», 21,76 → «21,8»).
- **Zeilengruppen in beiden Saison-Tabellen (A-11 a):** Unter der Nettoimport-Zeile die Gruppenkopfzeile «Kriterien» — eine `td colspan="4"` ohne scope, Muster der Disclaimer-Zeile; der Parser braucht keinen Eingriff (colspan wird je Zeile bereits getrackt). Danach die Kriteriumszeilen mit `th scope="row"` und je drei Wertzellen (Heute als Referenz mit ausgewiesen, FR-016), Reihenfolge Importspitze, Importstunden, Eigenproduktion, Kernkraft-Anteil. Sommer 11, Winter 12 Zeilen; Spalten, Köpfe, Captions und Einleitungssatz bleiben unverändert; keine neue CSS-Regel (NFR-003-Umbruch gilt weiter, die Gruppenkopfzeile bricht wie die Disclaimer-Zeile). In der EINEN Kostentabelle die Zeile «Neubau-Kapazität (GW)» direkt über der Totalzeile (A-11 d), `th scope="row"`, Heute-Spalte «—» (kein Neubau), Szenario-Werte aus `capacity_row`; die Tabelle hat damit 9 Zeilen, Caption unverändert (Einheit im Label, Totalzeile als Vorbild). Das Total wird nicht gedoppelt — es bleibt die bestehende Totalzeile (A-11 g).
- **Methodik «Vergleichstabelle», kurz je Kriterium (FR-009):** die Kriterien-Ableitungen — Importspitze = Maximum der Nettoimport-Stundenwerte, nur Wintertabelle (am Sommertag herrscht in allen drei Fällen durchgehend Exportüberschuss); Importstunden = Anzahl Stunden mit Nettoimport strikt über null (0/0/0 am Sommertag ist die Aussage, kein Darstellungsfehler); Eigenproduktion = Summe der sechs Tagessummen; Kernkraft-Anteil = Kernkraft-Tagessumme ÷ Eigenproduktion × 100, exakt gerechnet, erst das Ergebnis kaufmännisch auf ganze Prozent; Neubau-Kapazität = Neubau plus Ersatzbau über alle Kategorien, die Kapazitätsbasis des Totals — und die Limitierung: qualitative Dimensionen (Versorgungssicherheit-Risiko, CO2, Netzstabilität) bleiben ausserhalb, weil dazu keine publizierten Werte in den Datendateien liegen (C-005).
- **Tests — Zell-Abgleich gegen den Oracle, keine Literal-Pins:** Strukturgrössen-Tests erweitern: Saison-Tabelle Sommer 11 / Winter 12 Zeilen — Labels = `SEASON_ROWS`, Gruppenkopf, dann die Kriterien-Labels je Saison, alle Datenzeilen `scope="row"`, die Gruppenkopfzeile die einzige Zeile ohne scope (colspan 4, Text «Kriterien», Position zwischen Saison- und Kriterienzeilen); Kostentabelle 9 Zeilen — Labels = `COST_ROWS` + `CAPACITY_ROW` + `TOTAL_ROW`, Heute-Spalte überall «—». Zell-Abgleich aller Kriterien-Zellen gegen `criteria_rows` und der Neubau-Kapazität gegen `capacity_row`, Assert-Meldung wie bei `season_cells`/`total_row` (Tabelle, Zeile, Spalte, Soll, Ist); die 0/0/0-Sommerzeile der Importstunden läuft über denselben Abgleich, ein Testkommentar hält A-11 c fest (0 ist die Aussage). Absenzprüfungen: «Importspitze (GW)» fehlt in der Sommertabelle (A-11 b) und in der Kostentabelle; «Neubau-Kapazität (GW)» fehlt in beiden Saison-Tabellen (saisonal identisch, A-11 d). Oracle-Einzelprüfungen mit synthetischen tmp_path-Fixtures (Muster `test_vergleich_total_*`): Zählung strikt > 0 (genau null zählt nicht); Prozent exakt gerechnet und erst gerundet — künstliche Lage, bei der der Quotient aus gerundeten Zellen abweichen würde; Kapazitätssumme zählt Ersatzbau mit und Kategorien ohne Kostensatz; Komma-Format der neuen Formatierer. Methodik-Test erweitert um Schlüsselwörter der Kriterien-Ableitungen und der Limitierung. test_delivery.py bleibt unverändert; 320-px- und Lighthouse-Prüfungen bleiben Abnahmestufe.
- **Ein Ticket, keine Child-Zerlegung:** Umfang S wie #14 — drei Dateien (index.html, tests/_vergleich.py, tests/test_page_structure.py), keine CSS-, Daten- oder Generator-Änderung, keine Layer-Kopplung; die Teile sind nicht einzeln landbar (Oracle ohne Zeilen wäre toter Code, Zeilen ohne Oracle ungetestet, Methodik ohne beides ohne Zahl). #15 bleibt ein einziges Umsetzungsticket; Label ready-for-qa, weitere Tickets sind nicht nötig.

## Offene Punkte (keine Anforderungsänderung)

- OQ-01 und OQ-02 bleiben offen; bis zur Entscheidung gelten A-03 und A-01.
- Impressum-Kontakt (FR-010) muss der Betreiber liefern; bis dahin dient das GitHub-Profil als Kontaktmöglichkeit.
- Die Methodik-Defaults (Saisonfenster, Mittel statt Median, «Form aus EP2050+, Niveau aus Axpo») sind innerhalb A-02 dokumentierte Setzungen und auf Nutzerentscheid änderbar.
