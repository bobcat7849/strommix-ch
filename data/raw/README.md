# Rohdaten-Auszug EP2050+ ZERO Basis 2050

Inventar und Herleitung des Auszugs `ep2050_zero_basis_2050.csv`. Grundlage der
Datendateien `data/zero_basis_sommer.json` und `data/zero_basis_winter.json`
(FR-003, A-02, NFR-006).

## Quelle

- BFE Energieperspektiven 2050+, «Stündliche Werte Stromerzeugung und -verbrauch», Oktober 2022.
- URL: https://pubdb.bfe.admin.ch/de/publication/download/11142 (ZIP, 24 645 018 Bytes).
- Abrufdatum: 2026-11-30. SHA-256 des ZIP: `7577367a3315204b1e24fbe412ea2d3e0bd4793219b0439796d302f6c5b4fd04`.
- Das ZIP ist **nicht** im Repository (C-005/NFR); nur der Auszug unten ist committet.

## Inhalt des ZIP (Inventar)

Alle Pfade unter `EP2050+_Stundendaten_Strom_ZERO_Basis_WWB/`.

| Datei | Bytes | Szenario (Titelblatt) | Strategievariante | KKW-Laufzeit | Blätter |
|---|---:|---|---|---:|---|
| `00_Inhaltsübersicht_Strom_Stundendaten_ZERO_Basis_WWB.pdf` | 219 214 | Inhaltsübersicht (1 Seite) | — | — | — |
| `..._WWB_KKW50_aktuelleRahmenbedingungen_2022-10-20.xlsx` | 12 323 391 | Weiter wie bisher | aktuelle Rahmenbedingungen | 50 Jahre | 2020–2050 (5-Jahr-Schritte) |
| `..._ZERO Basis_KKW50_ausgeglicheneJahresbilanz_2022-10-20.xlsx` | 10 731 795 | ZERO Basis | ausgeglichene Jahresbilanz 2050 | 50 Jahre | 2020–2050 (5-Jahr-Schritte) |
| `..._ZERO Basis_KKW60_ausgeglicheneJahresbilanz_2022-10-20.xlsx` | 1 634 152 | ZERO Basis | ausgeglichene Jahresbilanz 2050 | 60 Jahre | nur 2035, kein Blatt 2050 |

Die PDF-Inhaltsübersicht beschriftet die erste Datei abweichend als «ZERO Basis»;
massgeblich sind die Titelblätter der Arbeitsmappen (oben aufgeführt).

**Gewählt:** `ZERO Basis_KKW50_ausgeglicheneJahresbilanz`, Blatt `2050`. Das ist
das ZERO-Basis-Szenario ohne neue Kernkraftwerke (FR-003, A-03) mit einem
vollständigen Jahr 2050. Die KKW60-Arbeitsmappe enthält kein Blatt 2050; die
WWB-Arbeitsmappe ist das Szenario «Weiter wie bisher», nicht ZERO Basis.

## Jahr und Kategorien (Blatt 2050)

- Jahr: 2050, Stunden 1–8760 (Excel-Datenzeilen 20–8779), 365 Kalendertage.
- Spalten (Excel B–U): Stunde; Laufwasserkraft; Speicherkraftwerke; Pumpspeicher
  gesamt (PSW); Kernkraftwerke; Photovoltaik; Wind; Biomasse; Sonstige; Importe;
  Exporte; Importsaldo; EE-Abregelung; leer; Nachfrage inflexibel; Elektrolyse
  flexibel; PSW Verbrauch; E-Mobilität flexibel; Wärmepumpe flexibel; Summe
  Verbrauch; leer.
- Einheit: GWh/h, also GW. Quelleinheit und Zielreihen sind identisch.

## Auszug `ep2050_zero_basis_2050.csv`

- SHA-256: `8eef2fd2b69f1e7a84d49b4746b965fadf5976fb4b2a2195f2633d15e102b505`
  (710 224 Bytes, 8760 Datenzeilen).
- Spalten: `datum,stunde,laufwasserkraft,speicherkraftwerke,pumpspeicher,kernkraft,photovoltaik,wind,biomasse,sonstige,summe_verbrauch,importe,exporte`.
- `stunde` 0–23; Quellstunde 1 entspricht 00:00–01:00 (Stundenindex 0).
- Werte in GW, auf 1 MW (drei Nachkommastellen) gerundet wie das Datenformat in
  `docs/design.md`.
- `importe` und `exporte` dienen der Nachprüfung des publizierten Importsaldos;
  die Datendateien berechnen den Nettoimport aus Verbrauch minus Produktion.

## Methodik-Defaults (docs/design.md)

- **Saisonfenster:** Sommer 1. April–30. September 2050 (183 Tage); Winter
  1. Januar–31. März und 1. Oktober–31. Dezember 2050 (182 Tage).
- **Szenariotag:** Stundenwert-Mittel je Kategorie und Stunde über alle
  Kalendertage des Fensters; keine Glättung, kein Median.
- **Kategorien-Mapping:** Kernkraft ← Kernkraftwerke; Thermisch ← Biomasse +
  Sonstige (fossile Kraftwerke, Geothermie); Laufwasserkraft ← Laufwasserkraft;
  Speicherwasserkraft ← Speicherkraftwerke + Pumpspeicher (Turbinieren);
  Windkraft ← Wind; Photovoltaik ← Photovoltaik. Pumpstrom (PSW Verbrauch) ist
  in «Summe Verbrauch» enthalten und erscheint damit im Netzverbrauch.
- **Netzverbrauch:** Summe Verbrauch (inkl. Pumpstrom, Elektrolyse, E-Mobilität,
  Wärmepumpen).
- **Nettoimport:** Summe Verbrauch − Summe der acht Erzeugungsspalten je Stunde;
  positiv = Importüberschuss. Der publizierte Importsaldo (Importe − Exporte)
  weicht um höchstens 0,05 GW je Stunde ab.
- **Hinweis Photovoltaik:** Die BFE-Spalte umfasst Anlagen mit und ohne Batterie
  (Anmerkung 2); die Stundenwerte sind deshalb auch nachts teilweise von null
  verschieden.
- **Bestand/Neubau und Investitionskosten:** Szenariokapazitäten (Tabelle 11,
  Spalte 2050), Anlagenpark 2024 und Kostensätze in
  `data/raw/README_bestand_neubau.md`.

## Reproduktion

1. ZIP von der Quelle oben laden und entpacken (nicht committen).
2. Blatt `2050` der Datei `ZERO Basis_KKW50_ausgeglicheneJahresbilanz` als CSV
   mit den Spalten oben und auf 1 MW gerundeten Werten ablegen.
3. `uv run python scripts/prepare_ep2050.py`
4. `uv run python scripts/validate_data.py data/zero_basis_*.json`
