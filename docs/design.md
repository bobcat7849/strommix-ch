# Design — Strommix Schweiz: heute vs. 2050

Technisches Design zu `docs/requirements.md` (FR-001 bis FR-010, NFR-001 bis NFR-007, C-001 bis C-008, A-01 bis A-06); Begriffe aus `docs/glossary.md`. Das Design ändert keine Anforderungen. Stand: 30.11.2026.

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

## Offene Punkte (keine Anforderungsänderung)

- OQ-01 und OQ-02 bleiben offen; bis zur Entscheidung gelten A-03 und A-01.
- Impressum-Kontakt (FR-010) muss der Betreiber liefern; bis dahin dient das GitHub-Profil als Kontaktmöglichkeit.
- Die Methodik-Defaults (Saisonfenster, Mittel statt Median, «Form aus EP2050+, Niveau aus Axpo») sind innerhalb A-02 dokumentierte Setzungen und auf Nutzerentscheid änderbar.
