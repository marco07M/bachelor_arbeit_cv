# Teilnehmerzeilen und Feldprüfung

Stand 01.12.2026. Die lokale Extraktion verwendet das Seitenbild, die OCR der aktuellen
Seite und den vorhandenen dokumentweiten Spaltenkontext. Kursreferenzen kommen erst
in der Auswertung hinzu.

## Auslassungen und unklare Werte

Im Lauf `20261120T153834Z-3bc56ca1` scheiterte die OCR-VLM-Generierung auf zwei
Seiten derselben PDF an GPU-Speichermangel. Die Paddle-Hinweise enthielten native
Zellen mit Positionen und Konfidenzen sowie zusätzlich die Tabellenrepräsentation.
Bis 8.192 UTF-8-Bytes bleiben räumliche Hinweise ohne auffällige Zellen vollständig.
Größere Pakete sowie Pakete mit einem bekannten nativen Score unter 0,5 oder
Zeichenfolgen ohne Buchstaben, die `+` oder `)` enthalten (etwa `11+`), werden als kompakte OCR-Zeilen übergeben.
In diesen Zeilen stehen Nullplatzhalter an den betroffenen Zellpositionen.
Das Bild bleibt vollständig. Rohtexte, Tabellen, Scores, Modellantwort und der
tatsächlich verwendete Prompt bleiben im jeweiligen Seitenartefakt verfügbar.
Die Bytegrenze ist eine auf diesem Laptop geprüfte Heuristik. Sie garantiert kein
festes GPU-Speichermaximum.

In den beiden OCR-Textverfahren prüft die Nachverarbeitung die Namenszellen einer
Modellzeile erneut, wenn eine eindeutige Spaltenzuordnung vorliegt. Ein Komma
oder eine bereits unterstützte Reihenfolge zweier Namen kann die Aufteilung
begründen. Zwischen Teilnehmervorschlägen derselben Tabelle reicht für eine
ausgelassene Zeile ein belegter Name mit numerischer ID oder ein Namenspaar
in zwei eindeutig beschrifteten Spalten. Direkt am Listenrand müssen Name, ID
und ein zu den benachbarten Zeilen passender vertikaler Abstand vorliegen.
Kontextzeilen und widersprüchliche Mehrfachvorschläge
bleiben in der Diagnose. Ergänzte Werte durchlaufen die übliche Belegprüfung.

Die Formatprüfung erhält den Originalwert und setzt auffällige Felder auf
`uncertain`. Fehlen sämtliche plausiblen Namens- und ID-Anker, erhält die Identität
einen eigenen Prüfhinweis. Eine Organisation wie `2L-30` erfüllt ihr Feldformat.
Wortgleichheit von OCR und Modell belegt allein keine korrekte Lesung.

## Vergleich auf zehn PDFs

Jedes Verfahren wurde auf denselben 155 Referenzpersonen und 620 Feldern bewertet.
Die Tabelle zeigt den bisherigen und den neuen Wert. Eine Best-Fit-Paarung kann
auch bei abweichenden Identitätsfeldern zustande kommen. Der strenge Teilnehmer-
Recall verlangt eine eindeutige Referenzidentität und exakte bewertbare
Identitätsfelder.

| Verfahren | Zugeordnete Personen | Strenge Identitätstreffer | Exakte Felder | Falsche Felder | Fehlende Felder |
|---|---:|---:|---:|---:|---:|
| OCR-LLM | 145 → 145 | 79 → 79 | 351 → 351 | 166 → 166 | 103 → 103 |
| Paddle-LLM | 147 → 147 | 86 → 96 | 370 → 400 | 126 → 113 | 124 → 107 |
| VLM | 154 → 154 | 94 → 94 | 423 → 423 | 120 → 120 | 77 → 77 |
| OCR-VLM | 135 → 151 | 96 → 96 | 404 → 424 | 110 → 122 | 106 → 74 |

Die Auswertung kombiniert gespeicherte Modellantworten mit zwei neuen
GPU-Antworten auf den zuvor ausgefallenen Seiten. Für alle 20 OCR-VLM-Seiten
wurden die Hashes von Bild, Systemprompt, Textprompt und Ausgabeschema gegen
die verwendeten Antworten geprüft. Die beiden neuen Seiten benötigten zwei
Extraktionsaufrufe, zusammen 485,1 Sekunden Seitenverarbeitung und maximal
11,31 GiB von PyTorch belegten GPU-Speicher. Die vorhandene Paddle-OCR kam aus
dem Cache. Für den rekonstruierten Gesamtvergleich gibt es keine gemessene
End-to-End-Laufzeit.

Auf einem zweiten Dokument mit auffälligen OCR-Zeichenfolgen verkürzte eine
versuchsweise generell kompakte Eingabe die Seitenverarbeitung von 547,6 auf
459,1 Sekunden. Die exakten Felder sanken dabei von 54 auf 47 von 80. Der aktive
Modus verwendet für diese beiden Seiten die vollständigen, hashgleichen
Eingaben. Die allgemeine Kürzung wurde deshalb verworfen.

18 Paddle-Ausgabezeilen erhielten neu getrennte Namensbestandteile. Die Zahl
referenzgestützter Namensvertauschungen sank bei Paddle von 14 auf 6. Bei OCR-LLM
stieg sie von 4 auf 5, bei unveränderten Feldsummen. Über alle vier Verfahren erfüllten
vorher 134, nachher 116 ausgegebene Felder die Formatprüfung nicht. Davon trugen
vorher 73 und nachher 0 den Zustand `read`.

Ein VLM-Zeilenpaar auf unterschiedlichen Seiten hat eine übereinstimmende ID
und Namensevidenz für eine gemeinsame Referenz. Best Fit paarte die Ausgaben
mit unterschiedlichen Referenzzeilen. Die Fehleranalyse zeigt beide Zuordnungen
und die gemeinsame Kandidatin zur Prüfung am Original. Alle Dokumentzeilen
und die Eins-zu-eins-Bewertung bleiben erhalten.

Der Hashvergleich umfasste 2.718 Dateien aus Quelllauf, historischem
Vergleich und Referenz. Der Nachweis bezieht sich auf diesen Dokumentbestand.
Für eine Aussage zur Übertragbarkeit werden weitere unabhängig ausgewählte
PDFs benötigt.
