# Teilnehmerlisten aus PDFs auslesen und vergleichen

Alle Befehle aus `software/` ausführen. Lokale Modelle laufen auf dem GPU-Laptop;
die API-Verarbeitung hat einen eigenen Einstieg für den Firmen-PC.

Der Hauptvergleich in `configs/benchmark.yaml` enthält `ocr_raw`, `ocr_llm`,
`paddle_llm`, `docling`, `vlm` und `ocr_vlm`. Textzuordnung verwendet
Qwen3-4B-Instruct-2507; Bild und Hybrid verwenden dasselbe Qwen3-VL-4B-Instruct.
Docling ordnet ohne LLM anhand der Tabellenspalten zu. Der Hybridvergleich erhält
einen eigenen Feldbericht. Die neuen Textgewichte müssen einmalig eingerichtet
werden; vorhandene ältere Qwen3-4B-Gewichte ersetzen sie nicht.

Das lokale **Testframework verwendet seit 20.11.2026 Qwen3-8B für die
Textzuordnung und Qwen3-VL-8B-Instruct für die Bildverfahren**. Beide
Sprachdecoder laufen in LLM.int8 auf der GPU. [Modellprofile und Einrichtung](docs/gpu-inference.md#vergleich-mit-8b-textmodell)

## Direkt starten

| Aufgabe | Start | Eingabe |
| --- | --- | --- |
| Modelle ausführen und mit Excel/CSV vergleichen | [`start_testframework.cmd`](start_testframework.cmd) | PDFs in `testframework/eingabe_pdfs/`, Referenz in `testframework/referenz/` |
| Regeln, Tesseract+LLM, Paddle+LLM, VLM und OCR+VLM | [`start_testframework_5.cmd`](start_testframework_5.cmd) | Profil `configs/benchmark-five-8b.yaml` |
| Regeln, Paddle+LLM, VLM und OCR+VLM | [`start_testframework_4.cmd`](start_testframework_4.cmd) | Profil `configs/benchmark-four-8b.yaml` |
| Alle lokalen Modelle ohne Referenzvergleich ausführen | [`start_alle_lokalen_modelle.cmd`](start_alle_lokalen_modelle.cmd) | PDFs in `data/cv-test-20261020-093337/` |
| Über die Firmen-API ausführen und vergleichen | [`api_firmen_pc/start_api_testframework.cmd`](api_firmen_pc/start_api_testframework.cmd) | Eigene Eingaben unter `api_firmen_pc/testframework/` |

Die Startdateien lassen sich doppelt anklicken. Mit `--pruefen` wird bei den
lokalen Startdateien nur die Eingabe geprüft, ohne Modellinferenz.

**Aktuelle Ergebnisse:** [Excel-/CSV-Vergleiche](testframework/ergebnisse/README.md)
und [Modellläufe](runs/README.md). Die lokalen Übersichten werden beim Aufräumen
aktualisiert. Jeder neue Modelllauf schreibt seinen Bericht nach
`runs/<Lauf-ID>/report.html`; Vergleiche liegen in
`testframework/ergebnisse/<Vergleichs-ID>/report.html`.

## Druckbare Teilnehmerübersicht

Nach der Extraktion enthält `runs/<Lauf-ID>/<Verfahren>/ergebnis_pdf/` für
jedes verarbeitete Dokument eines strukturierten Verfahrens ein PDF und eine
gleichnamige JSON-Datei. Der HTML-Bericht verlinkt beide unter **Ergebnis-PDFs
und Dokumentmetadaten**. Die Erzeugung funktioniert auch ohne Referenzliste.
Die Tabelle folgt der Reihenfolge der Quellseiten und der ausgegebenen Zeilen.
Unvollständige Einträge und mögliche Doppeleinträge bleiben einzeln sichtbar.

Schulungstitel und Datum stammen aus den OCR-Zeilen, der Bildlesung des
Dokumentkopfs oder dem Seitentext desselben Verfahrens. Die JSON-Datei nennt
die Quellseiten und dokumentiert widersprüchliche Kandidaten. Ein einzelnes
`Q` vor einer Ziffernfolge entfällt in der Ergebnis-ID, führende Nullen bleiben
erhalten. `original_value` enthält dann die ursprüngliche Lesung. Der
wissenschaftliche Vergleich verwendet weiterhin die Extraktionen in
`extractions.jsonl` und seine eigenen Normalisierungsregeln. In
`summary.json` stehen Anzahl und Dauer der Dokumentexporte pro Verfahren.

## Wo gehört was hin?

| Ordner | Inhalt |
| --- | --- |
| `../dateien/` | Unveränderte Originaldokumente |
| [`vorverarbeitung/`](vorverarbeitung/README.md) | PDFs sammeln, nach Kurs-ID benennen, Anmerkungen aus Arbeitskopien entfernen |
| [`verarbeitung/`](verarbeitung/README.md) | Python-Paket `participant_bench`: OCR, Extraktion, Export und Evaluation |
| [`testframework/`](testframework/README.md) | PDF-Eingaben, Excel-/CSV-Referenz und Vergleichsberichte |
| [`api_firmen_pc/`](api_firmen_pc/README.md) | Getrennter API-Betrieb mit eigener Umgebung und Startdatei |
| `configs/` | Ausführbare Modell- und Evaluationsprofile |
| `tests/` | Automatisierte Softwaretests |
| `scripts/` | Installation, synthetische Testdaten und Aufräumen |
| `models/`, `.venv/`, `*_runtime/` | Lokale Modelle und benötigte Laufzeiten |

Eigene Dokumente und Referenzlisten sind gitignoriert. Die Unterschriften werden
auf sichtbares Vorhandensein geprüft, nicht transkribiert oder authentifiziert.

## Einmalig einrichten

```powershell
uv sync --locked --extra models
```

Für alle sechs lokalen Verfahren werden zusätzlich die OCR-/Strukturlaufzeiten
und die festgeschriebenen Modellgewichte benötigt. Die vollständigen Befehle
stehen unter [Sechs lokale Verfahren](docs/local-methods.md#einmalig-einrichten).
Für den Firmen-PC gilt die [separate Installation](api_firmen_pc/README.md).

## Anleitungen

- [Wissenschaftliche Verfahrensauswahl: Evidenzmatrix, Stichprobe und Pilotvergleich](docs/method-selection.md)
- [Aktuelle systematische Fehleranalyse mit kontrolliertem Vorher-/Nachher-Vergleich](docs/systematic-error-analysis-20261111.md)
- [Tatsächlicher Auswahlstand und vorläufige Empfehlung](docs/method-selection-status.md)
- [HTML-Dashboard: Teilnehmer-/Feldqualität, Fehler, Effizienz, Bootstrap und gespeicherte Gegenvergleiche](docs/scientific-evaluation.md)
- [Fehlende Personalnummern/Organisation: Ursachenprüfung, Ausrichtung und Korrekturmanifest](docs/field-loss-20261111.md)
- [Automatische Seitenausrichtung: OSD, OCR-Vierlagenvergleich und Funktionsnachweis](docs/automatic-orientation.md)
- [Literaturbasierte Promptgestaltung, Regeln, Versionierung und Validierungsgrenzen](docs/prompt-design.md)
- [PDFs und Referenz vorbereiten, Vergleich verstehen](testframework/README.md)
- [Lokale Modelle und ihr Ablauf](docs/local-methods.md)
- [Docling/Paddle: Fehleranalyse und gemessener Vorher-/Nachher-Vergleich](docs/structure-optimization.md)
- [Handschrift: belegte Datenverluste, OCR-Proben und Modellgrenzen](docs/handwriting-optimization.md)
- [Spaltenüberschriften auf Fortsetzungsseiten derselben PDF](docs/document-columns.md)
- [OCR-Folgeseiten: vollständige Beobachtungen, Ablehnungen und Confidence-Prüfung](docs/ocr-observation-retention.md)
- [Excel-Spalten und User-ID-Vergleich](docs/excel-comparison.md)
- [OCR-Kalibrierung und unabhängige Evaluation](docs/ocr-calibration.md)
- [GPU-Konfiguration](docs/gpu-inference.md)
- [Ausführliches Handbuch und CLI-Befehle](docs/handbuch.md)
- [Alte Läufe und temporäre Dateien aufräumen](docs/aufraeumen.md)

## Software prüfen

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check --config pyproject.toml verarbeitung/src/participant_bench tests
```

Die Tests für die Firmen-API werden separat aus `api_firmen_pc/` mit dessen
Python-Umgebung gestartet.
