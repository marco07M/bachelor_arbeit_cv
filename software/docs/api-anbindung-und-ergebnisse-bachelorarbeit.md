# API-Anbindung und Ergebnisse für die Bachelorarbeit

Dokumentationsstand: **7. Dezember 2026**. Ausgewerteter Versuch: **12. November 2026**.

Diese Zusammenfassung beschreibt die implementierte API-Anbindung, den Ablauf der
Dokumentverarbeitung und die anhand gespeicherter Referenzdaten nachgewiesenen
Ergebnisse. Sie dient als Grundlage für die weitere Ausarbeitung der Bachelorarbeit,
auch durch ChatGPT. Implementierung, tatsächlich verwendete Konfiguration,
technische Funktionsprüfung und gemessene Extraktionsqualität werden unterschieden.

Die API-Anbindung wurde in einem gespeicherten Versuch zur Verarbeitung von
**zehn Teilnehmerlisten mit insgesamt 20 Seiten** eingesetzt. Alle 20 Seiten
lieferten formal gültige Antworten. Die wissenschaftliche Auswertung erreicht
einen **Levenshtein-Feld-F1 von 81,82 %**. Vollständig korrekt waren jedoch nur
**53 von 155 referenzierten Personendatensätzen**. Diese Kennzahlen beschreiben
unterschiedliche Eigenschaften des Systems und dürfen nicht gleichgesetzt werden.

**Ziel und Einordnung der API-Anbindung.** Das Projekt extrahiert strukturierte
Teilnehmerdaten aus PDF-Listen, die gedruckte, handschriftliche oder gemischte
Einträge enthalten können. Neben den lokal ausgeführten Verfahren wurde ein
API-Zugang geschaffen, damit die Modellverarbeitung auf dem Firmen-PC ohne lokal
installierte LLM- oder VLM-Gewichte möglich ist.

Der Firmen-PC übernimmt weiterhin die PDF-Aufbereitung, Ergebnisprüfung,
Speicherung und Auswertung. Die eigentliche Modellinferenz erfolgt beim
konfigurierten Dienst über das BMW-Gateway GATE. Die Originaldateien bleiben lokal
gespeichert; ihre Seitenbilder beziehungsweise bei der optionalen OCR-Variante die
OCR-Texte werden für die Inferenz übertragen. Die Excel-Referenz wird ausschließlich
lokal zur späteren Bewertung verwendet.

Der API-Einstieg liegt als separates Python-Projekt unter
`software/api_firmen_pc/`, mit eigener virtueller Umgebung und Lockdatei. Er bindet
die gemeinsamen Funktionen aus dem übergeordneten Projekt ein. Dadurch verwenden
lokale Verfahren und API-Verarbeitung weitgehend dieselben Datenstrukturen,
Nachverarbeitungsschritte, Exporte und Bewertungsregeln.

Quelle: [API-Projektbeschreibung](../api_firmen_pc/README.md).

**Verbindung und Authentifizierung.** GATE wird über eine REST-Schnittstelle mit
einem OpenAI-kompatiblen Chat-Completions-Format angesprochen. „OpenAI-kompatibel“
bezeichnet hier das Nachrichten- und Antwortformat; das tatsächlich verwendete
Modell wird separat ausgewählt.

Die Anmeldung erfolgt in zwei Schritten:

1. Das Programm fordert über OAuth 2.0 mit dem Verfahren `client_credentials` ein
   Zugriffstoken an. In der BMW-Konfiguration werden Client-ID und Client-Secret
   hierfür per HTTP Basic Authentication an den Token-Endpunkt gesendet.
2. Die anschließende Modellanfrage enthält das Zugriffstoken als
   `Authorization: Bearer …` und zusätzlich den separaten Gateway-Schlüssel im
   Header `x-apikey`.

Ein vorhandenes Token wird bis kurz vor seinem Ablauf wiederverwendet. Im
untersuchten Lauf genügte **eine Tokenanfrage für 20 Modellanfragen**.

Zugangsdaten werden aus der Prozessumgebung gelesen. Der Starthelfer kann sie
verdeckt abfragen; eine `.env` wird nicht automatisch gesucht. Die Verbindung
verwendet HTTPS und Zertifikatsprüfung, gegebenenfalls mit dem Firmen-CA-Bundle.
Weiterleitungen werden blockiert, damit Zugangsdaten nicht an einen anderen
Endpunkt weitergereicht werden. Erkannte Geheimnisse werden aus ausgegebenen
Fehlermeldungen und Modelltexten entfernt.

Der Client ist im Projekt selbst implementiert und verwendet die
Python-Standardbibliothek für die HTTP-Kommunikation. Ein OpenAI-SDK ist für
diesen regulären Ablauf nicht erforderlich.

Quellen: [Verbindungs- und Modelladapter](../api_firmen_pc/src/participant_api/models.py),
[API-Konfiguration](../api_firmen_pc/src/participant_api/config.py).

**Ablauf der Dokumentverarbeitung.** Der tatsächlich ausgewertete Versuch nutzte
ausschließlich die direkte Bildauswertung durch ein Vision-Language-Modell,
kurz VLM:

1. **PDFs einlesen und Seiten rendern:** Die ausgewählten PDFs werden lokal
   gefunden und mit 220 dpi in Seitenbilder umgewandelt. Dateiprüfsummen und
   Seiteninformationen werden in einem Manifest gespeichert.
2. **Bild für die Übertragung vorbereiten:** Das API-Backend begrenzt das
   Seitenbild unter Beibehaltung des Seitenverhältnisses auf höchstens
   1.048.576 Pixel. Anschließend wird es als PNG codiert und als Base64-Bild in
   die Modellanfrage eingebettet.
3. **Extraktionsauftrag senden:** Die Anfrage enthält einen Systemprompt mit den
   Extraktionsregeln, einen kurzen Seitenauftrag und das Seitenbild. Die
   Antwortlänge ist auf höchstens 8.192 Ausgabetokens begrenzt.
4. **Antwort prüfen und Felder zuordnen:** Das Programm liest die JSON-Antwort
   ein, prüft das Datenschema und ordnet die beobachteten Tabellenzellen den
   Zielfeldern zu.
5. **Ergebnisse lokal exportieren und bewerten:** Teilnehmerdaten, Rohantworten,
   Diagnosen, Laufzeiten und Berichte werden gespeichert. Danach erfolgt der
   Vergleich mit der lokalen Excel-Referenz.

Der API-Adapter fordert standardmäßig das Antwortformat `json_object` an. Das
konkrete Extraktionsschema ist Bestandteil des Systemprompts; die Anwendung
validiert die zurückgegebenen Daten lokal. Zusätzlich ist ein API-seitiges
`json_schema`-Antwortformat konfigurierbar. Aus einem gültigen JSON-Format allein
folgt keine inhaltlich korrekte Extraktion.

Im gespeicherten API-Lauf war die automatische OCR-basierte Seitenausrichtung
deaktiviert. Es wurden **keine OCR-Inferenzaufrufe** ausgeführt. Die direkte
Bildauswertung dieses Versuchs benötigte somit weder Tesseract noch ein lokales
generatives Modell.

Zusätzlich ist eine Variante implementiert, bei der zunächst lokale Tesseract-OCR
läuft und der erkannte Text anschließend an ein API-Textmodell übergeben wird.
Dafür wird ein eigener Textmodellname konfiguriert. **Die nachfolgend genannten
Qualitätswerte stammen ausschließlich aus dem direkten API-VLM-Lauf.**

Quellen: [API-Projektbeschreibung](../api_firmen_pc/README.md),
[VLM-Profil](../api_firmen_pc/configs/api-bmw.yaml),
[optionales OCR-Profil](../api_firmen_pc/configs/api-ocr.yaml).

**Was das Modell extrahieren soll.** Bewertet werden vier Teilnehmerfelder:

| Internes Feld | Bedeutung | Referenzspalte |
|---|---|---|
| `first_name` | Vorname beziehungsweise vollständige Vornamensgruppe | `First Name` |
| `last_name` | Nachname beziehungsweise vollständige Nachnamensgruppe | `Last Name` |
| `personnel_number` | Persönliche Kennung, etwa Benutzer-ID oder Personalnummer | `User ID` |
| `department` | Organisation, Abteilung oder Kurzzeichen | `Organization` |

Die Kurskennung `Class ID` dient zur Zuordnung der PDF zur richtigen
Referenzgruppe. Sie zählt nicht als fünftes extrahiertes Teilnehmerfeld.

Der Prompt verlangt, nur sichtbare Dokumentinformationen zu verwenden. Fehlende
Werte sollen weder ergänzt noch aus anderen Personenzeilen übernommen werden.
Lesbare Werte werden als Zeichenfolge ausgegeben, sichtbar leere Zellen als `""`
und fehlende, unleserliche oder mehrdeutige Informationen als `null`.

Weitere Vorgaben betreffen vollständige mehrteilige Namen, den Ausschluss von
Kursmetadaten und Leerzeilen sowie ausdrücklich als Kursleiter oder Trainer
gekennzeichnete Personen. Die Entscheidung über die Namensreihenfolge gehört zur
regulären Seitenantwort und benötigt keinen zusätzlichen API-Aufruf.

Alle 20 Antworten des untersuchten Laufs verwenden die gespeicherte Promptversion
`participant-json-v26-roster-header-scope` und denselben Systemprompt-Hash. Das
belegt einen einheitlichen Promptstand innerhalb dieses Versuchs. Eine
experimentell nachgewiesene Überlegenheit dieser Promptfassung folgt daraus nicht.

Quelle: [Extraktionsprompts](../verarbeitung/src/participant_bench/extraction_prompts.py).

**Wie Tabellenzellen in Teilnehmerfelder überführt werden.** Die Verarbeitung
übernimmt die Modellantwort nicht einfach ungeprüft als fertigen Datensatz. Das
VLM soll die sichtbaren Spaltenüberschriften in ihrer physischen Reihenfolge und
für jede Person eine entsprechend angeordnete Zellenliste ausgeben.

Die Anwendung ordnet beispielsweise eine Zelle unter „Benutzer“ der persönlichen
Kennung und eine Zelle unter „Organisation“ dem Organisationsfeld zu. Leere Zellen
müssen ihren Platz behalten. Dadurch soll verhindert werden, dass ein
Organisationswert bei leerer Benutzer-ID in die ID-Spalte rutscht.

Fehlt eine eindeutige Überschrift oder passt die Anzahl der Zellen nicht zu den
Spalten, bleibt die Zuordnung unsicher. Für Folgeseiten kann Spaltenkontext
derselben PDF übernommen werden, sofern die Struktur und gemessene Geometrie
kompatibel sind. Dabei werden Überschriften und Spaltenrollen weitergegeben,
keine Werte früherer Teilnehmer.

Die resultierenden Kennzahlen beschreiben deshalb die **gesamte Verarbeitung aus
Modellantwort und nachgelagerter Zuordnung**. Ein fehlendes Ergebnisfeld kann
sowohl mit dem Modelllesen als auch mit einer gesperrten oder unzureichend belegten
Spaltenzuordnung zusammenhängen.

Quellen: [Zuordnung der VLM-Zellen](../verarbeitung/src/participant_bench/vlm_cells.py),
[dokumentbezogener Spaltenkontext](document-columns.md).

**Welcher Versuch tatsächlich ausgewertet wurde.** Der maßgebliche archivierte
Lauf wurde am **12. November 2026** ausgeführt:

| Merkmal | Gespeicherter Stand |
|---|---|
| Extraktionslauf | `20261112T083033Z-ef379ba3` |
| Referenzvergleich | `20261112T083621Z-ba57e8ba` |
| Eingaben | 10 unterschiedliche PDFs, jeweils 2 Seiten |
| Verfahren | Direktes API-VLM |
| Angeforderte Modellkennung | `gemini-4-argon` |
| Vom Dienst gemeldete Modellkennung | `google/gemini-4-argon` |
| Referenzpersonen im bewerteten Umfang | 155 |
| Bewertbare Referenzfelder | 620, also 4 je Person |
| Ausgegebene Personendatensätze | 162 |

Die Modellbezeichnungen sind die im Lauf gespeicherten GATE-Kennungen. Ein
unabhängig verifizierter, unveränderlicher Gewichts- oder Modellversionsstand ist
damit nicht dokumentiert.

Die Referenzdatei enthielt insgesamt 170 Personen aus elf Kursen. Bewertet wurden
nur die zehn Kurse mit Eingabe-PDFs. Die übrigen 15 Referenzpersonen blieben
außerhalb des Bewertungsumfangs.

Quellen:
[Bewertungsumfang und Kennzahlen](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/metrics.json),
[Modellidentität und Aufrufzähler](../api_firmen_pc/runs/20261112T083033Z-ef379ba3/vlm/resources.json).

**Technische Ergebnisse und Laufzeit.** Der gespeicherte Lauf zeigt eine
funktionierende Ende-zu-Ende-Verarbeitung:

| Kennzahl | Ergebnis |
|---|---:|
| Verarbeitete Seiten | 20 von 20 |
| Formal gültige Antworten | 20 von 20 |
| Fehlgeschlagene Seiten | 0 |
| Modellanfragen | 20 |
| OAuth-Tokenanfragen | 1 |
| Wiederholungen | 0 |
| Antworten am Ausgabetokenlimit | 0 |
| Vom Dienst gemeldete Eingabetokens, summiert | 73.290 |
| Vom Dienst gemeldete Ausgabetokens, summiert | 19.670 |
| Gesamtlaufzeit einschließlich Vorbereitung | 348,34 s, etwa 5 min 48 s |
| Methodenlaufzeit | 336,92 s |
| Median der erfassten Seitenverarbeitungszeit | 15,19 s |

Neun Seiten hatten den Status `success`, elf den Status `partial`. `partial`
bedeutet hier, dass trotz gültiger Antwort Felder unbekannt oder prüfpflichtig
blieben. Die technische Erfolgsquote von 100 % ist deshalb von der inhaltlichen
Qualität zu unterscheiden.

Die Zeiten sind beobachtete Messwerte dieses Laufs. Sie enthalten unter anderem
Netzwerk- und Dienstlatenzen und bilden keinen kontrollierten allgemeinen
Geschwindigkeitsbenchmark. Die entfernte GPU-Hardware und deren Speicherverbrauch
wurden nicht gemessen.

Quellen:
[Laufzusammenfassung](../api_firmen_pc/runs/20261112T083033Z-ef379ba3/summary.json),
[Gesamtlaufzeit](../api_firmen_pc/runs/20261112T083033Z-ef379ba3/run_timing.json),
[wissenschaftliche Analyse](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/scientific/analysis.json).
Die Tokenzahlen stammen aus den gespeicherten Antwortmetadaten unter
`software/api_firmen_pc/runs/20261112T083033Z-ef379ba3/vlm/attempts/`.

**Wie die Qualitätsbewertung funktioniert.** Die Excel-Referenz wird vor der
Inferenz eingefroren und anschließend lokal ausgewertet. Das Modell erhält sie
nicht.

Zunächst wird jede PDF anhand ihrer Kurskennung der passenden Referenzgruppe
zugeordnet. Innerhalb dieses Kurses werden Vorhersagen und Referenzpersonen global
eins zu eins gepaart. Jede Vorhersage und jede Referenzperson darf höchstens einmal
Punkte erhalten.

Der verwendete Modus `best_fit` maximiert zunächst die Anzahl lesbarer Paarungen
und danach die Summe der Feldähnlichkeiten. Auch schwache Paarungen können erhalten
bleiben und werden zur Prüfung markiert. **Eine Best-Fit-Paarung bestätigt daher
keine Personenidentität.**

Für ähnliche Schreibweisen vergibt die Bewertung Teilpunkte anhand der
normalisierten Levenshtein-Ähnlichkeit:

$$
s = 1 - \frac{d_{\mathrm{Lev}}(r,p)}{\max(|r|,|p|)}
$$

Hierbei sind `r` und `p` die normalisierten Referenz- und Vorhersagezeichenfolgen.
Die Levenshtein-Distanz zählt die zur Umwandlung erforderlichen Einfügungen,
Löschungen und Ersetzungen. Der weiche Feld-F1 ergibt sich aus:

$$
F1_{\mathrm{weich}} = \frac{2 \cdot \sum s}{R + P}
$$

Dabei bezeichnet `R` die Anzahl bewertbarer Referenzfelder und `P` die Anzahl
bewertbarer ausgegebener Felder. Fehlende Felder erhalten keine Punkte;
zusätzliche Ausgaben erhöhen den Nenner. Im ausgewerteten Versuch gilt `R = 620`
und `P = 480`.

Der exakte Feld-F1 verwendet anstelle der Ähnlichkeitssumme die Anzahl exakter
Feldtreffer. Exakte Precision ist der Anteil exakter Treffer an `P`, exakter
Recall deren Anteil an `R`.

Vor dem Vergleich werden unter anderem Groß-/Kleinschreibung und Leerraum
normalisiert. Bei rein numerischen Benutzer-IDs werden in diesem Versuch außerdem
führende Nullen ignoriert. Diese Normalisierung verändert die gespeicherten
Originalwerte nicht.

Quellen:
[implementierte Bewertungsdefinitionen](../verarbeitung/src/participant_bench/roster_benchmark/evaluation.py),
[Kennzahlenberechnung](../verarbeitung/src/participant_bench/roster_benchmark/metrics.py),
[ID-Normalisierung](../verarbeitung/src/participant_bench/identifiers.py).

**Die beiden vorhandenen Ergebnisansichten.** Die Berichte enthalten zwei besonders
relevante Sichtweisen. Die wissenschaftliche Hauptansicht `original_roles` erhält
die ausgegebenen Vor- und Nachnamensrollen. Die Standardbewertung erlaubt zusätzlich,
Vor- und Nachnamen für den Referenzvergleich zu vertauschen, wenn dadurch eine
bessere Übereinstimmung entsteht.

| Kennzahl | Wissenschaftliche Hauptansicht: Originalrollen | Standard mit Namens-Swap |
|---|---:|---:|
| Exakte Felder nach Normalisierung | 425 | 427 |
| Exakter Feld-Recall | 68,55 % | 68,87 % |
| Exakte Feld-Precision | 88,54 % | 88,96 % |
| Exakter Feld-F1 | 77,27 % | 77,64 % |
| Levenshtein-Feld-F1 | **81,82 %** | **82,17 %** |
| Falsch befüllte Referenzfelder | 35 | 33 |
| Fehlende Referenzfelder | 160 | 160 |
| Zusätzliche Felder gegenüber der Referenz | 20 | 20 |

Für die Bachelorarbeit bietet sich die Originalrollenansicht als Hauptdarstellung
an, weil sie Fehler in der Vor-/Nachnamenszuordnung sichtbar lässt. Die Swap-Ansicht
kann ergänzend als tolerantere Referenzübereinstimmung berichtet werden. Die
Differenz entsteht durch die Bewertungsregel; es handelt sich um dieselben
Extraktionsergebnisse. Auch die Originalrollenansicht verwendet weiterhin eine
referenzgestützte Personenpaarung.

Die konservative Vergleichsbewertung mit Namens-Swap erreicht ergänzend 81,11 %
weichen Feld-F1. Sie verwendet strengere Paarungsbedingungen als `best_fit`.

Quellen:
[wissenschaftliche Analyse mit allen Bewertungsansichten](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/scientific/analysis.json),
[Standardübersicht](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/summary.csv).

**Ergebnisse je Feld.** In der wissenschaftlichen Originalrollenansicht ergibt
sich:

| Feld | Referenzfelder | Exakt nach Normalisierung | Falsch | Fehlend | Exakter Recall |
|---|---:|---:|---:|---:|---:|
| Vorname | 155 | 152 | 3 | 0 | 98,06 % |
| Nachname | 155 | 145 | 10 | 0 | 93,55 % |
| Benutzer-ID / Personalnummer | 155 | 73 | 2 | 80 | 47,10 % |
| Organisation / Kurzzeichen | 155 | 55 | 20 | 80 | 35,48 % |
| **Gesamt** | **620** | **425** | **35** | **160** | **68,55 %** |

Zusätzlich entstehen sieben ausgegebene Vornamen, sieben Nachnamen, drei IDs und
drei Organisationswerte außerhalb der zugeordneten Referenzpersonen, insgesamt
also zwanzig zusätzliche Felder. Die Namen stimmen deutlich häufiger exakt mit
der Referenz überein als ID und Organisation.

Bei den IDs ist die Normalisierung besonders relevant: **Nur drei ID-Werte stimmen
bereits ohne Normalisierung exakt mit der Referenzzeichenfolge überein; nach der
aktivierten Normalisierung sind es 73.** Die Quote von 47,10 % darf deshalb nicht
als Nachweis vollständig zeichengetreu übertragener Personalnummern dargestellt
werden. Insgesamt sind in der Originalrollenansicht 353 von 620 Feldern bereits
ohne Normalisierung exakt gleich, entsprechend 56,94 %.

Quelle: [wissenschaftliche Feldmetriken, Modus `original_roles`](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/scientific/analysis.json).

**Ergebnisse auf Personenebene.** Die Teilnehmerkennzahlen zeigen, wie stark sich
Feldähnlichkeit und vollständige Datensatzqualität unterscheiden:

| Kennzahl | Ergebnis |
|---|---:|
| Referenzpersonen | 155 |
| Ausgegebene Datensätze | 162 |
| Best-Fit-Paarungen | 155 |
| Ungepaarte Referenzpersonen im Best-Fit-Modus | 0 |
| Zusätzliche ausgegebene Personen | 7 |
| Vollständig korrekte Vierfelddatensätze nach Normalisierung | **53 von 155 = 34,19 %** |
| Strenger Teilnehmer-Recall nach der Framework-Definition | 73 von 155 = 47,10 % |
| Paarungen mit geringer Ähnlichkeit | 81 |
| Prüfpflichtige Ausgabezeilen | 109 |

Die Aussage „Alle 155 Personen wurden erkannt“ wäre zu weitgehend. Belegt ist,
dass das Best-Fit-Verfahren für alle Referenzpersonen eine Paarung bilden konnte.
Die strengere Teilnehmermetrik fällt wesentlich niedriger aus und bleibt ebenfalls
eine referenzgestützte Operationalisierung. Vollständige Korrektheit bezieht sich
hier auf die vier Textfelder nach den dokumentierten Normalisierungsregeln;
Unterschriften gehen nicht in diese Quote ein.

Quellen:
[Teilnehmerkennzahlen](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/metrics.json),
[wissenschaftliche Teilnehmerkennzahlen](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/scientific/analysis.json).

**Welche Probleme bei den fehlenden Feldern sichtbar werden.** Die gespeicherten
Ausgaben zeigen einen deutlichen Unterschied zwischen ersten und zweiten Seiten:

- Auf den ersten Seiten wurden 88 Personen ausgegeben; bei jeweils 78 waren ID
  und Organisation mit einem Wert befüllt.
- Auf den zweiten Seiten wurden 74 Personen ausgegeben; bei sämtlichen 74 blieben
  ID und Organisation unbekannt.
- Die archivierte Fehleranalyse ordnet die 160 fehlenden Referenzfelder der Stufe
  `column_mapping` zu.
- Die Antwortdiagnosen enthalten insgesamt 168 Warnungen zu fehlenden oder
  mehrdeutigen Spaltenüberschriften.

Das spricht dafür, dass die Zuordnung der Spalten auf Folgeseiten einen
wesentlichen Engpass der Gesamtverarbeitung darstellt. **Es beweist jedoch nicht,
dass alle fehlenden Referenzwerte im PDF vorhanden und lesbar waren.** Die
Kursreferenz kann Informationen enthalten, die auf dem konkreten Formular fehlen.
Für eine vollständige Ursachenklärung wäre eine unabhängige Annotation der
sichtbaren PDF-Felder erforderlich.

Die 168 unbekannten ID-/Organisationsfelder in den Ausgaben und die 160 fehlenden
Referenzfelder haben unterschiedliche Bezugsgrößen: Die Ausgaben enthalten auch
zusätzliche Personen. Die beiden Zahlen dürfen daher nicht gleichgesetzt werden.

Auch die sieben zusätzlichen Personen beziehungsweise zwanzig zusätzlichen Felder
sind zunächst Abweichungen gegenüber der Referenz. Daraus allein folgt nicht,
dass das Modell diese Inhalte erfunden hat.

Quellen:
[gespeicherter Fehlerbericht](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/extraction_errors.html),
[gespeicherte Seitenergebnisse](../api_firmen_pc/runs/20261112T083033Z-ef379ba3/vlm/extractions.jsonl).

**Unterschriften und tatsächlich verwendete Konfiguration.** Die
API-Verarbeitung unterstützt grundsätzlich auch Aussagen zur sichtbaren
Unterschriftenpräsenz. Eine solche Aussage bestätigt weder die Echtheit einer
Unterschrift noch die Identität oder tatsächliche Anwesenheit einer Person.

Im ausgewerteten Benchmark waren zusätzliche VLM-Signaturdetailprüfungen
deaktiviert. Das gespeicherte Laufprofil nennt `opencv` als gemeinsamen
Signaturbackend. Die heutige API-Vorlage sieht dagegen ein VLM-Signaturbackend vor.
Für die Beschreibung des Versuchs ist die gespeicherte Laufkonfiguration
maßgeblich. Eine Unterschriften-Ground-Truth lag nicht vor; die berichteten
Qualitätswerte beziehen sich ausschließlich auf die vier Textfelder.

Auch aus übernommenen Konfigurationsfeldern wie einer Temperaturangabe oder einem
Seed folgt keine zugesicherte deterministische API-Ausgabe. Der API-Adapter sendet
standardmäßig keinen Temperaturparameter und keinen Seed an den Dienst.

Quellen:
[gespeicherte Extraktionskonfiguration](../api_firmen_pc/runs/20261112T083033Z-ef379ba3/config.yaml),
[gespeicherte Vergleichskonfiguration](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/config.json),
[aktuelle API-Vorlage](../api_firmen_pc/configs/api-bmw.yaml).

**Kosten und wissenschaftliche Grenzen.** Eurokosten wurden nicht nachgewiesen.
Tokenzahlen und Laufzeiten sind vorhanden, aber keine belastbaren Abrechnungsdaten
oder vollständig hinterlegten Kostensätze. Eine wirtschaftliche Einsparung lässt
sich daraus noch nicht berechnen.

Die zehn Dokumente wurden bereits im Projekt zur Entwicklung beziehungsweise
Fehleranalyse verwendet. Der Versuch ist daher als deskriptive Entwicklungs- oder
Pilotauswertung einzuordnen. Die wissenschaftlichen Metadaten markieren die
Studienphase als unbekannt und erlauben keine belastbaren Konfidenzintervalle.
Eine allgemeine Modellüberlegenheit, eine getrennte Handschriftgenauigkeit oder
eine unabhängige Finaltestleistung sind damit nicht belegt.

Ein belastbarer Vergleich mit lokalen Modellen erfordert unter anderem dieselben
PDF-Inhalte und Eingabebilder, einen dokumentierten Prompt- und Codestand sowie
dieselben Bewertungsansichten. Dafür können Datei- und Bildprüfsummen verglichen
werden. Die Existenz gemeinsamer Programmteile allein belegt noch keine
vollständige Vergleichbarkeit unterschiedlicher historischer Läufe.

Quellen:
[Kostenstatus des Laufs](../api_firmen_pc/runs/20261112T083033Z-ef379ba3/costs.json),
[wissenschaftliche Analyse und Einschränkungen](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/scientific/analysis.json).

**Prüfstand und Nachvollziehbarkeit.** Im zugrunde liegenden Audit am
7. Dezember 2026 wurden die archivierten Prüfsummen von Manifest, Extraktionen,
Quellzusammenfassung und Referenzsnapshot überprüft. Sie stimmen mit der
gespeicherten Vergleichsidentität überein. Die zentralen CSV-/JSON-Zähler und die
Feldbilanzen sind konsistent. Zusätzlich wurden die **48 API-Tests erneut
ausgeführt und bestanden** (32,03 s). Diese Tests verwenden synthetische Daten und
einen lokalen Testserver; im Audit wurde keine neue Anfrage an die Firmen-API
gesendet.

Für die anschließende Erstellung dieser Markdown-Datei wurden keine neuen
Modellläufe oder zusätzlichen API-Tests ausgeführt. Geprüft wurden die lokalen
Dateiverweise, die übernommenen Kernkennzahlen und die Änderungsformatierung.
Die Funktionsfähigkeit des Firmenzugangs am heutigen Tag wurde nicht erneut
getestet; der Funktionsnachweis bezieht sich auf den archivierten Versuch.

Der [wissenschaftliche HTML-Bericht](../api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba/report.html)
zeigt die zusammenhängenden Ergebnisse. Die
[Projektübergabe](../../AGENTEN_UEBERGABE.md) hält die wesentlichen Befunde und
offenen Punkte fest. Die Bachelorarbeit selbst wurde durch diese Dokumentation
nicht verändert.
