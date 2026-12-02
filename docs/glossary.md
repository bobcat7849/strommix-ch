# Glossary

Begriffe der Website «Strommix Schweiz: heute vs. 2050». Anforderungen, Use Cases und Texte benutzen ausschliesslich diese Namen.

| Term | Definition | Avoid |
|---|---|---|
| Besucher/in | Person, die die Seite liest; Laie ohne Energie-Fachwissen. Zielgruppe sind Privatpersonen. | |
| Strommix | Zusammensetzung der in der Schweiz produzierten elektrischen Energie nach Erzeugungsart, zu einem Zeitpunkt oder über einen Zeitraum. | Energiemix |
| Tagesverlauf | Stundenwerte eines Tags von 0 bis 24 Uhr (MEZ/MESZ); im Diagramm als gestapelte Produktion mit Netzverbrauchslinie. | |
| Referenztag | Der konkrete reale Kalendertag, der «heute» zeigt — je einer für Sommer und Winter; Datum und Quelle stehen am Diagramm. | |
| Szenariotag | Der typische (modellierte) Sommer- oder Wintertag eines 2050-Szenarios; die Herleitung steht in der Methodik-Sektion. | |
| Kernkraft | Strom aus Kernkraftwerken; heute aus Beznau, Gösgen und Leibstadt. Im Diagramm eine Kategorie. | |
| Neue Kernkraftwerke | Kernkraftwerksblöcke, deren Bau erst nach dem Stromgesetz 2024 möglich wird; abgegrenzt von der Laufzeitverlängerung der bestehenden Werke. | |
| Laufwasserkraft | Strom aus flussabhängigen Wasserkraftwerken ohne grosses Speicherbecken; die Produktion folgt dem Abfluss (Schneeschmelze, Niederschlag). | |
| Speicherwasserkraft | Strom aus Wasserkraftwerken mit Stauseen; die Produktion richtet sich nach Bedarf und Wasserreserve. | |
| Pumpspeicherkraftwerk | Kraftwerk, das Wasser in höhere Speicher pumpt (Stromverbrauch) und bei Bedarf wieder turbiniert (Stromproduktion); beides erscheint im Tagesverlauf. | |
| Photovoltaik | Strom aus Solarzellen; heute grösstenteils dezentral im Verteilnetz, weshalb die Stundenwerte Erwartungswerte sind. | Solarstrom |
| Windkraft | Strom aus Windkraftanlagen; produziert in der Schweiz einen grossen Teil der Jahresmenge im Winter. | Windenergie |
| Biomasse | Strom aus organischen Stoffen wie Holz, Biogas und Hofdünger; je nach Quelle einschliesslich Kehricht (siehe KVA). | |
| KVA | Kehrichtverbrennungsanlage: verbrennt Abfälle und erzeugt dabei Strom (Wärme-Kraft-Kopplung); heute der grösste Teil der thermischen Produktion. | Müllheizkraftwerk |
| Gaskraftwerk | Thermisches Kraftwerk auf Gasbasis; in den 2050-Szenarien flexible Ergänzung, vor allem im Winter. | |
| Thermisch | Aggregierte Diagrammkategorie für Strom aus thermischen Kraftwerken: heute die übrige thermische Erzeugung von energy-charts, vor allem Kehrichtverbrennung und Gaskraftwerke; in den 2050-Szenarien Biomasse, Sonstige und neue Gaskraftwerke (docs/design.md). | |
| Netzverbrauch | Die von Swissgrid ausgewiesene verbrauchte Energie: Endverbrauch plus Pumpstrom plus Kraftwerkseigenbedarf plus Netzverluste. Grösse der «heute»-Diagramme. | |
| Endverbrauch | Strom, den die Endverbraucher beziehen, ohne Pumpstrom, Eigenbedarf und Netzverluste; Grösse der BFE-Statistik. | |
| Nettoimport | Importe minus Exporte über die Landesgrenze; im Winter typischerweise positiv (Importüberschuss). | |
| Eigenproduktion | Summe der Tagessummen aller sechs Erzeugungskategorien eines Tagesverlaufs in GWh/Tag; der Teil des Verbrauchs, der nicht über Importe gedeckt werden muss. | |
| Winterstrom | Stromversorgung im Winterhalbjahr (Oktober bis März): tiefe Produktion aus Photovoltaik und Laufwasserkraft bei hohem Verbrauch — das Kernproblem der Schweizer Versorgung. | |
| Szenario | In sich konsistenter modellierter Zukunftspfad aus einer publizierten Studie; beschreibt ein mögliches Jahr 2050, keine Vorhersage des effektiven Verlaufs. | |
| ZERO Basis | Netto-Null-Szenario der BFE-Energieperspektiven 2050+ ohne neue Kernkraftwerke; Grundlage der Diagramme «2050 ohne neue Kernkraftwerke». | |
| Koexistenz | Szenario 2 der Axpo Energy Reports: zwei neue Kernkraftwerksblöcke neben Wasserkraft, stark ausgebauter Photovoltaik, mehr Windkraft und Gas; Grundlage der Diagramme «2050 mit neuen Kernkraftwerken». | |
| Erwartungswerte | Modellierte Schätzwerte für nicht direkt gemessene dezentrale Produktion, insbesondere Photovoltaik. | |
| Gestapeltes Flächendiagramm | Diagramm, in dem die Erzeugungsarten als Flächen übereinander aufgetragen werden; die oberste Kante entspricht der Gesamtproduktion. | |
| Leistung | Momentaner Erzeugungs- oder Verbrauchswert in Gigawatt (GW); Tagesverläufe zeigen Stundenwerte als Leistung. | |
| Energiemenge | Über die Zeit summierter Strom in Gigawattstunden (GWh) oder Terawattstunden (TWh); 1 TWh entspricht 1000 GWh. | |
| Spitze | Höchster Stundenwert einer Reihe im Tagesverlauf, in GW (Leistung); zum Beispiel die Netzverbrauch-Spitze. | Maximalwert, Peak |
| Tagessumme | Energiemenge eines Tagesverlaufs: Summe der 24 Stundenwerte in GWh/Tag; 1 GW über eine Stunde ist 1 GWh. | Tagesmenge |
| Netto-Null | Schweizer Klimaziel für 2050: keine Netto-Treibhausgasemissionen mehr; Zielrahmen des Szenarios ZERO Basis. | |
| Stromgesetz 2024 | Revidiertes Stromgesetz, am 9. Juni 2024 angenommen: hebt das Neubauverbot für Kernkraftwerke auf, setzt Ausbauziele für neue Erneuerbare (rund 45 TWh bis 2050) und ein Ziel für Winter-Nettoimporte (höchstens 5 TWh). | |
| Anlagenpark | Gesamtheit der installierten Produktionsanlagen einer Kategorie; Massgrösse ist die installierte Leistung. «Anlagenpark 2024» ist der Bestand am Ende 2024. | Fleet |
| Bestand | Anlagen einer Kategorie, die Ende 2024 bereits stehen; in den 2050-Diagrammen als unteres Teilband je Kategorie gezeigt. Verlängerte Kernkraftwerke zählen zum Bestand (Laufzeitverlängerung). | Altbestand, Zubau |
| Neubau | Anlagen, die nach 2024 zusätzlich zum Bestand gebaut werden; der Teil ihrer Leistung, der ausscheidende Bestandsanlagen ersetzt, heisst Ersatzbau. | Zubau |
| Ersatzbau | Neubau-Leistung, die stillgelegte Bestandsanlagen ersetzt — konkret die Beznau-Kompensation (rund 3 TWh Winter, rund 0,69 GW) als Teil der Leistung der zwei AP1000-Blöcke; als mittleres Teilband der Kategorie Kernkraft gezeigt. | Ersatzkraftwerke ohne bestimmte Technologie |
| Laufzeitverlängerung (LZB) | Weiterbetrieb der bestehenden Kernkraftwerke über die bisher geplante Laufzeit hinaus (Gösgen und Leibstadt bis 80 Jahre); Bestandsanlage. | |
| Investitionskostensatz | Publizierte Baukosten je installiertem Kilowatt (CHF/kW), ohne Betriebs- und Kapitalkosten, aus einer Quelle der Datenquellen-Sektion. | |
