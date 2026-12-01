# Requirements — Strommix Schweiz: heute vs. 2050

Projekt: Statische Website (GitHub Pages, Deutsch), privat und nicht-kommerziell. Sie zeigt in einfacher Sprache, wie sich der Schweizer Strommix bis 2050 verändern kann: den heutigen Mix aus echten Tagesverlaufsdaten sowie zwei publizierte 2050-Szenarien — mit und ohne neue Kernkraftwerke — jeweils als typischer Sommertag und typischer Wintertag. Grundlage dieses Katalogs: Ticket #1 (bobcat7849/strommix-ch) mit den dort vom Nutzer bestätigten Fakten; erweitert am 01.12.2026 durch Ticket #7 (Nutzerentscheid 2026-12-01: Bestand/Neubau je Kategorie, Investitionskosten der Neubauten, Kürzung der Kurerklärungen und alt-Texte). Begriffe folgen `docs/glossary.md`.

Politischer Kontext für die Einleitung (FR-001): Das Stromgesetz 2024 hebt das Neubauverbot für Kernkraftwerke auf und setzt Ausbauziele (rund 45 TWh neue Erneuerbare bis 2050, Winter-Nettoimporte höchstens 5 TWh); ob die Schweiz neue Kernkraftwerke baut, ist offen.

## Datenquellen

### Heute — echte Tagesverläufe

| Quelle | Inhalt | URL |
|---|---|---|
| Swissgrid, Energieübersicht Schweiz | Stündliche Werte als CSV/Excel aus Realtime-Systemen: Produktion nach Erzeugungsart (Kernkraft, thermische Erzeugung, Laufwasserkraft, Speicherwasserkraft, Erwartungswerte Photovoltaik, Windkraft), Netzverbrauch, Importe/Exporte. Primärquelle für die «heute»-Diagramme. | https://www.swissgrid.ch/de/home/customers/topics/energy-data-ch.html |
| energy-charts.info (Fraunhofer ISE) | Stündliche öffentliche Stromproduktion Schweiz, Chart und freie API; Zweitquelle/Ausweichoption. | https://energy-charts.info/charts/power/chart.htm?l=de&c=CH , API: https://api.energy-charts.info |
| energiedashboard.ch (BFE) | Aufbereitete Swissgrid-Daten (Produktion nach Kategorie, Verbrauch, Importe/Exporte). | https://www.energiedashboard.ch/strom/produktion |
| BFE, Elektrizitätsstatistik | Jahreswerte nach Erzeugungsart zur Einordnung der Tagesverläufe. | https://pubdb.bfe.admin.ch/de/sammlungen/elektrizitaetsstatistik |

### 2050 — publizierte Szenarien

| Quelle | Inhalt | URL |
|---|---|---|
| BFE Energieperspektiven 2050+ (EP2050+; Prognos/TEP/Infras/Ecoplan) | Offizielles Netto-Null-Szenario ZERO Basis **ohne** neue Kernkraftwerke; bestehende Kernkraftwerke laufen nach Modellannahme bis spätestens 2050 aus. Primärquelle für «2050 ohne neue Kernkraftwerke». | Übersicht: https://www.bfe.admin.ch/energieperspektiven , Sammlung: https://pubdb.bfe.admin.ch/de/sammlungen/energieperspektiven2050plus |
| EP2050+, Szenarienergebnisse ZERO Basis | Ergebnisdaten (ZIP) des Szenarios. | https://pubdb.bfe.admin.ch/de/publication/download/10434 |
| EP2050+, Stündliche Werte Stromerzeugung und -verbrauch (ZIP, 23,5 MB, 2022) | Stundenwerte der Szenarien — direkte Grundlage für Szenariotage (typischer Sommer-/Wintertag 2050). | https://pubdb.bfe.admin.ch/de/publication/download/11142 |
| EP2050+, Exkurs Winterstrom | Saisonale Bilanz und Winterproblem im ZERO-Szenario. | https://pubdb.bfe.admin.ch/de/publication/download/10641 |
| EP2050+, Kurzbericht | Einstieg in die Szenariologie. | https://pubdb.bfe.admin.ch/de/publication/download/10323 |
| EP2050+, Webgrafik Stromproduktion | Interaktive Kontrollmöglichkeit der Jahreswerte. | https://www.uvek-gis.admin.ch/BFE/storymaps/AP_Energieperspektiven/index3.html?lang=de |
| Axpo Energy Reports (2026), Synthese | Szenario 2 «Koexistenz» **mit** neuen Kernkraftwerken: zwei neue Grossblöcke (Typ AP-1000, ab ca. 2048/2050, zusammen knapp 10 TWh Winterstrom pro Jahr), Laufzeitverlängerung der bestehenden Werke, geringerer Zubau bei Photovoltaik, Windkraft und Gas als in Szenario 1. Primärquelle für «2050 mit neuen Kernkraftwerken». | https://www.axpo.com/ch/de/wissen/energy-reports.html , Synthese (PDF): https://www.axpo.com/content/dam/axpo19/ch/energy-reports/reports/de/Axpo_Energy_Reports_Synthese_DE.pdf , Szenario-Viewer: https://powerswitcher.axpo.com/de/scenarios/axpo-landscape |
| Axpo Energy Reports, Scenario Analysis with Focus on Winter Power Supply (PDF) | Modellanalysen der Szenarien mit Fokus Winterversorgung; erste Anlaufstelle, wenn für die Szenariotage Tages- oder Stundenwerte gebraucht werden. | https://www.axpo.com/content/dam/axpo19/ch/energy-reports/fachanalysen/Axpo%20Energy%20Reports_Scenario%20Analysis%20with%20Focus%20on%20Winter%20Power%20Supply.pdf |
| ETH Zürich / PSI (29.06.2026), White Paper «Kernkraft und das zukünftige Schweizer Energiesystem» | Neutrale Querlegung beider Wege über vier Energiemodelle. Ohne neue Kernkraftwerke 2050: Photovoltaik 36–43 TWh (rund 50 % des Verbrauchs), Wasserkraft plus Photovoltaik rund drei Viertel der Versorgung, Winter-Nettoimporte 5,4–12,4 TWh. Mit neuen Kernkraftwerken (bei Baukosten 5000 CHF/kW und Staatshilfe): 2,6–4,9 GW Neubau, Winter-Nettoimporte um 1–6 TWh tiefer. Bestehende Werke: Beznau rund 6, Leibstadt rund 10 TWh pro Jahr. | News: https://ethz.ch/de/news-und-veranstaltungen/eth-news/news/2026/06/wann-sich-neue-kernkraftwerke-in-der-schweiz-lohnen.html , White Paper: https://doi.org/10.3929/ethz-c-000801811 , Modelldetails: https://doi.org/10.3929/ethz-c-000801814 , Downloads: https://esc.ethz.ch/publications.html |
| SWEET EDGE, Renewable Energy Outlook II (22.05.2025) | Kontext für alle 2050-Diagramme: Strombedarf steigt von rund 56 TWh heute auf rund 75 TWh 2050; der Ersatz der heutigen Kernkraftwerke umfasst rund 23 TWh. | https://doi.org/10.3929/ethz-b-000735887 , News: https://ethz.ch/de/news-und-veranstaltungen/eth-news/news/2025/05/woher-der-strom-im-jahr-2050-kommt.html |

### Bestand 2024 und Investitionskosten (Ticket #7)

Der EP2050+-Datensatz «Stündliche Werte Stromerzeugung und -verbrauch» (ZIP 11142, Auszug im Repository) trennt Bestand und Neubau nicht: Er enthält je Kategorie nur Produktionsstundenwerte (Spalteninventar in `data/raw/README.md`); dasselbe gilt für die Axpo-Berichte. Die Trennung wird deshalb als dokumentierte Annahme hergeleitet (A-07): Bestand = installierte Leistung Ende 2024 (Anlagenpark 2024), Neubau = Szenariokapazität 2050 minus Anlagenpark 2024. Installierte Leistung und Erzeugung je Technologie bis 2050 nennt der EP2050+-Kurzbericht (Tabellen 10 und 11).

| Zweck | Inhalt | URL |
|---|---|---|
| EP2050+ Kurzbericht | Tabelle 10 (Erzeugung) und Tabelle 11 (installierte Leistung) für ZERO Basis, 2019 → 2050: Wasserkraft 15,5 → 20,0 GW; Photovoltaik 2,5 → 37,5 GW; Windkraft 0,1 → 2,2 GW; Kernkraft 3,0 → 0 GW; fossile 0,5 → 0,3 GW; gekoppelte Erzeugung 0,3 → 1,0 GW — Szenariokapazitäten des «ohne»-Szenarios. | https://pubdb.bfe.admin.ch/de/publication/download/10323 |
| EP2050+ Technischer Bericht | Investitionskosten je Erzeugungstechnologie (CHF/kW, Tabellen «Investitionskosten» im Anhang Annahmen, Preisstand 2020): Photovoltaik 2'331 → 1'525 (2050); Windkraft 3'019 → 2'533 (2050); Laufwasserkraftwerke 5'694; Speicherkraftwerke 6'338; Pumpspeicherkraftwerke 1'616; Gasturbine (Erdgas) 838 → 755 (2050) — Kostensätze des «ohne»-Szenarios. | https://pubdb.bfe.admin.ch/de/publication/download/10783 |
| Axpo Energy Reports, Makroökonomische Analyse (29.01.2026) | Kostensätze 2025 (CHF/kW, Annex): New Nuclear 8'780; Wind onshore 2'327; CCGT Gas 1'578; PV Dach 4'420; PV Alpin 4'420; PV Freifläche 800 — Kostensätze des «mit»-Szenarios. Axpo druckt keinen Wasserkraftsatz. | https://www.axpo.com/content/dam/axpo19/ch/energy-reports/fachanalysen/Axpo%20Energy%20Reports_Makro%C3%B6konomische%20Analyse.pdf |
| ETH Zürich / PSI, White Paper Executive Summary | Bestehende Kernkraftwerke rund 3,0 GW; Neubau kostenoptimal bei Overnight-Kapitalkosten 5'000–8'000 CHF2024/kW; in Europa und den USA werden rund 12'000 CHF/kW beobachtet — Bandbreite Kernkraft. | https://ethz.ch/content/dam/ethz/special-interest/mavt/energy-science-center-dam/publications/Kernkraft_Studie_ETHZ-PSI_ExecSum_DE.pdf |
| PSI, Wissensplattform Kernenergie | TA-SWISS-Studie 2026: Grosskraftwerk der Grösse Leibstadt rund 14–16 Mrd. CHF Baukosten — obere Bandbreite Kernkraft. | https://www.psi.ch/de/wissensplattform-kernenergie/kosten-und-nutzen-von-kernenergie |
| BFE, Statistik Sonnenenergie 2024 | Photovoltaik Ende 2024: 8,2 GW installiert (Neubau 2024: 1'798 MW; Produktion 5'961 GWh) — Anlagenpark 2024, Photovoltaik. | https://www.swissolar.ch/de/news/detail/wachstum-bestaetigt-solarstrom-fuer-2-millionen-haushalte-74307 |
| IEA PVPS, National Survey Report Switzerland 2024 | Installierte Leistung Ende 2024: Wasserkraft 16,6 GW; Kernkraft 2,97 GW; Photovoltaik 8,17 GW; Windkraft 0,1 GW; thermisch 1,21 GW — Anlagenpark 2024, übrige Kategorien; die Aufteilung Lauf-/Speicherwasserkraft ergänzt die Datenerhebung aus der BFE-Elektrizitätsstatistik. | https://iea-pvps.org/wp-content/uploads/2025/09/NSR-Switzerland-2024.pdf |
| Nant de Drance | Realer Anker für Speicher-Neubau: 2,2 Mrd. CHF für 900 MW (rund 2'400 CHF/kW), in Betrieb seit 2022. | https://www.nant-de-drance.ch/fileadmin/user_upload/public/NDD_book_2022_D_14oct_BAT.pdf |

Kostensätze je Kategorie (FR-012; Einheit CHF/kW installierter Leistung, Preisstand der Quelle; «Bandbreite» heisst: die Quelle nennt nur Spannen — bei Kernkraft zeigt die Seite die Bandbreite auf Nutzerentscheid 2026-12-01, A-08):

| Kategorie (Neubau) | «ohne» (EP2050+) | «mit» (Axpo, 2025) | Bandbreite / Annahme-Punkt |
|---|---|---|---|
| Kernkraft | — (kein Neubau) | 8'780 | dargestellt wird die ETH/PSI-Bandbreite 5'000–12'000 CHF/kW, mit Axpo 8'780 als szenario-eigenem Anker und Hinweis auf beobachtete rund 12'000 CHF/kW (Europa/USA) |
| Photovoltaik | 1'525 (2050) | 800–4'420 je Anlagentyp (Dach, Alpin, Freifläche) | Anlagentyp-Mix als Annahme markieren |
| Windkraft | 2'533 (2050) | 2'327 | schmale Spanne; belastbarer Wert vorhanden |
| Speicherwasserkraft | Speicherkraftwerke 6'338; Pumpspeicher 1'616 | EP2050+-Satz (kein Axpo-Satz publiziert) | real: Nant de Drance rund 2'400 CHF/kW (Pumpspeicher) |
| Laufwasserkraft | 5'694 | EP2050+-Satz | — |
| Thermisch (Gas) | 755 (Gasturbine, 2050) | 1'578 (CCGT) | Anlagentyp (Gasturbine/CCGT) nennt die Quellzeile |

Alle Zahlenwerte auf der Website stammen aus diesen Quellen (C-005); die Diagramm-Achse zeigt Leistung in GW (Stundenwerte), Jahreszahlen in TWh.

## Funktionale Anforderungen

| ID | Titel | User Story | Priorität | Status |
|---|---|---|---|---|
| FR-001 | Einleitung | Als Besucher/in möchte ich auf dem Einstieg in wenigen Sätzen erfahren, was die Seite zeigt, woher die Zahlen stammen und warum der Strommix bis 2050 zur Debatte steht, damit ich die Diagramme einordnen kann. | High | Offen |
| FR-002 | Heute — Referenztage | Als Besucher/in möchte ich den Tagesverlauf eines echten Sommertags und eines echten Wintertags des heutigen Strommix als gestapeltes Flächendiagramm sehen (Stundenwerte der Erzeugungsarten und des Netzverbrauchs), damit ich verstehe, wie die Schweiz heute durch den Tag kommt. | High | Offen |
| FR-003 | 2050 ohne neue Kernkraftwerke | Als Besucher/in möchte ich für das Szenario ohne neue Kernkraftwerke den Szenariotag Sommer und den Szenariotag Winter 2050 als Tagesverlauf sehen, damit ich verstehe, wie eine Stromversorgung ohne Kernkraft-Neubau aussehen kann. | High | Offen |
| FR-004 | 2050 mit neuen Kernkraftwerken | Als Besucher/in möchte ich für das Szenario mit neuen Kernkraftwerken den Szenariotag Sommer und den Szenariotag Winter 2050 als Tagesverlauf sehen, damit ich den Unterschied zum Szenario ohne Neubau erkennen kann. | High | Offen |
| FR-005 | Einheitliche Darstellung | Als Besucher/in möchte ich, dass alle Tagesverläufe dieselben Kategorien in derselben Reihenfolge, dieselben Farben und innerhalb einer Jahreszeit identische Achsenskalierung verwenden, damit ich die Diagramme direkt vergleichen kann. Änderung (Ticket #7): In den 2050-Diagrammen ist jede Kategoriefläche in Teilbänder unterteilt — unten Bestand, oben Neubau (nur wo Neubau existiert); bei Kernkraft im «mit»-Szenario liegt zwischen beiden das Teilband Ersatzbau (A-04). Alle Teilbänder nutzen in allen Diagrammen dieselbe Kodierung je Kategorie (NFR-004). | High | Offen |
| FR-006 | Verbrauch und Nettoimporte sichtbar | Als Besucher/in möchte ich zu jedem Tagesverlauf die Linie des Netzverbrauchs und die Nettoimporte im Diagramm sehen, damit ich erkenne, wann die eigene Produktion den Verbrauch deckt und wann Importe die Lücke füllen. | High | Offen |
| FR-007 | Kurerklärungen | Als Besucher/in möchte ich zu jedem Diagramm die wichtigste Aussage in einfacher Sprache, damit ich die Kernaussage ohne Fachwissen verstehe. Änderung (Ticket #7): Gekürzt auf höchstens zwei Sätze und höchstens 30 Wörter (NFR-007); die Methodik-Sektion bleibt unverändert ausführlich (FR-009). | High | Offen |
| FR-008 | Quellen am Diagramm | Als Besucher/in möchte ich unter jedem Diagramm Quelle, Link (URL) und Stand der Daten sehen, damit ich die Zahlen selbst prüfen kann. | High | Offen |
| FR-009 | Methodik und Szenario-Vorbehalt | Als Besucher/in möchte ich eine Methodik-Sektion, die erklärt, wie Referenztage und Szenariotage entstanden sind und dass Szenarien Modelle verschiedener Studien mit unterschiedlichen Annahmen sind, damit ich die 2050-Diagramme nicht als Vorhersage lese. | High | Offen |
| FR-010 | Impressum | Als Besucher/in möchte ich ein Impressum mit Betreiber und Kontaktmöglichkeit, damit ich weiss, dass die Seite privat und nicht-kommerziell ist. | Low | Offen |
| FR-011 | Bestand, Ersatzbau und Neubau je Kategorie (Neu, Ticket #7) | Als Besucher/in möchte ich in jedem 2050-Diagramm erkennen, welcher Teil jeder Erzeugungskategorie 2050 aus Anlagen besteht, die Ende 2024 schon stehen (Bestand), und welcher neu gebaut wird (Neubau) — bei Kernkraft im «mit»-Szenario zusätzlich, welcher Neubau stillgelegte Bestandsanlagen ersetzt (Ersatzbau) —, in derselben Kodierung in allen vier 2050-Diagrammen, damit ich sehe, wie viel Neues gebaut werden müsste. Die Heute-Diagramme zeigen keinen Neubau-Anteil; ein standardisierter Hinweis nennt dort, dass alle Anlagen Bestand (Anlagenpark 2024) sind. | High | Offen |
| FR-012 | Investitionskosten der Neubauten (Neu, Ticket #7) | Als Besucher/in möchte ich am oder neben jedem 2050-Diagramm je Kategorie mit Neubau-Anteil die Investitionskosten mit Einheit (CHF/kW) samt Quelle sehen, damit ich die Grössenordnung der nötigen Investitionen einschätzen kann. Darstellungsregel: Je Kategorie erscheint genau eine Kostengrösse — der publizierte Satz der Szenario-Studie (A-08) oder, wo nur Spannen existieren, die Bandbreite als Annahme markiert; Kernkraft zeigt die ETH/PSI-Bandbreite 5'000–12'000 CHF/kW mit dem Axpo-Satz 8'780 als szenario-eigenem Anker und dem Hinweis auf beobachtete rund 12'000 CHF/kW (Nutzerentscheid 2026-12-01 zu OQ-04; C-005). | High | Offen |

## Nicht-funktionale Anforderungen

| ID | Titel | Anforderung | Kategorie | Priorität | Status |
|---|---|---|---|---|---|
| NFR-001 | Ladezeit | Largest Contentful Paint der Startseite beträgt höchstens 2,5 s unter Lighthouse-Testbedingungen (mobil, gedrosseltes Netz). | Performance | High | Offen |
| NFR-002 | Übertragungsgrösse | Die erste Auslieferung der Seite (HTML, CSS, JS, Bilder, Schriften) ist insgesamt höchstens 2 MB gross. | Performance | Medium | Offen |
| NFR-003 | Responsive Darstellung | Die Seite ist ab 320 px Breite ohne horizontales Scrollen nutzbar; Diagramme bleiben dabei mindestens 300 px hoch und mit lesbaren Beschriftungen erhalten. | Usability | High | Offen |
| NFR-004 | Barrierefreiheit | WCAG 2.1 AA: Textkontrast mindestens 4,5:1; jedes Diagramm hat eine Textalternative mit seiner Kernaussage; keine Information wird allein über Farbe getragen (Kategorien direkt beschriftet oder zusätzlich durch Muster unterscheidbar). Änderung (Ticket #7): gilt auch für die Bestand/Neubau-Unterteilung innerhalb einer Kategorie (FR-011). | Usability | High | Offen |
| NFR-005 | Browserunterstützung | Die Seite funktioniert in den letzten zwei Hauptversionen von Chrome, Edge, Firefox und Safari (Desktop und mobil). | Portability | Medium | Offen |
| NFR-006 | Daten-Nachvollziehbarkeit | Zu jedem Diagramm liegt eine Datendatei (z. B. `data/<name>.json` oder `.csv`) im Repository, die im Kopfbereich Quelle-URL und Abrufdatum der Rohdaten nennt. Änderung (Ticket #7): Die 2050-Datendateien führen je Kategorie zusätzlich den Bestand/Neubau-Split mit Herleitung und Fundstellen (A-07; bei Kernkraft im «mit»-Szenario die drei Teilbänder Bestand, Ersatzbau, Neubau) sowie die Investitionskostengrösse in CHF/kW mit Fundstelle (A-08); die Heute-Datendateien nennen den Bestand-Hinweis (FR-011). | Maintainability | High | Offen |
| NFR-007 | Verständlichkeit | Jeder Kurerklärungstext (FR-007) ist höchstens 30 Wörter lang (Kürzung auf rund 50 %, Ticket #7), und jeder alt-Text eines Diagramms ist höchstens 15 Wörter lang; beide nennen mindestens eine konkrete Zahl aus dem zugehörigen Diagramm. | Usability | Medium | Offen |

## Constraints

| ID | Titel | Constraint | Kategorie | Quelle | Priorität | Status |
|---|---|---|---|---|---|---|
| C-001 | Hosting | Die Seite wird auf GitHub Pages unter https://bobcat7849.github.io/strommix-ch/ veröffentlicht (Projektseite, Basispfad `/strommix-ch/`). | Technical | | High | Offen |
| C-002 | Statisch | Die Website ist vollständig statisch: kein Servercode, keine Datenbank; alle Diagrammdaten stammen aus Datendateien im Repository (siehe NFR-006). | Technical | | High | Offen |
| C-003 | Keine Interaktivität | Keine Slider, Filter oder sonstigen steuernden Elemente; die Diagramme sind statisch. | Business | | High | Offen |
| C-004 | Sprache | Alle Inhalte sind auf Deutsch (Schweizer Hochdeutsch ohne Eszett); keine weiteren Sprachen. | Business | | High | Offen |
| C-005 | Datenbasis | Heute: ausschliesslich echte, gemessene Stundenwerte (Swissgrid Energieübersicht Schweiz; Ausweichoptionen energy-charts.info, energiedashboard.ch). 2050: ausschliesslich Werte aus den publizierten Szenarien der Datenquellen-Sektion (EP2050+, Axpo Energy Reports, ETH/PSI). Keine erfundenen Zahlen. Änderung (Ticket #7): Gleiches gilt für die Investitionskosten (FR-012) und den Bestand/Neubau-Split (FR-011): nur publizierte Werte, jede Zahl mit Fundstelle; Herleitungen nach A-07/A-08 sind dokumentierte Rechnungen aus publizierten Werten und als solche gekennzeichnet; eigene Schätzungen und Digitisierungen bleiben verboten. | Business | | High | Offen |
| C-006 | Lizenzen und Quellen | Die Nutzungsbedingungen der Datenanbieter werden eingehalten, und jede Quelle wird auf der Seite genannt und verlinkt (FR-008). | Regulatory | Nutzungsbedingungen Swissgrid / BFE / Fraunhofer ISE / Axpo | High | Offen |
| C-007 | Privat und ohne Tracking | Die Seite ist privat und nicht-kommerziell: keine Werbung, kein Analytics, keine Cookies, keine personenbezogenen Daten (deshalb kein Cookie-Banner). | Business | | High | Offen |
| C-008 | Betriebskosten | Die Betriebskosten betragen CHF 0 (GitHub-Pages-Gratisangebot, keine externen Dienste). | Business | | Medium | Offen |

## Annahmen

- **A-01 Referenztage «heute»:** Zwei feste, reale Kalendertage (je einer pro Jahreszeit), ausgewählt bei der Datenerhebung: ein normaler Wochentag ohne Feiertag, ohne Zeitumstellung und ohne Extremwetterlage; das genaue Datum und die Quelle stehen am Diagramm. Keine automatische Aktualisierung — die Seite bleibt eine Momentaufnahme (C-002, C-003).
- **A-02 Szenariotage 2050:** Typischer Tag je Szenario und Jahreszeit. Bevorzugt direkt aus publizierten Stundenwerten (EP2050+ «Stündliche Werte Stromerzeugung und -verbrauch»; für das Axpo-Szenario prüfen: Szenario-Fachanalyse zur Winterversorgung). Falls keine Stundenwerte verfügbar sind, aus den publizierten Jahres- und Winterwerten herleiten. Die gewählte Herleitung dokumentiert die Methodik-Sektion (FR-009).
- **A-03 Szenarien-Paarung (Standard):** «Ohne neue Kernkraftwerke» = BFE EP2050+ ZERO Basis (offiziell, Netto-Null); «mit neuen Kernkraftwerken» = Axpo Energy Reports «Koexistenz»; das ETH/PSI-White Paper dient als neutrale Einordnung der Bandbreiten. Die Seite weist aus, dass die Szenarien aus verschiedenen Studien mit unterschiedlichen Annahmen (u. a. Strombedarf) stammen (FR-009). Alternative Paarung: siehe offene Frage OQ-01.
- **A-04 Kernkraft als eine Kategorie:** Im «mit»-Szenario werden die verlängerten bestehenden und die neuen Blöcke zusammen als eine Kategorie «Kernkraft» gezeigt; die Zusammensetzung erklärt der Kurerklärungstext. Nutzerentscheid vom 2026-12-01: der Koexistenz-Wintertag zeigt 18 TWh Kernkraft (9 TWh Laufzeitverlängerung gemäss Axpo-Folie 42, Beznau scheidet ab 2033 aus, plus 9 TWh Neubau gemäss Folie 39) — bewusst abweichend vom publizierten Axpo-Balken «Bestand 0»; Änderbarkeit bleibt möglich. Änderung (Ticket #7; Nutzerentscheid 2026-12-01 zu OQ-03): Im Bestand/Neubau-Split besteht die Kategorie Kernkraft 2050 im «mit»-Szenario aus drei Teilbändern: Bestand = Laufzeitverlängerung (Gösgen und Leibstadt, 80 Jahre; Hinweis «verlängerte Laufzeit»), Ersatzbau = Beznau-Ersatz (rund 3 TWh Winter; Herleitung nach A-07), Neubau = restliche Leistung der zwei AP1000-Blöcke (rund 6 TWh Winter). Die Winter-Summe bleibt 18 TWh (9 + 3 + 6), unverändert zum ersten Nutzerentscheid.
- **A-05 Seitenaufbau:** Eine Einzelseite mit fester Abschnittsfolge: Einleitung, Heute (Sommer/Winter), 2050 ohne neue Kernkraftwerke, 2050 mit neuen Kernkraftwerken, Methodik und Quellen, Impressum.
- **A-06 Erwartungswerte Photovoltaik:** Die heutigen PV-Stundenwerte sind Erwartungswerte (Modellschätzung für dezentrale Anlagen); der Hinweis steht am jeweiligen Diagramm.
- **A-07 Bestand/Neubau-Ableitung (Ticket #7):** Bestand je Kategorie = installierte Leistung Ende 2024 (Anlagenpark 2024; Quellen in der Datenquellen-Sektion). Neubau = Szenariokapazität 2050 minus Anlagenpark 2024. Szenariokapazitäten: ZERO Basis aus EP2050+ Kurzbericht Tabelle 11; Koexistenz aus publizierten Axpo-Werten (Kernkraft-Neubau 2,2 GW). Wo eine Kategorie keinen publizierten Zubau hat, gilt die dokumentierte Herleitung aus den publizierten Jahreswerten über die heutige Vollbenutzungsstunden — Rechnung in der Methodik, keine Digitisierung; ein publizierter Zubau ist die stärkere Quelle und geht der Herleitung vor (Klarstellung 01.12.2026, keine Verhaltensänderung). Der Bestand-Anteil erscheint je Stunde als konstanter Kapazitätsanteil am unteren Rand der Kategoriefläche; ist der Anlagenpark 2024 grösser als die Szenariokapazität (z. B. bei Wasserkraft), bleibt die ganze Kategoriefläche Bestand (Hinweis). Massgeblich ist der Anlagenpark 2024, nicht das Modell-Basisjahr der Studie (EP2050+: 2019) — Anlagen aus 2020 bis 2024 zählen hier bereits zum Bestand. Ersatzbau (nur Kernkraft im «mit»-Szenario; Nutzerentscheid 2026-12-01 zu OQ-03): 0,69 GW konstante Grundlast in beiden Szenariotagen, hergeleitet aus Beznau 3 TWh Winter (Synthese Folie 42) geteilt durch 182 Wintertage zu 24 Stunden — dokumentierte Setzung. Konsistenz-Anker: ETH/PSI nennt Beznau rund 6 TWh pro Jahr; 0,69 GW × 8760 Stunden ≈ 6 TWh. Unter Ersatzbau wird nichts Eigenes gebaut: Es ist Teil der Leistung der zwei AP1000-Blöcke — eigene Ersatzkraftwerke ohne bestimmte Technologie wären nicht publizierte Erzeugung (C-005). Neubau zeigt die restliche AP1000-Leistung (9 TWh Winter minus 3 TWh Ersatzbau ≈ 6 TWh ≈ 1,37 GW). Die sommerliche Aufteilung von Bestand und Neubau folgt dem bestehenden Sommerrezept (A-02, `data/raw/README_axpo.md`); alle Rechnungen stehen in der Methodik.
- **A-08 Investitionskostensätze (Ticket #7):** Je Szenario gelten die Kostensätze der eigenen Studie («ohne»: EP2050+ Technischer Bericht; «mit»: Axpo Makroökonomische Analyse, Kostensätze 2025; Werte in der Datenquellen-Sektion). Wo eine Studie keinen Satz druckt (Wasserkraft bei Axpo), gilt der EP2050+-Satz. Wo nur Bandbreiten existieren (PV-Anlagentypen), wird die Bandbreite gezeigt und als Annahme markiert. Für Kernkraft zeigt die Seite die ETH/PSI-Bandbreite 5'000–12'000 CHF/kW mit dem Axpo-Satz 8'780 als szenario-eigenem Anker und dem Hinweis, dass in Europa und den USA rund 12'000 CHF/kW beobachtet werden (Nutzerentscheid 2026-12-01 zu OQ-04). Die Sätze sind Baukosten je installiertem Kilowatt ohne Betriebs- und Kapitalkosten; Preisstand und Einheit nennt die Quellzeile am Diagramm.

## Offene Fragen

Keine offene Frage blockiert — es gilt jeweils die dokumentierte Annahme, bis der Nutzer anders entscheidet.

- **OQ-01 Szenarien-Paarung:** Standard ist A-03 (BFE ZERO Basis + Axpo «Koexistenz», mit klarem Quellenhinweis auf die unterschiedlichen Studienrahmen). Alternative: beide Szenarien aus den Axpo Energy Reports (Szenario 1 «Erneuerbare + Gas» vs. Szenario 2 «Koexistenz») — dann stammt der Vergleich aus einer Studie mit einheitlichen Annahmen, aber beide Diagramme aus einer Industriestudie. Entscheidung des Nutzers, wenn die Herkunft wichtiger ist als die Modellkonsistenz oder umgekehrt.
- **OQ-02 Konkrete Referenztage:** Datum von Sommertag und Wintertag für «heute» wählt die Umsetzung nach A-01 und weist es am Diagramm aus. Falls der Nutzer bestimmte Tage wünscht (z. B. ein kalter Januartag 2026 oder ein heisser Julitag), nennt er sie.

Entscheidungen vom 2026-12-01 (Ticket #7): OQ-03 (Ersatzbau-Teilband) und OQ-04 (KKW-Kostensatz als Bandbreite) sind entschieden und als Setzungen in A-04, A-07 und A-08 dokumentiert; die Fragen entfallen.

## Nicht im Umfang

- Automatische Datenaktualisierung (Seite bleibt eine Momentaufnahme).
- Interaktivität jeder Art (C-003).
- Weitere Sprachen (C-004).
- Bewertung oder Empfehlung eines Szenarios — die Seite vergleicht, sie empfiehlt nicht.
- Investitionssummen je Szenario (Total in Mrd. CHF) und jede Bewertung der Kosten — FR-012 zeigt publizierte Kostengrössen, keine Urteile (Ticket #7).

---

Stand dieses Katalogs: 01.12.2026 (erweitert um Ticket #7: neu FR-011/FR-012 und A-07/A-08; Änderungen an FR-005, FR-007, NFR-004, NFR-006, NFR-007, C-005, A-04; die Nutzerentscheide vom 2026-12-01 zu OQ-03 und OQ-04 sind als Setzungen in A-04, A-07 und A-08 eingearbeitet, die beiden Fragen entfallen). Nächster Schritt: Use-Case-Diagramm und Use-Case-Spezifikationen aus den FR-001 bis FR-012.
