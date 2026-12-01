# Bestand/Neubau und Investitionskosten — Rohdaten und Herleitung

Grundlage der Felder `bestand_neubau` und `investitionskosten` in den vier
2050-Datendateien (FR-011, FR-012, A-07, A-08, NFR-006). Beide Tabellen tragen
je Zeile Quelle, Fundstelle und Zitat; eine Zeile ohne Fundstelle lehnt der
Leser in `generators/prepare_common.py` ab (C-005).

## `anlagenpark_2024.csv`

Installierte Leistung Ende 2024 je Diagrammkategorie (`kategorie,gw,quelle,fundstelle,zitat`).
Werte aus dem Requirements-Katalog (Datenquellen-Sektion «Bestand 2024»).

| Kategorie | GW | Quelle |
|---|---:|---|
| Kernkraft | 2.97 | IEA PVPS, NSR Switzerland 2024 |
| Thermisch | 1.21 | IEA PVPS, NSR Switzerland 2024 |
| Laufwasserkraft | 4.277 | BFE, Stand der Wasserkraftnutzung 31.12.2024 |
| Speicherwasserkraft | 12.299 | BFE, Stand der Wasserkraftnutzung 31.12.2024 |
| Windkraft | 0.1 | IEA PVPS, NSR Switzerland 2024 |
| Photovoltaik | 8.2 | BFE, Statistik Sonnenenergie 2024 |

Die BFE-Statistik nennt die Wasserkraft nur als Summe (16'576 MW). Die
Aufteilung Lauf/Speicher folgt den dort publizierten Anteilen an der maximal
möglichen Leistung: Laufkraftwerke 25.8 % (4'277 MW), Speicher 49.8 % +
Pumpspeicher 21.2 % + reine Umwälzwerke 3.2 % = 74.2 % (12'299 MW). Das ist
eine dokumentierte Rechnung aus publizierten Werten, keine Digitisierung.

## `investitionskosten.csv`

Kostensätze je Szenario und Kategorie (`szenario,kategorie,wert|von,bis,anlage,quelle,fundstelle,preisstand,annahme,anker_wert,anker_quelle`),
zeilenweise die Kostensatz-Tabelle des Katalogs.

- `ohne` — EP2050+ Technischer Bericht, Preisstand 2020: Photovoltaik 1'525
  (2050), Windkraft 2'533 (2050), Laufwasserkraft 5'694, Speicherwasserkraft
  1'616–6'338 (Anlagentyp-Annahme), Gasturbine 755 (2050). Kernkraft hat 2050
  keine Anlagen und damit keinen Satz.
- `mit` — Axpo Makroökonomische Analyse, Kostensätze 2025: Wind onshore 2'327,
  PV 800–4'420 (Dach/Alpin/Freifläche, Anlagentyp-Annahme), CCGT 1'578; dazu
  die ETH/PSI-Bandbreite Kernkraft 5'000–12'000 mit dem Axpo-Anker 8'780.
  Axpo druckt keinen Wasserkraftsatz; die EP2050+-Sätze (Preisstand 2020)
  stehen als Fallback in der Tabelle, werden aber nur bei Neubau grösser null
  ausgegeben.

Ausgegeben wird je Kategorie mit `neubau_gw > 0` genau ein Block (`chf_pro_kw`
als `{"wert": …}` oder `{"von": …, "bis": …}` plus Quelle, Fundstelle,
Preisstand, optional Anlage/Annahme und bei Kernkraft der Anker); Kategorien
ohne Neubau erhalten keinen Kostenblock (FR-012, Validator).

## Zwei Szenarien, zwei Ableitungen

- **ZERO Basis (ohne):** Szenariokapazität 2050 aus Tabelle 11 des
  EP2050+-Kurzberichts (`scripts/prepare_ep2050.py`): Wasserkraft 20.0,
  Photovoltaik 37.5, Wind 2.2, Kernkraft 0.0, fossile 0.3 + gekoppelte 1.0.
  Wasser wird im Verhältnis des Anlagenparks 2024 auf Lauf und Speicher
  verteilt; Bestand = Anlagenpark 2024, Neubau = Kapazität minus Anlagenpark.
- **Koexistenz (mit):** publizierter Axpo-Zubau 2025 bis 2050 (Synthese
  Folie 39: Wind +2.5 GW, PV +16.8 GW, Gas +0.4 GW, Kern +2.2 GW); Bestand =
  Anlagenpark 2024, Neubau = Zubau. Wasserkraft ohne publizierten Zubau, damit
  alles Bestand. Kernkraft als Dreiband (A-04): Ersatzbau 0.69 GW, Neubau
  1.37 GW konstant, Bestand = Tagesleistung minus 2.06 GW.

Ist der Anlagenpark grösser als die Szenariokapazität, cappet der Bestand auf
den Szenariowert und der Neubau ist null («alles Bestand», A-07).

## Reproduktion

1. `uv run python scripts/prepare_ep2050.py`
2. `uv run python scripts/prepare_axpo.py`
3. `uv run python scripts/prepare_swissgrid.py`
4. `uv run python scripts/validate_data.py`
