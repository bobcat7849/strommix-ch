# Requirements — Strommix Schweiz: heute vs. 2050

Projekt: Statische Website (GitHub Pages, Deutsch), privat und nicht-kommerziell. Sie zeigt in einfacher Sprache, wie sich der Schweizer Strommix bis 2050 verändern kann: den heutigen Mix aus echten Tagesverlaufsdaten sowie zwei publizierte 2050-Szenarien — mit und ohne neue Kernkraftwerke — jeweils als typischer Sommertag und typischer Wintertag. Grundlage dieses Katalogs: Ticket #1 (bobcat7849/strommix-ch) mit den dort vom Nutzer bestätigten Fakten. Begriffe folgen `docs/glossary.md`.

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

Alle Zahlenwerte auf der Website stammen aus diesen Quellen (C-005); die Diagramm-Achse zeigt Leistung in GW (Stundenwerte), Jahreszahlen in TWh.

## Funktionale Anforderungen

| ID | Titel | User Story | Priorität | Status |
|---|---|---|---|---|
| FR-001 | Einleitung | Als Besucher/in möchte ich auf dem Einstieg in wenigen Sätzen erfahren, was die Seite zeigt, woher die Zahlen stammen und warum der Strommix bis 2050 zur Debatte steht, damit ich die Diagramme einordnen kann. | High | Offen |
| FR-002 | Heute — Referenztage | Als Besucher/in möchte ich den Tagesverlauf eines echten Sommertags und eines echten Wintertags des heutigen Strommix als gestapeltes Flächendiagramm sehen (Stundenwerte der Erzeugungsarten und des Netzverbrauchs), damit ich verstehe, wie die Schweiz heute durch den Tag kommt. | High | Offen |
| FR-003 | 2050 ohne neue Kernkraftwerke | Als Besucher/in möchte ich für das Szenario ohne neue Kernkraftwerke den Szenariotag Sommer und den Szenariotag Winter 2050 als Tagesverlauf sehen, damit ich verstehe, wie eine Stromversorgung ohne Kernkraft-Neubau aussehen kann. | High | Offen |
| FR-004 | 2050 mit neuen Kernkraftwerken | Als Besucher/in möchte ich für das Szenario mit neuen Kernkraftwerken den Szenariotag Sommer und den Szenariotag Winter 2050 als Tagesverlauf sehen, damit ich den Unterschied zum Szenario ohne Neubau erkennen kann. | High | Offen |
| FR-005 | Einheitliche Darstellung | Als Besucher/in möchte ich, dass alle Tagesverläufe dieselben Kategorien in derselben Reihenfolge, dieselben Farben und innerhalb einer Jahreszeit identische Achsenskalierung verwenden, damit ich die Diagramme direkt vergleichen kann. | High | Offen |
| FR-006 | Verbrauch und Nettoimporte sichtbar | Als Besucher/in möchte ich zu jedem Tagesverlauf die Linie des Netzverbrauchs und die Nettoimporte im Diagramm sehen, damit ich erkenne, wann die eigene Produktion den Verbrauch deckt und wann Importe die Lücke füllen. | High | Offen |
| FR-007 | Kurerklärungen | Als Besucher/in möchte ich zu jedem Diagramm zwei bis vier Sätze mit der wichtigsten Aussage in einfacher Sprache, damit ich die Kernaussage ohne Fachwissen verstehe. | High | Offen |
| FR-008 | Quellen am Diagramm | Als Besucher/in möchte ich unter jedem Diagramm Quelle, Link (URL) und Stand der Daten sehen, damit ich die Zahlen selbst prüfen kann. | High | Offen |
| FR-009 | Methodik und Szenario-Vorbehalt | Als Besucher/in möchte ich eine Methodik-Sektion, die erklärt, wie Referenztage und Szenariotage entstanden sind und dass Szenarien Modelle verschiedener Studien mit unterschiedlichen Annahmen sind, damit ich die 2050-Diagramme nicht als Vorhersage lese. | High | Offen |
| FR-010 | Impressum | Als Besucher/in möchte ich ein Impressum mit Betreiber und Kontaktmöglichkeit, damit ich weiss, dass die Seite privat und nicht-kommerziell ist. | Low | Offen |

## Nicht-funktionale Anforderungen

| ID | Titel | Anforderung | Kategorie | Priorität | Status |
|---|---|---|---|---|---|
| NFR-001 | Ladezeit | Largest Contentful Paint der Startseite beträgt höchstens 2,5 s unter Lighthouse-Testbedingungen (mobil, gedrosseltes Netz). | Performance | High | Offen |
| NFR-002 | Übertragungsgrösse | Die erste Auslieferung der Seite (HTML, CSS, JS, Bilder, Schriften) ist insgesamt höchstens 2 MB gross. | Performance | Medium | Offen |
| NFR-003 | Responsive Darstellung | Die Seite ist ab 320 px Breite ohne horizontales Scrollen nutzbar; Diagramme bleiben dabei mindestens 300 px hoch und mit lesbaren Beschriftungen erhalten. | Usability | High | Offen |
| NFR-004 | Barrierefreiheit | WCAG 2.1 AA: Textkontrast mindestens 4,5:1; jedes Diagramm hat eine Textalternative mit seiner Kernaussage; keine Information wird allein über Farbe getragen (Kategorien direkt beschriftet oder zusätzlich durch Muster unterscheidbar). | Usability | High | Offen |
| NFR-005 | Browserunterstützung | Die Seite funktioniert in den letzten zwei Hauptversionen von Chrome, Edge, Firefox und Safari (Desktop und mobil). | Portability | Medium | Offen |
| NFR-006 | Daten-Nachvollziehbarkeit | Zu jedem Diagramm liegt eine Datendatei (z. B. `data/<name>.json` oder `.csv`) im Repository, die im Kopfbereich Quelle-URL und Abrufdatum der Rohdaten nennt. | Maintainability | High | Offen |
| NFR-007 | Verständlichkeit | Jeder Kurerklärungstext (FR-007) ist höchstens 60 Wörter lang und nennt mindestens eine konkrete Zahl aus dem zugehörigen Diagramm. | Usability | Medium | Offen |

## Constraints

| ID | Titel | Constraint | Kategorie | Quelle | Priorität | Status |
|---|---|---|---|---|---|---|
| C-001 | Hosting | Die Seite wird auf GitHub Pages unter https://bobcat7849.github.io/strommix-ch/ veröffentlicht (Projektseite, Basispfad `/strommix-ch/`). | Technical | | High | Offen |
| C-002 | Statisch | Die Website ist vollständig statisch: kein Servercode, keine Datenbank; alle Diagrammdaten stammen aus Datendateien im Repository (siehe NFR-006). | Technical | | High | Offen |
| C-003 | Keine Interaktivität | Keine Slider, Filter oder sonstigen steuernden Elemente; die Diagramme sind statisch. | Business | | High | Offen |
| C-004 | Sprache | Alle Inhalte sind auf Deutsch (Schweizer Hochdeutsch ohne Eszett); keine weiteren Sprachen. | Business | | High | Offen |
| C-005 | Datenbasis | Heute: ausschliesslich echte, gemessene Stundenwerte (Swissgrid Energieübersicht Schweiz; Ausweichoptionen energy-charts.info, energiedashboard.ch). 2050: ausschliesslich Werte aus den publizierten Szenarien der Datenquellen-Sektion (EP2050+, Axpo Energy Reports, ETH/PSI). Keine erfundenen Zahlen. | Business | | High | Offen |
| C-006 | Lizenzen und Quellen | Die Nutzungsbedingungen der Datenanbieter werden eingehalten, und jede Quelle wird auf der Seite genannt und verlinkt (FR-008). | Regulatory | Nutzungsbedingungen Swissgrid / BFE / Fraunhofer ISE / Axpo | High | Offen |
| C-007 | Privat und ohne Tracking | Die Seite ist privat und nicht-kommerziell: keine Werbung, kein Analytics, keine Cookies, keine personenbezogenen Daten (deshalb kein Cookie-Banner). | Business | | High | Offen |
| C-008 | Betriebskosten | Die Betriebskosten betragen CHF 0 (GitHub-Pages-Gratisangebot, keine externen Dienste). | Business | | Medium | Offen |

## Annahmen

- **A-01 Referenztage «heute»:** Zwei feste, reale Kalendertage (je einer pro Jahreszeit), ausgewählt bei der Datenerhebung: ein normaler Wochentag ohne Feiertag, ohne Zeitumstellung und ohne Extremwetterlage; das genaue Datum und die Quelle stehen am Diagramm. Keine automatische Aktualisierung — die Seite bleibt eine Momentaufnahme (C-002, C-003).
- **A-02 Szenariotage 2050:** Typischer Tag je Szenario und Jahreszeit. Bevorzugt direkt aus publizierten Stundenwerten (EP2050+ «Stündliche Werte Stromerzeugung und -verbrauch»; für das Axpo-Szenario prüfen: Szenario-Fachanalyse zur Winterversorgung). Falls keine Stundenwerte verfügbar sind, aus den publizierten Jahres- und Winterwerten herleiten. Die gewählte Herleitung dokumentiert die Methodik-Sektion (FR-009).
- **A-03 Szenarien-Paarung (Standard):** «Ohne neue Kernkraftwerke» = BFE EP2050+ ZERO Basis (offiziell, Netto-Null); «mit neuen Kernkraftwerken» = Axpo Energy Reports «Koexistenz»; das ETH/PSI-White Paper dient als neutrale Einordnung der Bandbreiten. Die Seite weist aus, dass die Szenarien aus verschiedenen Studien mit unterschiedlichen Annahmen (u. a. Strombedarf) stammen (FR-009). Alternative Paarung: siehe offene Frage OQ-01.
- **A-04 Kernkraft als eine Kategorie:** Im «mit»-Szenario werden die verlängerten bestehenden und die neuen Blöcke zusammen als eine Kategorie «Kernkraft» gezeigt; die Zusammensetzung erklärt der Kurerklärungstext. Nutzerentscheid vom 2026-12-01: der Koexistenz-Wintertag zeigt 18 TWh Kernkraft (9 TWh Laufzeitverlängerung gemäss Axpo-Folie 42, Beznau scheidet ab 2033 aus, plus 9 TWh Neubau gemäss Folie 39) — bewusst abweichend vom publizierten Axpo-Balken «Bestand 0»; Änderbarkeit bleibt möglich.
- **A-05 Seitenaufbau:** Eine Einzelseite mit fester Abschnittsfolge: Einleitung, Heute (Sommer/Winter), 2050 ohne neue Kernkraftwerke, 2050 mit neuen Kernkraftwerken, Methodik und Quellen, Impressum.
- **A-06 Erwartungswerte Photovoltaik:** Die heutigen PV-Stundenwerte sind Erwartungswerte (Modellschätzung für dezentrale Anlagen); der Hinweis steht am jeweiligen Diagramm.

## Offene Fragen

Beide Fragen blockieren nicht — es gilt die dokumentierte Annahme, bis der Nutzer anders entscheidet.

- **OQ-01 Szenarien-Paarung:** Standard ist A-03 (BFE ZERO Basis + Axpo «Koexistenz», mit klarem Quellenhinweis auf die unterschiedlichen Studienrahmen). Alternative: beide Szenarien aus den Axpo Energy Reports (Szenario 1 «Erneuerbare + Gas» vs. Szenario 2 «Koexistenz») — dann stammt der Vergleich aus einer Studie mit einheitlichen Annahmen, aber beide Diagramme aus einer Industriestudie. Entscheidung des Nutzers, wenn die Herkunft wichtiger ist als die Modellkonsistenz oder umgekehrt.
- **OQ-02 Konkrete Referenztage:** Datum von Sommertag und Wintertag für «heute» wählt die Umsetzung nach A-01 und weist es am Diagramm aus. Falls der Nutzer bestimmte Tage wünscht (z. B. ein kalter Januartag 2026 oder ein heisser Julitag), nennt er sie.

## Nicht im Umfang

- Automatische Datenaktualisierung (Seite bleibt eine Momentaufnahme).
- Interaktivität jeder Art (C-003).
- Weitere Sprachen (C-004).
- Bewertung oder Empfehlung eines Szenarios — die Seite vergleicht, sie empfiehlt nicht.

---

Stand dieses Katalogs: 30.11.2026. Nächster Schritt: Use-Case-Diagramm und Use-Case-Spezifikationen aus den FR-001 bis FR-010.
