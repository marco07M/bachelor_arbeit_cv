# Projektstand und Übergabe für folgende Agenten

Zuletzt aktualisiert: **2026-12-09** (Europe/Berlin).

Diese Datei auf Wunsch des Nutzers bei Änderungen fortschreiben. Einstieg und
Pflegepflicht stehen in [AGENTS.md](AGENTS.md). Sie ist die zentrale Übergabe,
auch wenn frühere Chatnachrichten oder ein vorheriges Kontextfenster fehlen.

## Aktueller Stand

### API-VLM auf Stand der lokalen VLM-Änderungen (07.12.)

- **Implementiert und aktiv konfiguriert:** `APIModel.generate` in
  `software/api_firmen_pc/src/participant_api/models.py` ergänzt nun die
  vollständige `prompt_metadata`-Prüfspur (Version, Systemprompt, Schema- und
  Texthashes) auch für direkte Aufrufe (`crop_reread`, `signatures`) und
  verzichtet auf unnötiges Resampling bei `scale == 1.0`. In
  `software/verarbeitung/src/participant_bench/runner.py`, `signatures.py` und
  `rules.py` werden API-Modellkennungen in `models_required`/`models_used`,
  `"API-VLM page evidence"` in `signature_components` sowie `api_vlm` als
  Zeilenlokalisierungsquelle korrekt geführt. `software/api_firmen_pc/configs/api.yaml`
  erbt über `../../configs/vlm-comparison.yaml` nun dieselben `rules.header_aliases`
  (inkl. `geburtstag`/`geburtsdatum`), `dpi: 220`, `max_new_tokens: 32768`
  (am 08.12. in `api-bmw.yaml`, `api-ocr.yaml` und `api.yaml` über `24576`
  auf `32768` erhöht, samt `timeout_seconds: 300` und `reasoning_effort: low`
  mit automatischem HTTP-400/422-Fallback in `api-bmw.yaml`/`api-ocr.yaml`
  sowie `reasoning_tokens`-Telemetrie, da `google/gemini-4-hydrogen` auf
  `140830` S. 2 selbst bei `24576` Tokens abbrach; lokale GPU-Konfigs bleiben
  bei `8192`) und `max_pixels: 1048576`; über `--file` / `-Files` und die
  interaktive Auswahl (`ask_selection`) lassen sich gezielt einzelne PDFs
  (z. B. `140830`) auswählen; `export_company_bundle.py` bündelt ergänzend
  `benchmark.yaml`, `benchmark-vlm8b.yaml` und `benchmark-8b.yaml`. Über den
  gemeinsamen Kern nutzt das API-VLM nun `participant-json-v32-multipage-continuation-schema`
  (`training_header`, semantische Felder, explizite Mehrseiten- und
  Folgeseitenführung mit `DOCUMENT_PAGE_CONTEXT`, `DOCUMENT_COLUMN_CONTEXT`
  inkl. `previous_headings` sowie `CONTINUATION_PAGE_CONTEXT` bei gitterlosen
  Folgeseiten, Versatzschutz sowie explizite Anweisung zum Auslesen auch bei
  fehlender/leerer User-ID), die Widerspruchsprüfung bei Namenszellen,
  dokumentweite User-ID-Duplikat-/Formatprüfungen, `ergebnis_pdf/`-Export und
  `strip_numeric_q_prefix: true`.
- **Bewusste Unterschiede zur lokalen Standardkonfiguration:** `api-bmw.yaml`
  behält `pdf.auto_orient: false` (damit der Firmen-PC ohne lokales Tesseract
  laufen kann) und `send_temperature: false` (`APIConfig`-Standard);
  `ocr_vlm` bleibt lokal/Hybrid mit PaddleOCR und wird auf dem Firmen-PC ohne
  lokale GPU-Gewichte nicht als Standardprofil geführt.
- **Getestet (synthetisch / Loopback, kein echter Firmen-Endpunkt):**
  **59 API-Tests bestanden (30,26 s)** und **23 Tests in
  `tests/test_document_sampling.py` bestanden (6,68 s)** am 08.12. nach
  Ergänzung von `reasoning_effort: low` (inkl. HTTP-400/422-Fallback),
  `max_new_tokens: 32768` und gezielter PDF-Dateiauswahl (`--file`/`-Files`/
  `ask_selection`) sowie **106 gezielte lokale VLM-/Prompt-/Folgeseitentests
  am 07.12. bestanden (3,43 s)**; **Ruff fehlerfrei** auf den geänderten
  Dateien beider Pakete. (Die frühere
  Gesamt-Testsuite am vorigen `v31`-Stand hatte **1.134 von 1.135 Tests**
  bestanden, mit 1 vorbestehendem Fehlschlag in `tests/test_signature_details.py`
  aus Commit `c3f897e`).
- **Anhand von Referenzdaten nachgewiesen (GATE-Live-Lauf vom 09.12. mit `google/gemini-4-hydrogen`, `reasoning_effort: low`, `max_new_tokens: 32768`):**
  - Einzelverifikation `140830` (`20261209T080818Z-586b7c2a` $\to$ Bericht `20261209T080957Z-bcb7ded5`, `--file 140830`): `2/2` gültige Seiten, `67/80` exakte Felder ($83{,}75\,\%$, Exact-$F_1$ $82{,}72\,\%$, Soft-$F_1$ $89{,}59\,\%$, $12/20$ voll exakt).
  - Vollständiger 10-PDF-Vergleich (`20261209T081429Z-b61d5468` $\to$ Bericht `20261209T082011Z-dbec464e`, `R = 620`, $155$ Referenzpersonen): **`20/20` gültige Seiten** (`technical_success_rate: 1.0`, `0` Abbrüche), **498/620 exakte Felder (`80,32 %`)**, **Exact-$F_1 = 81{,}91\,\%$**, **Soft-$F_1 = 90{,}40\,\%$**, `detected_similarity = 96,77 %`, **`155/155` Teilnehmende zugeordnet** (`0` fehlend, `7` extra, **`74/155` voll exakt**) in **`331,0 s`** (`92.865` Input- / `42.750` Output-Tokens inkl. `26.432` `reasoning_tokens`). Strenge Originalrollen-Ansicht (`scientific/dashboard.csv`): `496/620` (`80,00 %`), Exact-$F_1 = 81{,}58\,\%$, Soft-$F_1 = 90{,}11\,\%$. Dokumentiert in [api-ergebnisse-20261209.md](software/docs/api-ergebnisse-20261209.md) und [api-ergebnisse-20261209.json](software/docs/api-ergebnisse-20261209.json).
- **Offen / nicht nachgewiesen:** Neuer Firmen-PC-Bundle-Export über
  `export_company_bundle.py`, unabhängiger Auswahlpilot bzw. finales Testset
  sowie reale Euro-Abrechnungskosten des GATE-Endpunkts stehen aus.

### Gebündelte Modelleingaben des 8B-Vergleichs (07.12.)

- Lokale Prüfdatei `software/data/modelleingaben-8b-20261207/modelleingaben_8b.pdf`
  zum Lauf `20261207T094024Z-453bcfab`. Sie zeigt die beiden Modellraster nach
  der Bildaufbereitung und die neun gespeicherten Nutzerprompts der vier
  Modellverfahren. Die vollständigen Systemprompts und Bildraster sind als
  JSON- und PNG-Dateien eingebettet.
- Die strukturierte Ausgabe desselben Laufs ist separat in
  `software/data/teilnehmerausgaben-8b-20261207/teilnehmerausgaben_8b.pdf`
  gebündelt. Die klickbare Übersicht führt zu den fünf Ergebnislisten.
- Der vollständige 10-PDF-8B-Vergleich **Handschrift vs. Maschinenschrift**
  (5 Verfahren, `R = 620`: `176 h / 444 m`, Originalrollen) aus Bericht
  `20261123T154734Z-772c8bd3` ist als 5-seitiges PDF unter
  `software/data/handschrift-maschinenschrift-8b-20261207/handschrift_maschinenschrift_8b.pdf`
  aufbereitet (inkl. Diagramme, Feldtyp-Heatmaps, Detailtabellen, 10-PDF-Übersicht
  und eingebetteter `schriftart_analysis.json`).

### Ausstehende Remote-Änderungen lokal übernommen (07.12.)

- **Auftrag / umgesetzt:** auf Wunsch ausstehende Pulls zusammenführen.
  GitHub meldet keine offenen Pull Requests. Der lokale `main` lag elf Commits
  zurück und wurde per Fast-forward von `f98fe56` auf den live über die
  GitHub-Schnittstelle verifizierten Stand `c3f897e` vorgezogen. `HEAD` und
  `origin/main` stimmen überein; kein neuer Merge- oder Dokumentationscommit.
- **Lokale Arbeit erhalten:** API-Markdown unverändert, Projektübergabe aus
  Remote- und lokalen Ergänzungen vollständig zusammengeführt. Zwei beim
  Wiederanwenden der Sicherung entstandene Dokumentationskonflikte aufgelöst;
  keine Codekonflikte. Dateisicherungen und Prüfsummen liegen lokal ignoriert
  unter `software/.cache/merge-20261207-c3f897e/`.
- **Getestet / abgegrenzt:** 52 API-Tests am übernommenen Stand bestanden
  (40,00 s), nur synthetische Daten/Loopback. Git-Diff-Prüfung ohne Befund,
  keine unaufgelösten Indexeinträge, Markdown-Prüfsumme unverändert. Keine
  erneute vollständige lokale Modelltestsuite, kein neuer Modelllauf und
  kein lokaler LaTeX-/PDF-Neubau für diesen reinen Git-Integrationsschritt.
- **Standhinweis:** die übernommene Bachelorarbeit enthält die API-Ausarbeitung
  bereits. Historische Angaben unten zur noch ausstehenden Übernahme beziehen
  sich auf den vorherigen Checkout. Die API-Rohartefakte sind in diesem lokalen
  Arbeitsverzeichnis vorhanden; frühere Remote-Hinweise auf fehlende Artefakte
  beschreiben das damalige andere Arbeitsumfeld. Die beiden lokalen
  Dokumentationsdateien bleiben uncommittet.

### Firmen-API in der Bachelorarbeit (07.12.)

- Die Bachelorarbeit enthält in Abschnitt 4.8 die Implementierung des
  GATE-Zugangs und in Abschnitt 5.4 den historischen API-VLM-Versuch auf zehn
  Listen. Die Originalrollen-Auswertung aus dem vorgelegten Projektaudit nennt
  $20/20$ formal gültige Seitenantworten, $81{,}82\,\%$ Levenshtein-Feld-$F_1$
  und $53/155$ vollständig korrekte Vierfelddatensätze. Rohartefakte des
  Versuchs sind in diesem Checkout nicht vorhanden.
- Der lokale PDF-Neubau mit 87 Seiten und die visuelle Satzprüfung sind
  abgeschlossen. Ein kontrollierter Vergleich mit lokalen Verfahren sowie
  unabhängige Finaltestwerte und reale Eurokosten bleiben offen.
- Die separate `bachelorarbeit/thesis_aenderungen.pdf` markiert die
  Änderungen gegenüber dem 85-seitigen Stand aus `8ec6dd1`. Künftig bei
  jeder Überarbeitung der Arbeit den vorherigen PDF-Stand sichern und eine
  markierte Fassung mitliefern. Die Regel steht in `AGENTS.md`.

### Separater Qwen3.5-9B-Test (07.12.)

- Implementiert und über `software/start_testframework_qwen35.cmd` explizit
  wählbar. `ocr_llm`, `paddle_llm`, `vlm` und `ocr_vlm` verwenden eine gemeinsame
  fest versionierte Modellbasis. Der Starter ergänzt Transformers 5.12 für den
  Versuch und verwendet die PyTorch-/CUDA-Installation der vorhandenen `.venv`.
- Der Vergleich mit den vollen 9B-Gewichten wurde für eine zweiseitige
  Referenz-PDF mit Seed 42 abgeschlossen. Qwen3.5 erzielt bei den
  Textverfahren 39/72 bzw. 47/72 exakte Felder gegenüber 37/72 bzw. 44/72
  mit dem 8B-Profil. Drei der vier Qwen3.5-Bildantworten scheitern am
  strikten JSON-Parser, weil sie in Markdown-Codeblöcken stehen.
- Die getrennte Offline-Gegenprobe erzielt nach Entfernen dieser Hüllen
  55/72 Felder im direkten VLM (8B live 49/72) und 50/72 im Hybridverfahren
  (8B live 51/72). Beide 9B-Bildverfahren haben im Replay je zwei gültige
  Seiten. Eine produktive Formatbehandlung und ein breiter Vergleich stehen aus.

### Teilnehmerzeilen und druckbare Dokumentergebnisse (01.12.)

- Implementiert und standardmäßig aktiv ist der dokumentweise PDF-/JSON-Export in
  `<Lauf>/<Verfahren>/ergebnis_pdf/`. Die Daten kommen aus dem jeweiligen
  Extraktionsverfahren. Die Quellseiten der Dokumentmetadaten und die
  ursprüngliche Lesung einer normalisierten Q-ID stehen im Ergebnis-JSON.
- Die OCR-Zeilenrettung berücksichtigt teilweise lesbare und benachbarte
  Tabellenzeilen. Unsichere Paddle-Hinweise und Widersprüche zwischen visueller
  Namenszelle und semantischer Lesung erhalten gesonderte Behandlung.
- Synthetischer Drucktest mit 75 Zeilen, fünf Seiten, wiederholten Überschriften,
  Umlauten und möglichen Doppeleinträgen geprüft. Der Referenzvergleich für den
  neuen 8B-Lauf `20261201T105809Z-fc0461ab` und die abschließende Testsuite
  sind in Arbeit. Messwerte und Grenzen stehen im Protokoll unten.

### Vollständiger 10-PDF-GPU-Benchmark (Commit `640275a`), OOM-/Crop-Nachbesserung & Browserprüfung (24.11.)

- **Auftrag:** Abschluss der nach den Codeverbesserungen vom 23.11. offenen Prüfungen (10-PDF-Live-GPU-Lauf über alle 5 Verfahren, Evaluation von `reread_uncertain_crops: true`, visuelle HTML-Berichtsprüfung und Git-Commits).
- **Implementiert und aktiv konfiguriert:**
  - **Codebasis in Commit `640275a`:** Dokumentweite User-ID-Prüfung (`same_person_double_entry` vs. abweichende Organisation vs. `conflicting_duplicate_user_id`), VLM-Folgeseiten-Shift-Schutz, `Geburtstag`/`Geburtsdatum`-Erkennung als `date`, erweiterte `ocr_rules`-Baseline, CUDA-OOM-Fallback, optionales zweistufiges Crop-Nachlesen (`reread_uncertain_crops: false` Standard) und API-Schema-Fix in `software/api_firmen_pc/src/participant_api/models.py`.
  - **Nachbesserung am 24.11. (aufgrund zweier Befunde der ersten GPU-Probe):**
    - [`models.py`](software/verarbeitung/src/participant_bench/models.py): `traceback.clear_frames(...)` vor `_release_cuda_cache()` (damit fehlgeschlagene `generate()`-Aufrufe keine GPU-Tensoren über Exception-Frames festhalten) sowie zweistufiger kaskadierender OOM-Fallback bei `ocr_vlm` (`compact_hybrid_hints` $\to$ `compact_hybrid_hints+downscale_image_0.75`).
    - [`crop_reread.py`](software/verarbeitung/src/participant_bench/crop_reread.py): `_row_boxes_from_structure` lokalisiert Zeilen nun über `row_evidence` **oder** bei isolierten `ocr_vlm`-Läufen deterministisch über `prepare_rows(structure, "paddle_structure")`; ergänzender eindeutiger `_ruled_row_boxes_for_page`-Fallback und `>= 32 px` Mindest-Padding für Qwen3-VL; [`runner.py`](software/verarbeitung/src/participant_bench/runner.py) persistiert `crop_rereads` stets im Roh-JSON.
- **Getestet:**
  - **1.129 lokale Pytest-Tests bestanden (152,35 s)** inkl. der erweiterten Regressionen für kaskadierenden OOM-Fallback, `native.overall_ocr_res`-Zelllokalisierung und `32 px`-Mindestpadding in [`software/tests/test_improvements_20261123.py`](software/tests/test_improvements_20261123.py).
  - **`ruff check` fehlerfrei** (`All checks passed!`) und **`git diff --check` ohne Befund**.
  - **52 API-Pytest-Tests bestanden (18,33 s)** am 23.11. (`BypassSandbox: true`, externes `--basetemp`; `software/api_firmen_pc/` seit Commit `640275a` unverändert).
- **Anhand von Referenzdaten nachgewiesen — vollständiger 10-PDF-5-Verfahren-GPU-Lauf (`20261123T124145Z-38c9bbc0` $\to$ Bericht `20261123T154734Z-772c8bd3`, Commit `640275a`, RTX 4090, $R = 620$ Felder, $155$ Referenzpersonen, Basis `20261120T185016Z-1a759bc9`):**
  - `ocr_rules`: exakte Felder $0 \to \mathbf{271}/620$ ($R_{\mathrm{exact}} = 43{,}71\,\%$, $F_{1,\mathrm{exact}} = 34{,}17\,\%$, $F_{1,\mathrm{soft}} = 46{,}69\,\%$, $S_{\mathrm{det.}} = 73{,}27\,\%$, $233$ falsch, $116$ fehlend, $455$ extra, $149/155$ zugeordnet, `tech = 1.0`, $5{,}1\,\mathrm{s}$; `h` $6/176$, `m` $265/444$). `extractions.jsonl`: $26\times$ `same_person_double_entry`, $20\times$ abweichende Organisation, $20\times$ `conflicting_duplicate_user_id`; `error_analysis`: $79$ Zeilen mit `possible_duplicate_entries` ($96\times$ `possible_duplicate`, $36\times$ `conflicting_user_id`).
  - `ocr_llm`: $351/620$ exakt (Basis $351$), $R_{\mathrm{exact}} = 56{,}61\,\%$, $F_{1,\mathrm{exact}} = 60{,}52\,\%$, $F_{1,\mathrm{soft}} = 75{,}34\,\%$, $S_{\mathrm{det.}} = 84{,}24\,\%$, $166$ falsch, $103$ fehlend, $17$ extra, $145/155$ zugeordnet, `tech = 1.0` ($20/20$ gültige Seiten), $1\,898{,}1\,\mathrm{s}$ (`h` $10/176$, `m` $341/444$).
  - `paddle_llm`: $370 \to \mathbf{401}/620$ exakt, $R_{\mathrm{exact}} = 64{,}68\,\%$, $F_{1,\mathrm{exact}} = 69{,}68\,\%$, $F_{1,\mathrm{soft}} = 81{,}70\,\%$, $S_{\mathrm{det.}} = 91{,}83\,\%$, $111$ falsch ($126$), $108$ fehlend ($124$), $19$ extra ($20$), $147/155$ zugeordnet, $63$ voll exakt ($54$), `tech = 1.0` ($20/20$), $2\,139{,}9\,\mathrm{s}$ (`h` $45/176$, `m` $356/444$).
  - `vlm`: $423 \to \mathbf{450}/620$ exakt, $R_{\mathrm{exact}} = 72{,}58\,\%$, $F_{1,\mathrm{exact}} = 74{,}07\,\%$, $F_{1,\mathrm{soft}} = 86{,}85\,\%$, $S_{\mathrm{det.}} = 92{,}40\,\%$, $121$ falsch ($120$), $49$ fehlend ($77$), $24$ extra ($24$), $154/155$ zugeordnet, $66$ voll exakt ($64$), `tech = 1.0` ($20/20$, $0$ OOM), $3\,339{,}7\,\mathrm{s}$ (`h` $57/176$, `m` $393/444$). `extractions.jsonl`: $17\times$ verschobenes Org-Kürzel übernommen (`department`), $2\times$ Org-Kürzel in ID-Spalte abgefangen, $13\times$ `Identische ID bei unterschiedlichen Personen`, $2\times$ `Möglicher Doppeleintrag derselben Person`; `error_analysis`: $15$ Zeilen mit `possible_duplicate_entries` ($2\times$ `possible_duplicate`, $28\times$ `conflicting_user_id`).
  - `ocr_vlm`: $404 \to \mathbf{425}/620$ exakt, $R_{\mathrm{exact}} = 68{,}55\,\%$, $F_{1,\mathrm{exact}} = 71{,}79\,\%$, $F_{1,\mathrm{soft}} = 83{,}67\,\%$, $S_{\mathrm{det.}} = 92{,}07\,\%$, $113$ falsch ($110$), $82$ fehlend ($106$), $26$ extra ($26$), $151/155$ zugeordnet, $65$ voll exakt ($65$), `tech`: $0{,}9 \to \mathbf{1{,}0}$ ($20/20$ gültige Seiten, $0$ OOM), $3\,674{,}4\,\mathrm{s}$ (`h` $51/176$, `m` $374/444$; `162575` $0 \to 20/64$). `extractions.jsonl`: $6\times$ verschobenes Org-Kürzel übernommen (`department`).
  - Integrität: `metric_checks.json` bestätigt `reference_denominator_equal: true` und `field_counts_reconcile: true`; `scientific/metadata_template.csv` und `scientific/page_annotations.template.json` erzeugt.
- **Anhand von Referenzdaten nachgewiesen — `reread_uncertain_crops: true`-GPU-Proben:**
  - Vor-Fix-Proben (`20261123T155126Z-1e168790` / `20261123T161034Z-80bec86d` auf `146074`/`146079` und `20261124T075405Z-2896e073` / `20261124T080642Z-4bae54d6` auf `140829`) selektierten $0$ Crops wegen fehlender VLM-`bbox` und lösten bei konkurrierender Windows-VRAM-Last ($12{,}63\,\mathrm{GiB}$ Limit) den inzwischen behobenen `ocr_vlm`-OOM-Retry-Defekt auf `146079` S.\,1 aus (`vlm` blieb bei $91/120$ exakt).
  - Nach-Fix-Probe auf `140829.pdf` (`ocr_vlm`, Lauf `20261124T081258Z-54b09cd3` $\to$ Bericht `20261124T082129Z-92612c7c`): $2/2$ gültige Seiten, $0$ OOM, **$13$ Zellausschnitte nachgelesen** ($1$ auf S.\,1, $12$ auf S.\,2: $7$ übernommen inkl. $3$ geänderter Feldwerte, $5$ verworfen/unleserlich, $1$ `ValidationError`-Einzelcrop-Fehler; $+40{,}62\,\mathrm{s}$ Nachlesezeit; $500{,}5\,\mathrm{s}$ gesamt). Qualität: $42/72$ exakt ($42$ Basis), $22$ falsch ($22$), $8$ fehlend ($8$), $S_{\mathrm{det.}} = 89{,}56\,\%$ (vs. $89{,}40\,\%$), $F_{1,\mathrm{soft}} = 84{,}29\,\%$ (vs. $84{,}14\,\%$). Option bleibt standardmäßig deaktiviert (`false`).
- **HTML-/Browserprüfung (`20261123T154734Z-772c8bd3`):**
  - Statische Prüfung: `0` defekte lokale Links über $22.181$ Verweise in `report.html`, `extraction_errors.html`, `handschrift_maschinenschrift.html`, `missing_fields.html` und `validity.html`; `"Doppeleintrag"` und `"Widersprüchliche ID-Dopplung"` im HTML bestätigt.
  - Visuelle Webview-Prüfung über lokalen Nur-Lese-Server (`127.0.0.1:18765`, danach beendet; `BROWSER_HOST_FACTS`: `visited_origins: http://127.0.0.1:18765`, `blocked_origins: none`), da `msedge.exe --headless` zweimal fehlschlug/hing: Alle 5 Seiten lieferten HTTP 200 mit lesbaren Umlauten/Tabellen/SVGs (`report`, `handschrift_maschinenschrift`, `missing_fields`, `validity` vollständig geladen mit $0$ Konsolen-/Netzwerkfehlern und $0$ defekten sichtbaren `<img>`; auf der $25{,}6\,\mathrm{MB}$ großen `extraction_errors.html` wurden `domcontentloaded`, $0$ Konsolenfehler sowie Überschrift/Erklärung/Tabelle zu doppelten Eintragungen im Viewport bestätigt, während ein Voll-DOM-Scan unterhalb des Viewports am 30-s-Timeout des Browser-Tools endete).
- **Bachelorarbeit (`bachelorarbeit/`, Build vom 24.11.):**
  - Die 10-PDF-8B-INT8-Benchmarkergebnisse (`20261123T124145Z-38c9bbc0` / `20261123T154734Z-772c8bd3`), die `reread_uncertain_crops`-Gegenprobe (`140829.pdf`), die aktuellen Schutzmechanismen (Folgeseiten-Shift, dokumentweite User-ID-Prüfung, kaskadierender OOM-Fallback, `ocr_rules`-Erweiterung) sowie der aktuelle Teststand (`1.129` lokale / `52` API-Tests) wurden konsistent in [`01_einleitung.tex`](bachelorarbeit/chapters/01_einleitung.tex), [`04_umsetzung.tex`](bachelorarbeit/chapters/04_umsetzung.tex), [`05_ergebnisse.tex`](bachelorarbeit/chapters/05_ergebnisse.tex), [`06_diskussion.tex`](bachelorarbeit/chapters/06_diskussion.tex), [`07_fazit.tex`](bachelorarbeit/chapters/07_fazit.tex), [`kurzfassung.tex`](bachelorarbeit/frontmatter/kurzfassung.tex), [`abstract.tex`](bachelorarbeit/frontmatter/abstract.tex) und [`anhang.tex`](bachelorarbeit/appendices/anhang.tex) eingearbeitet; als Illustrationen dienen ausschließlich explizit als *fiktives Analogbeispiel* markierte Platzhalter (`Testperson A/B/C`, `00123456`/`Q123456`/`Q987654`, `AB-12`, `XY-123`).
  - Automatisierte Datenschutzprüfung gegen sämtliche Excel-Referenzwerte (`588` normalisierte Tokens über `107` neue LaTeX-Zeilen): **0 Treffer**.
  - `bachelorarbeit/build.ps1` (Standard-Sandbox) erfolgreich: **85 Seiten** ([`bachelorarbeit/thesis.pdf`](bachelorarbeit/thesis.pdf)), **0 `Overfull \hbox`**, **0 `Underfull \hbox`**, **0 unaufgelöste Zitate/Verweise**, **0 BibTeX-Warnungen**; geänderte Seiten als PNG gerendert und visuell abgenommen. Dokumentiert in [`bachelorarbeit/BUILDSTATUS.md`](bachelorarbeit/BUILDSTATUS.md).
- **Offen (erfordert reale Nutzer-/BMW-Daten bzw. Entscheidung):**
  - Unabhängige Dokumentverfügbarkeits-, Seiten-, Schriftart- und Zweitannotation sowie ungesehener Auswahlpilot ($30\text{--}50$ Listen) und empirische Prozesskostenerhebung ($t_{\mathrm{manuell}}$, $t_{\mathrm{Prüfung}}$, $w_{\mathrm{Personal}}$, $e_{\mathrm{Seite}}$) für die beiden verbliebenen `\TODO`-Blöcke in [`bachelorarbeit/chapters/05_ergebnisse.tex`](bachelorarbeit/chapters/05_ergebnisse.tex).

### Teilnehmerzeilen, Feldformate und mögliche Doppeleinträge (23.11.)

- Implementiert für die vier lokalen Modellverfahren: Prüfung der Originalfeldwerte,
  kompakte Paddle-Hinweise für den Bildprompt, zeilengebundene Namensbelege sowie
  evidenzbasierte Ergänzungen in den OCR-Verfahren. Neue lokale Vergleiche
  aktivieren den numerischen Q-Präfix im Testframework. Die Fehleranalyse zeigt
  Quellzeilen, Originalwerte, Vergleichs-IDs und dokumentlokale Duplikathinweise.
- Ausgangspunkt ist der 10-PDF-Bericht `20261120T185016Z-1a759bc9`. Zwei
  OCR-VLM-Seiten scheiterten bei der Generierung an CUDA-Speichermangel.
  Beide sind im neuen GPU-Lauf `20261123T080131Z-58ebea20` gültig. Aktiv ist
  v30 mit vollständigen Hinweisen bis 8.192 Bytes. Im Referenzvergleich steigen
  die exakten Felder bei Paddle von 370 auf 400 und bei OCR-VLM von 404 auf 424
  von je 620. 1.122 lokale Tests und 51 API-Tests bestanden. Der [Ergebnisnachweis](software/docs/teilnehmerpruefung.md)
  erläutert Replay, GPU-Teilläufe und den Unterschied zwischen Paarung und Identitätstreffer.

### Flexible Feld- und Namenseinsortierung statt starrer Positions- und Nachbearbeitungsregeln (20.11., abgeschlossen und verifiziert)

- Auftrag: Ursache des systematischen Spalten- und Namensversatzes (u. a. fehlender Vorname, `Nachname` in `Vorname`, `Organisation` in `User ID`, `Vorname` in `Organisation`) über Code und Benchmark-Artefakte identifizieren und durch flexible, inhalts- und kontextbewusste Zuordnung über alle Hauptverfahren (`ocr_llm`, `paddle_llm`, `docling`, `vlm`, `ocr_vlm`) ersetzen.
- Implementiert und getestet:
  - Neues gemeinsames Signalmodul [`field_signals.py`](software/verarbeitung/src/participant_bench/field_signals.py) (Token-, Datums-, Zeilennummern-, Personalnummern-, Organisationskürzel- und Schema-Echo-Erkennung sowie Spaltensignal-Scoring) plus erweiterte Header-Normalisierung (`NFKD`/Diakritika und zusätzliche ID-Rollen in [`column_headers.py`](software/verarbeitung/src/participant_bench/column_headers.py) / [`unlimited_assignment.py`](software/verarbeitung/src/participant_bench/unlimited_assignment.py)) und ergänzte Vor-/Nachnamensbelege in [`name_parts.py`](software/verarbeitung/src/participant_bench/name_parts.py).
  - [`schema.py`](software/verarbeitung/src/participant_bench/schema.py) (`VisualCellParticipant` um optionale semantische Felder `personnel_number` und `department` ergänzt), [`extraction_prompts.py`](software/verarbeitung/src/participant_bench/extraction_prompts.py) (`VERSION = "participant-json-v28-flexible-semantic-cells"`, semantische Zuordnung ohne Positions-/Namensreihenfolgezwang, Verbot von Schema-Key-Echos in `identity_headers`) sowie [`models.py`](software/verarbeitung/src/participant_bench/models.py) (menschenlesbare `expected_roles` in `DOCUMENT_COLUMN_CONTEXT`, Evidenzprüfung über `text_rows`/Zellen, Schutz vor Organisationskürzeln als `personnel_number` auf geerbten Folgeseiten).
  - [`vlm_cells.py`](software/verarbeitung/src/participant_bench/vlm_cells.py) (`schema_key_echo`-Erkennung, erweiterte `participant_header_echo`-Prüfung inkl. Leerstring/`None`-Abgleich und getrennter Namenszellen, Extraktion kombinierter Namenszellen aus `identity_cells`, Folgeseiten-Versatzschutz `_inherited_row_shifted` ohne Überschreibung expliziter aktueller Spaltenüberschriften, Fallback auf optionale semantische Felder als `uncertain`).
  - [`document_names.py`](software/verarbeitung/src/participant_bench/document_names.py) & [`structure_assignment.py`](software/verarbeitung/src/participant_bench/structure_assignment.py) (Schutz vor blindem Vertauschen kommaloser Zeilen auf Basis von Komma-Mehrheiten/Standardvorgaben auf mehrzeiligen Seiten; verschobene Schema-Echo-Zeilen von `verified_separate_name_columns` ausgeschlossen; Schutz von `complete_observed_cells` gegen Organisationscodes in `personnel_number` und Namen in `department`).
  - Deterministischer `docling`-Pfad ohne LLM in [`structured_mapping.py`](software/verarbeitung/src/participant_bench/structured_mapping.py) (`infer_headerless_columns_by_evidence` mit Spaltensignal-Scoring für beliebige Spaltenreihenfolgen, nicht benachbarte Namensspalten, expliziten Ausschluss von `Nr.`- und `Datum`-Spalten und eindeutige `uncertain`-Organisationsspalten; Abwärtskompatibilitäts-Wrapper `partial_identity_fallback`) sowie Stage-1-Folgeseiten-Schutz in `structured_mapping.py` und [`table_mapping.py`](software/verarbeitung/src/participant_bench/table_mapping.py).
  - Neue Regressionstestsuite [`software/tests/test_flexible_field_assignment.py`](software/tests/test_flexible_field_assignment.py) (6 umfangreiche Regressionstests).
- Getestet:
  - **1.109 lokale Pytest-Tests bestanden (215,11 s)** nach Aktualisierung der Promptversions-Assertion in `test_field_pipeline_trace.py:371`; **51 API-Tests bestanden (16,19 s)**; `ruff check` fehlerfrei; `software/api_firmen_pc/` vollständig unverändert.
- Anhand von Referenzdaten nachgewiesen:
  - Reproduzierbares Replay eingefrorener Antworten des 10-Dokumente-Laufs `software/runs/20261118T135848Z-6d63ef6c` gegen den Basisbericht `software/testframework/ergebnisse/20261118T161201Z-b25fd46d` ($R = 620$ Felder): `vlm` $R_{\mathrm{exact}}$ $66{,}77\,\% \to \mathbf{72{,}90\,\%}$ ($414 \to 452$, `name_swapped` $8 \to 2$, unscharfe `id==org`/`org==name`-Versätze $8 \to 0$ bzw. $7 \to 0$); `ocr_vlm` $R_{\mathrm{exact}}$ $56{,}13\,\% \to \mathbf{64{,}19\,\%}$ ($348 \to 398$, `name_swapped` $10 \to 2$, unscharfe `id==org` $8 \to 0$); `ocr_llm` $R_{\mathrm{exact}}$ $57{,}58\,\% \to \mathbf{59{,}68\,\%}$ ($357 \to 370$, technische Erfolgsrate $0{,}95 \to 1{,}00$ durch Behebung des Evidenzfehlers auf Folgeseite 2 eines Dokuments); `paddle_llm` unverändert $65{,}16\,\%$ ($404$, $0$ Regressionen). Deterministisches `docling`-Replay auf `20261118T122048Z-a161ca63`: $2/2$ Seiten, $18/18$ Einträge regressionsfrei.
  - Gezielter Live-GPU-Lauf (`20261120T110139Z-6c04f932` auf RTX 4090 mit Qwen3-VL-8B-Instruct im aktuellen `v28`-Schema auf `140829.pdf`, $R=72$): $4/4$ Seiten `parse_status=valid`; `vlm` $36/72$ exakt ($50{,}00\,\%$ vs. $33/72$ Basis), `ocr_vlm` $41/72$ exakt ($56{,}94\,\%$, $0$ fehlend); `id_is_org=0`, `org_is_name=0` bei beiden Verfahren.
- Offen:
  - Gesamtlauf über alle 10 Referenz-PDFs mit neuem `v28`-VLM-Prompt/-Schema steht noch aus (im Replay wurden eingefrorene `v27`-Modellantworten nachverarbeitet; der Live-GPU-Nachweis mit `v28` erfolgte stichprobenartig auf `140829.pdf`).

### Vergleichbare Qwen3-8B-Profile für Text und Bild (20.11.)

- Implementiert und als Standard der lokalen CMD-Starter eingerichtet:
  `benchmark-8b.yaml` sowie `benchmark-four-8b.yaml` und
  `benchmark-five-8b.yaml`. `ocr_llm` und `paddle_llm` verwenden Qwen3-8B
  mit deaktiviertem Thinking-Modus. `vlm` und `ocr_vlm` verwenden Qwen3-VL-8B-Instruct.
  Beide Sprachdecoder laufen mit LLM.int8, CUDA, SDPA mit wiederholten KV-Köpfen
  und Greedy-Decoding. Die Checkpoints unterscheiden sich in Training und
  Eingabemodalität. Das frühere 4B-Text-/8B-Bildprofil und das feste
  4B-Hauptprofil sind explizit wählbar.
- Geprüft: 1.103 lokale Pytest-Tests sowie beide CMD-Eingabeprüfungen erfolgreich.
  Im GPU-Lauf `20261120T101630Z-b292ab84` haben alle vier Modellverfahren beide
  Seiten derselben PDF mit gültigen Antworten verarbeitet. Qwen3-8B belegt
  8,79 GiB und Qwen3-VL-8B-Instruct 9,86 GiB Modellspeicher auf CUDA.
- Anhand von Referenzdaten gemessen: Vergleichsreport
  `software/testframework/ergebnisse/20261120T103938Z-0ba0b9a2/report.html`.
  Je 72 bewertbare Referenzfelder, davon exakt 39 bei `ocr_llm`, 44 bei
  `paddle_llm`, 36 bei `vlm` und 35 bei `ocr_vlm`. Die Stichprobe umfasst
  eine PDF und dient der Funktionsprüfung.

### Dokumentweite Spaltenzuordnung auf PDF-Folgeseiten (18.11., abgeschlossen und verifiziert)

- Auftrag: Fertigstellung und Absicherung der dokumentweiten Spaltenzuordnung auf
  headerlosen PDF-Folgeseiten über alle fünf strukturierten Verfahren (`ocr_llm`,
  `paddle_llm`, `docling`, `vlm`, `ocr_vlm`) inkl. Audit und Bereinigung der
  durch ein Nutzungslimit unterbrochenen Vorarbeiten der vorherigen Sitzung.
- Audit der Vorarbeiten:
  - Saubere Architekturbausteine übernommen (`column_context.native_table_geometry`,
    `column_context.ruled_row_boxes`, `column_context.project_bands`,
    `structured_mapping.ruled_ocr_rows`, `vlm_cells`-Signaturspaltenprüfung und
    Ablehnung verkürzter `identity_headers`, `unlimited_assignment`-Zeilenerhalt
    auf geerbten Seiten). Temporäre Testordner `software/data/tc18*` und
    `software/data/continuation-audit-20261118/tests1` bereinigt.
  - Sechs unfertige bzw. regressionsverursachende Stellen der abgebrochenen Sitzung
    behoben: (1) `ocr_layout.table_line_groups` gruppiert vollständige Tesseract-
    Zeilengruppen mit `0,004` Linientoleranz statt einzelner Wörter; (2)
    `structure_assignment.document_bands` bewahrt die linke Toleranz `-0,012` auf
    geerbten `column_intervals` und kappt aktuelle Bänder rechts an der physischen
    Spaltengrenze, `box_in_band` unterstützt proportionale Teilspannen in
    spaltenübergreifend verschmolzenen `row_transcript`-Boxen, `complete_observed_cells`
    erlaubt `0,006` Linientoleranz; (3) `models.LocalModel.extract` entfernt die
    kontraproduktive `current_row_boxes_xyxy`-/Null-Header-Übergabe im VLM-Prompt,
    die bei Qwen3-VL auf Folgeseiten zu `participants: []` führte, und übergibt
    eine kompakte Strukturrepräsentation (`source_page`, `physical_columns`,
    `physical_column_count`, `instruction`); (4) `models.complete_ocr_mapped_columns`,
    `column_headers.field_roles` und `unlimited_assignment.header_fields` verhindern
    Spaltenverschiebungen in `ocr_llm` bei leeren `personnel_number`-Zellen und
    erkennen unscharfe Überschriften; (5) `structured_mapping._apply_stage2_geometry_fallback`
    trennt vertikal benachbarte handschriftliche Zeilen bei horizontalem
    Spaltenkonflikt (`x_conflict`); (6) `vlm_cells.parse_visual_response` verhindert
    die Übernahme verschobener Namensbestandteile als `department` bei kombinierter
    Namensspalte und ergänzt auf geerbten `ocr_vlm`-Folgeseiten fehlende Skalarfelder
    (`None`) aus aktuellen nativen OCR-Zellen.
- HTML-Diagnose: `report.py` (`report.html` und `document_column_mappings.csv`),
  `detail_report.py` (`details.html`) und `error_report.py` (`extraction_errors.html`)
  weisen pro PDF-Seite verwendete Spaltenzuordnung, Herkunft/Status, zugeordnete
  Felder (`assigned_fields`) und fehlgeschlagene Zuordnungen samt Begründung
  (`failed_assignments`) aus.
- Getestet und anhand von Referenzdaten nachgewiesen:
  - **1.100 lokale Pytest-Tests bestanden (141,81 s)** inkl. vier neuer gezielter
    Regressionen in `software/tests/test_column_continuation_audit.py` (insgesamt
    39 Tests in dieser Datei) und **51 API-Tests bestanden (14,49 s)**; `ruff check`
    fehlerfrei; `software/api_firmen_pc/` vollständig unverändert.
  - Reproduzierbarer Vorher-Nachher-Nachweis auf `140829.pdf` (Läufe
    `20261118T121320Z-ed8f9224` und `20261118T122048Z-a161ca63`, Auswertungen
    `20261118T121755Z-57a0a3fb` und `20261118T122249Z-09ff6d57`, getrennt nach
    Seite 1 mit $R=36$ und headerloser Folgeseite 2 mit $R=36$):
    Seite 1 bleibt bei allen fünf Verfahren ohne Regression unverändert
    ($R_{\mathrm{exact}}$ zwischen $75{,}00\,\%$ und $83{,}33\,\%$, $0$ fehlende Felder).
    Auf Folgeseite 2 steigt $R_{\mathrm{exact}}$ bei `ocr_vlm` von $0{,}00\,\%$ ($D=0$,
    $36$ fehlend) auf **$36{,}11\,\%$** ($13$ exakt, $14$ abweichend, $9$ fehlend
    [unbedruckte ID-Spalte], $D=27$), bei `paddle_llm` von $27{,}78\,\%$ (bzw.
    $13{,}89\,\%$ nach dem ChatGPT-Abbruch mit $25$ fehlenden Feldern) auf
    **$30{,}56\,\%$** ($11$ exakt, $15$ abweichend, $10$ fehlend, $D=26$), bei
    `vlm` von $0{,}00\,\%$ ($D=0$, $36$ fehlend) auf **$11{,}11\,\%$** ($4$ exakt,
    $14$ abweichend, $18$ fehlend, $D=18$), bei `ocr_llm` von $0{,}00\,\%$ ($D=8$,
    $28$ fehlend) auf **$5{,}56\,\%$** ($2$ exakt, $21$ abweichend, $13$ fehlend,
    $D=23$), und bei `docling` sinken die fehlenden Felder auf Folgeseite 2 von
    $17$ (bzw. $13$) auf **$10$** ($D=26$, alle $9/9$ Personen erkannt).
  - Über den gesamten 10-Dokumente-Benchmark ($R=620$, Seite 1 vs. Folgeseite 2)
    sinken die fehlenden Felder auf Folgeseiten (Seite 2) bei `ocr_llm` von
    $106 \to 74$, bei `paddle_llm` von $85 \to 72$ ($R_{\mathrm{exact}}$ Seite 2:
    $46{,}13\,\% \to 48{,}24\,\%$), bei `vlm` von $188 \to 170$ ($R_{\mathrm{exact}}$
    Seite 2: $25{,}72\,\% \to 27{,}17\,\%$) und bei `ocr_vlm` von $135 \to 115$
    ($R_{\mathrm{exact}}$ Seite 2: $39{,}44\,\% \to 42{,}86\,\%$).

### Größeres lokales VLM für neue CMD-Läufe (18.11., eingerichtet und funktionsgeprüft)

- Auftrag: bisheriges VLM eine Modellgröße größer einbauen. Implementiert und
  aktiv konfiguriert: Qwen3-VL-8B-Instruct, feste Revision
  `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`, eigener Ordner
  `software/models/qwen3-vl-8b`. Lokales Testframework und Vierer-/Fünferstarter
  wählen neue separate `benchmark[-four/-five]-vlm8b.yaml`-Profile. Das feste
  4B-Hauptprofil und alte Vierer-/Fünferprofile bleiben unverändert verfügbar.
- 16-GiB-GPU: vorhandene LLM.int8-Integration auf lokale VLM-Sprachschichten
  erweitert; `visual` und `lm_head` bleiben BF16. Feste CUDA-Zuordnung ohne
  CPU-Offload, 11-GiB-Budget plus bestehende 2-GiB-Reserve. Beide Bildverfahren
  teilen exakt dieselbe Konfiguration. Textmodell, Prompt-/Bild-/Tokenbudgets,
  Evaluationslogik und Referenzdaten unverändert; API-Konfiguration unberührt.
- Geprüft: 25 GPU-/Konfigurationstests und alle 1.091 lokalen Tests erfolgreich
  (150,45 s), 51 API-Tests (12,68 s), Ruff/Diff-Check erfolgreich. API-Tests
  benötigen ihren eigenen Interpreter und temporäre Fixtures außerhalb des
  Repositories; ein Testaufruf mit Repo-Basetemp triggert erwartbar dessen
  Credential-Dateipfadschutz, keine Änderung an diesem Schutz. Echter 4B-int8-Kompatibilitätslauf
  lädt auf CUDA und erzeugt zwei gültige Bildantworten; 252 quantisierte
  Sprachschichten, Bildencoder/Ausgabekopf nachweislich BF16, 4,88 GiB Gewichte.
  Dies beweist noch keine 8B-Hardware-/Extraktionsqualität. Ein exakter Treffer
  von zwei einfachen synthetischen Transkriptionen im 4B-Vorabtest; keine
  nachträgliche Änderung der strengen Feldbewertung.
- Nachgewiesen: 17.534.339.512 Bytes Originalgewichte vollständig heruntergeladen,
  alle 15 Modelldateien SHA-256-verifiziert. Echter 8B-GPU-Smoke erfolgreich:
  alle Parameter auf CUDA, 252 quantisierte Sprachschichten, Bildencoder und
  Ausgabekopf BF16; Gewichte 9,86 GiB, Peak-Allokation 10,66 GiB, reserviert
  11,04 GiB. Zwei synthetische Bildanfragen erzeugen gültige, nicht abgeschnittene
  JSON-Antworten; ein exakter Texttreffer von zwei. Reiner Funktionsnachweis,
  kein belegter Qualitätsgewinn auf Referenz-PDFs. Modell danach entladen.
  Nachweise in `software/data/vlm8b-20261118/smoke-proof.json`.
  Downloaderweiterung hf-xet 1.8.0 ausschließlich isoliert unter diesem
  Diagnoseordner, keine Änderung an uv.lock/pyproject/Inferenzumgebung.
  Netzfreigabe durch automatisches Review für öffentliche Modellgewichte,
  keine Dokumentübertragung. 7.567 geschützte Dateien hashgleich.
  Neue Qualitätswerte benötigen einen neuen Extraktionslauf; keine historischen
  HTML-Dateien umgeschrieben. Dokumentation in GPU-Anleitung und beiden lokalen
  READMEs aktualisiert. Vorhandene fremde Änderungen/PDF-Löschungen erhalten.
  Offen/nächster Schritt: neuer Referenzlauf, z.B.
  `software/start_testframework_5.cmd --documents 3`; alle normalen lokalen
  Testframework-Starter verwenden jetzt das größere VLM. Kein vollständiger
  Referenzvergleich oder HTR-Qualitätsgewinn behauptet. Historische Berichte
  bleiben Ergebnisse ihrer eingefrorenen Modelle.

### Handschrift vs. Maschinenschrift: detaillierte Feldanalyse (18.11., abgeschlossen)

- Auftrag: Qualität, Feldverteilung und Fehler nach h/m/g vergleichen, mit
  unabhängiger Dokumentbasis, Filtern und vorhandenen Bewertungsfunktionen.
- Implementiert: `schriftart_report.analyse_fields` projiziert eingefrorene
  Originalrollen-Feldvektoren über vorhandene `document_availability.project`,
  `scores`, `sum_counts` und Feldstatuszähler. Identische GT zwischen Verfahren
  wird geprüft, einmal gezählt; fehlende Teilnehmer behalten sämtliche FN.
  Matching/Normalisierung/Metrikformeln und Extraktion bleiben unverändert.
- Neue `schriftart_analysis_report.py` erzeugt automatisch
  `handschrift_maschinenschrift.html`, JSON und CSV bei neuen wissenschaftlichen
  Analysen (Analyseversion v9, bestehende Metrikversion v9). Verlinkt aus
  Gesamt-/Standard-/Fehler-/Dokument-/Validitätsbericht. Fünf Filter: Verfahren,
  Feldtyp, Referenzdokument/Kurs, Teilnehmer-Schriftart, Bewertungsgrundlage.
  Tabellen und SVGs zeigen R-Verteilung, E/W/M, Coverage, Exact Recall, bestehende
  bedingte Ähnlichkeit, unklare Zuordnung sowie absolute Fehler, gruppeninterne
  Raten und Anteile aller Fehler mit festen Nennern einschließlich g/unknown.
- Annotation weiterhin nur pro Teilnehmer, keine feldgenaue Handschrift-GT.
  g und unbekannt getrennt, Signatur kein Textfeld. M zusätzlich in völlig
  fehlende Endwerte und vorhandene, nicht nutzbare Endwerte aufgeteilt; dies
  ändert keinen Score. Extras bleiben ohne Schriftart, vollständig global P/FP.
  Dokumentfilter niemals aus Modellposition: einzelnes Kurs-PDF oder bestehende
  unabhängige Lokalisierung, sonst Kursgruppe mit ungeprüfter PDF-Zuordnung.
- Referenznachweis ohne neue Inferenz in neuen Ausgabeverzeichnissen unter
  `software/testframework/ergebnisse/handschrift-maschinenschrift-20261118-*`:
  `aktuell`: drei PDFs/47 Personen/188 Felder, h16/m31; `zehn-pdfs`: zehn PDFs/
  155 Personen/620 Felder, h44/m111; `docling`: eigene ältere Datenbasis,
  ein PDF/18 Personen/72 Felder, sämtliche Schriftarten unklassifiziert.
  Kein Zusammenführen inkompatibler Läufe und keine erfundenen Docling-Nullwerte.
- Alle bisherigen `metrics.json` und Übersichten aller fünf Matchingansichten
  exakt erhalten; 4.077 geschützte historische Dateien hashgleich. Gesicherte
  Matching-/Metrik-/Feldentscheidungs-/Dokumentverfügbarkeitsquellen unverändert.
  Private Nachweise unter `software/data/handwriting-analysis-20261118/`.
- Getestet: 13 neue Regressionen, 1.086 lokale Tests (223,64 s), 51 API-Tests
  (21,28 s); die 13 neuen Tests nach reinem HTML-Breitenfix erneut erfolgreich
  (2,63 s). Reale HTML-/Skript-/Link-/Zählerprüfung und Sichtprüfung siehe Protokoll.
- Grenzen/offen: im Dreidokumentlauf keine unabhängigen Originalfeldprüfungen;
  im Zehn-PDF-Lauf R_doc=86 ausschließlich m, 13 lesbare Referenzkonflikte;
  im Docling-Lauf R_doc=30 ohne Schriftart. Keine unabhängige h-Dokumentbasis,
  keine g-Referenzdaten und keine nachträglich erfundenen Feldlabels. Für belastbare
  HTR-Schlussfolgerungen unabhängige, möglichst doppelte Feld-/Originalannotation
  und vergleichbare Dokumentbasis ergänzen. Keine GT-/Konfigurations-/LaTeX-
  Änderungen, keine Inferenz; vorhandene Änderungen/PDF-Löschungen erhalten.

### PDF-Anzahl und Zufallsauswahl beim CMD-Start (17.11., abgeschlossen)

- Auftrag: Testframework per CMD einfach auf eine zufällige Anzahl PDFs begrenzen,
  z.B. drei Dokumente, ohne Originale zu verschieben/löschen.
- Implementiert: gemeinsame `document_sampling.py` erzeugt einmalig eine
  SHA-256-basierte PDF-Auswahl mit gespeichertem Seed; alle Verfahren erhalten
  dieselben vollständigen Dokumente. Nur ausgewählte PDFs werden geöffnet und
  gerendert; alle Seiten bleiben enthalten. Identische Kopien zählen als ein
  Inhalt, ihre Aliasnamen bleiben für bestehende Kursmehrdeutigkeitsprüfungen
  erhalten. Keine Metrik-/Matching-/Modelländerung.
- Aktiv: `start_testframework.cmd` fragt nach Anzahl, damit auch die Vierer-/
  Fünfer-Wrapper. Enter/alle nimmt den ganzen Bestand. `--documents 3` wählt ohne
  Frage, `--sample-seed 42` macht Auswahl wiederholbar, `--all-documents` nimmt
  alle ohne Frage. Python-CLI bleibt ohne `--prompt-documents` nicht interaktiv.
  API-CMD fragt ebenfalls; alternativ `-Documents 3 -SampleSeed 42` oder
  `-AllDocuments`, durchgereicht über vorhandenen privaten PowerShell-Starter.
- Speicherung/Resume: Auswahl, vollständiger Eingabepool mit Prüfsummen und Seed
  im Manifest, Kopie `document_sample.json` und Hinweis im HTML. Resume/Manifest
  fragt nicht erneut und lässt keinen neuen Count/Seed zu. Auch Änderungen an
  ausgeschlossenen Dateien im eingefrorenen Pool sperren Resume. `--pruefen`
  bleibt ohne Auswahlfrage. Leere stdin wird nicht als Enter interpretiert.
- Evaluation bleibt auf bestehender Kursreferenz: nicht ausgewählte Kurse fallen
  nicht in den PDF-Umfang; bei mehreren PDFs derselben Schulung bleibt deren
  vollständige Kursreferenz bestehen. Zufallsauswahl ist ein schneller Testumfang,
  keine geprüfte unabhängige/stratifizierte Studienstichprobe.
- Getestet: 20 neue lokale und drei neue API-Starterregressionen; 1.073 lokale
  Tests (125,51 s), 51 API-Tests (12,24 s), 95 gezielte Tests (15,14 s), Ruff und
  Diff-Check erfolgreich. Echter CMD-Fünferstarter mit `--help` geprüft; echte
  PowerShell-Parameterbindung ohne API-/Credential-Aufruf geprüft. Am vorhandenen
  Bestand Auswahl/Rendering von drei aus zehn PDFs mit sechs Seiten und Seed 42
  nachgewiesen, alle Originalhashes gleich; keine neue Modellinferenz.
- Dateien: neue `software/verarbeitung/src/participant_bench/document_sampling.py`,
  `software/tests/test_document_sampling.py` und
  `software/api_firmen_pc/tests/test_document_sampling_start.py`; angepasst:
  `pdf.py`, `runner.py`, `roster_benchmark/{runner,cli,evaluation,scientific}.py`,
  lokaler Basis-CMD-Starter, API-CMD/PowerShell-Starter und beide Framework-READMEs.
  Private Vorschau unter `software/data/document-sampling-20261117/`.
  Bestehende Änderungen, historische Berichte/GT und PDF-Löschungen erhalten.
  Offen: kein vollständiger Modelllauf mit Teilmenge gestartet; nächster Schritt
  ist ein normaler CMD-Start und Eingabe der gewünschten Anzahl.

### Wissenschaftliche Validität und Bachelorarbeit (17.11., abgeschlossen)

- Auftrag: vorhandene Evaluation kritisch mit geeigneten Document-AI-Benchmarks
  abgleichen, Lücken schlank ergänzen, HTML und LaTeX synchronisieren. Vorhandene
  uncommittete Änderungen und sieben PDF-Löschungen erhalten; keine Extraktions-
  logik, Referenzwerte oder historischen Versuchsergebnisse verändert.
- Bereits vorhanden: gemeinsame Snapshots/Normalisierung, fünf Matchingansichten,
  fünf Feldstatus, Legacy-Soft-F1, bedingtes Ähnlichkeitsmittel, h/m/g-Gruppen,
  dokumentbasierte Teilmenge, Signaturausschlüsse und zahlreiche Effizienzmessungen.
- Neu implementiert: `roster_benchmark/scientific_validity.py` mit optionaler
  ANLS-Feldadaption (Distanz <0,5, Gleichheit 0, fehlend/ungültig 0, Nenner R),
  Dreifeld-Zeilenkonsistenz aus vorhandenem strikten Identitätskriterium und
  Originalrollen, festen Seitenstrata und mehreren Ursachenachsen je Fehler.
  Bestehende `scores`, `sum_counts`, `aggregate_participants`, Feldgutschriften
  und Matchingentscheidungen wiederverwendet; keine neue Levenshteinimplementierung.
- Seitenprotokoll: unabhängige Originalrollen first/continuation, Headerpräsenz,
  optionale Qualität und Referenzlokalisierung; Bindung an Snapshot/PDFs,
  Originalhash, Autor/Datum/Beleg. Fehlende Referenzpersonen bleiben ihrer Gruppe
  zugeordnet, unlokalisierte bleiben unknown. Extras behalten globale FP-/P-
  Beiträge; gruppenspezifisches F1 ausdrücklich auf GT-Paare bedingt.
- `scientific_validity_report.py` erzeugt `validity.html`, Feld-/Zeilen-/Ursachen-
  CSVs und JSON, verlinkt bestehende Reports und erhält die sortierbare Haupttabelle
  als erste Tabelle. Filter nach Verfahren, Dokument, Seite, Feld und Ursache.
  OCR-Rohtext nur separate Textauffindbarkeit unabhängig lesbarer Originalwerte
  mit Wortgrenzen; ohne vollständiges Seitentranskript keine CER/WER.
- Effizienz: `scientific_efficiency.py` ergänzt strikte JSON-Syntax, gespeicherte
  Schemaentscheidungen, Dokumentseitenzeiten und wiederholte Seitenversuche;
  keine erfundenen Modell-Retries/Cold-/Warm-Starts. Native Struktur-JSONs zählen
  nicht als generative Antworten, doppelte Assignment-Ablage einmal. Bestehende
  Load-/Warm-up-/Cache-/GPU-Messungen bleiben Quelllaufbeobachtungen.
- Aktiv: Analyseversion aktuell v9 (Schriftartanalyse oben), Metrikversion v9 unverändert. Zeilen-/Ursachen-/
  Stabilitätsdiagnostik automatisch in neuen Analysen, ANLS nur `analyze --anls`,
  Seitenlabels nur `--page-annotations`. Keine neuen globalen Profilflags.
- Referenznachweis: `software/testframework/ergebnisse/wissenschaftliche-validitaet-20261117-v3/`
  auf identischen zehn PDFs/20 Seiten/155 Personen/620 Feldern je Verfahren.
  Alle bisherigen Qualitätswerte aller Matchingansichten exakt unverändert;
  4.492 geschützte Dateien hashgleich, 57 Extraktionsmodule sowie Matching/
  Metrikmodule unverändert. Keine neue Inferenz. 34 Personen auf vier unabhängig
  gesichteten Originalseiten lokalisiert: 18 first, 16 headerlose continuation;
  121 unknown. Einzelne assistierte Prüfung, keine repräsentative Doppelannotation.
  Scanqualität unbekannt, frühere Dokumentverfügbarkeitslabels unverändert.
- Wissenschaftliche Abgrenzung: kein TEDS ohne Tabellenbäume, kein Beziehungs-F1
  ohne Kanten-GT, kein OCR-CER/WER aus Kursstammdaten, keine Gleichsetzung von
  Zusatzwerten mit bewiesenen Halluzinationen oder technischer Verluststufe mit
  sicherer Dokumentlesbarkeit. ANLS-Feldadaption kein VQA-Benchmarkscore und kein F1.
- Bachelorarbeit: Kapitel 02–06, Abkürzungsverzeichnis, verifizierte BibTeX-Datei,
  README und BUILDSTATUS ergänzt. Fünf neue geprüfte Primärquellen DUE, DocVQA,
  ST-VQA, OCRBench, PubTabNet; Donut/Docling/FUNSD weiterverwendet, Zotero-Export
  unverändert. Falschen Bootstrap-Beleg am Matching entfernt, unbelegte Garantien
  und Überlegenheitsbehauptungen eingeschränkt. Nur gemessene Diagnosen berichtet.
- Getestet: 1.053 lokale Tests (122,20 s), 48 API-Tests (11,84 s), 27 neue
  Regressionen (zuletzt 1,76 s), 45 gezielte Score-/HTML-Regressionen (3,25 s).
  58 HTML-Dateien, 16.367 lokale Links, 55 JS-/CSP-Prüfungen, 1 UI-JSON-Block,
  Originalhashes und Zähler erfolgreich. Fünf kombinierte Filter in Node geprüft.
  Hauptansicht der Zusatzseite in Edge headless gerendert und visuell geprüft.
- LaTeX: 81 Seiten, 41 zitierte Einträge, keine doppelten BibTeX-Schlüssel,
  keine unaufgelösten Zitate/Referenzen, keine Overfull-/Underfull-Boxen. Bekannter
  epstopdf-Hinweis zu deaktiviertem Shell-Escape. Neue relevante Seiten und
  Gesamtübersicht gerendert/gesichtet; Build-PDF auch nach `bachelorarbeit/thesis.pdf`
  kopiert. TinyTeX und Edge benötigen für Windows-Unterprozesse/Pfadauflösung
  erweiterten Zugriff; automatischer Review hat beide lokalen Prüfungen zugelassen.
- Dokumentation: `software/docs/scientific-validity.md`, wissenschaftlicher
  Einstieg, Framework-README und diese Übergabe. Private Prüfartefakte unter
  `software/data/scientific-validity-20261117/`. Offen: weitere unabhängige
  Lokalisierung/Dokumentprüfung, h/m/g-Annotation, Zweitannotation, unberührte
  Testdaten, vollständige OCR-Transkripte und kontrollierte Zeit-/VRAM-Studien.

### Dokumentbezogene Ursachen fehlender Felder (17.11., abgeschlossen)

- Auftrag: Referenzfehler/fehlenden Dokumentinhalt von Extraktions- und
  Zuordnungsverlusten unterscheiden; neue HTML-Seite, unabhängige Originalprüfung,
  manuelle Annotation und separat bedingte Qualitätswerte, ohne alte Scores zu
  verändern. Ausgangsvergleich `20261117T083640Z-316aced8`.
- Implementiert: `roster_benchmark/document_availability.py` validiert methoden-
  unabhängige Feldannotation mit Referenzsnapshot-/PDF-Bindung, unabhängiger
  Personenprüfung, Originaltranskript, ISO-Datum/Autor/Prüfmethode und Seiten-
  protokoll. Abwesenheit benötigt alle Originalseiten des Kurses. Fehlende
  Modell-/OCR-Werte setzen keine Verfügbarkeit. Geprüfte PDF-Pfade dürfen lokal
  verlagert sein, aber nur bei identischer SHA-256. Netzwerkpfade gesperrt.
- Bestehende `field_counts`, `scores`, Matching, Feld-Audit, `diagnose_field` und
  `field_trace` verwendet. Zusatzqualität projiziert ausschließlich unabhängig
  lesbare und referenzgleiche Felder auf unveränderte Paarungen. Ungeprüfte Fälle,
  Extras und False Positives bleiben in den bisherigen globalen Metriken.
  Teilmengen-Precision/F1 ausdrücklich auf GT-Paare bedingt; keine neue Gesamtnote.
- Neue `missing_fields_report.py`: filterbare Seite „Ursachen fehlender Felder“,
  GT-/Original-/Modellwerte, Beleglage, Stage-/OCR-Belege, GT-Schriftart,
  verifizierte Original-PDFs/-Seiten/-Ausschnitte und lokale Entwürfe mit JSON-
  Import/-Export. Entwürfe ändern keine eingefrorenen Werte. Python übernimmt sie
  über `analyze --document-annotations DATEI --report ALT --output NEU`.
  Automatisch in neuen wissenschaftlichen Berichten; Analyseversion v7,
  Metrikversion v9 unverändert. Direktes VLM hat ausdrücklich kein vorgeschaltetes
  OCR. Positions-OCR ist getrennt und kein Beweis einer VLM-Eingabeauslassung.
- Wissenschaftliche Grenzen: Niedrige Matchingähnlichkeit allein ist keine
  kausale Matchingdiagnose; häufige gleiche Organisationswerte beweisen keine
  Verwechslung. Technische Mapping-/Validierungsereignisse bleiben von einer
  tatsächlich im Dokument vorhandenen korrekten Feldinformation getrennt.
  Einzelne assistierte Sichtprüfung ist kein doppelt annotiertes Goldset und
  keine repräsentative Leistungsschätzung.
- Reale Teilprüfung: 10 PDFs / 20 Seiten, 155 Referenzpersonen, 620 erwartete
  Felder pro Methode. Zwei PDFs unabhängig von Feldvorhersagen visuell geprüft:
  99 lesbare Werte, davon 13 anders als die Referenz; 9 leere Personalnummern-
  felder, 1 unklarer Zeichenabschluss, 511 ungeprüfte Felder. 108 belastbar
  klassifizierte Sichtbefunde; bedingte lesbare Referenzteilmenge R_doc=86.
  Diese Auswahl betrifft gedruckte Stammdaten; daraus keine Handschrift-
  Gesamtqualität/Rangfolge ableiten. Unleserlichkeit bislang nicht eigenständig
  mit einem verlässlichen Feldlabel nachgewiesen.
- VLM: von 208 fehlenden Feldbeiträgen 9 Abwesenheit im Original, 32 belegte
  Mapping-/Validierungsübergänge (keine automatische Dokumentlesbarkeitsbehauptung),
  1 Zuordnungshinweis und 166 unbekannt. Weitere Verfahren im neuen Report mit
  derselben Referenzgrundlage und je Ursache aggregiert.
- Docling: ältere Auswertung nur ein PDF / 72 Referenzfelder. Namenssuche auf
  Nutzerhinweis fand die bytegenau passende Archivkopie unter
  `software/data/structure-real-20261102/pdfs/140829.pdf`. Die Datei am damals
  gespeicherten Pfad ist inzwischen anders. Beide Archivseiten separat geprüft;
  16/18 alte Referenzzeilen anders sortiert. Sichtbefunde nach eindeutigem
  Vollname+ID-Anker an alte Zeilen/PDF-Prüfsumme neu gebunden. Kein Matching der
  Modellausgaben geändert. Dort 44 geprüfte, 30 lesbare referenzgleiche Felder;
  5 lesbare Referenzabweichungen und 9 leere IDs. Von 17 fehlenden Docling-Feldern
  8 dokumentbedingt, 8 unbekannt, 1 Referenz-/Matchinghinweis. Alte fehlende
  Schriftartlabels bleiben nicht klassifiziert; separate Datenbasis, kein Pooling.
- Ausgabe: `software/testframework/ergebnisse/ursachen-fehlender-felder-20261117-v4/`
  und `software/testframework/ergebnisse/ursachen-fehlender-felder-docling-20261117-v3/`.
  Alle bisherigen Qualitätswerte im Hauptvergleich exakt gleich; alle gemeinsam
  vorhandenen Werte des älteren v5-Docling-Berichts gleich. Bestehende v9-Diagnose-
  zähler kommen separat hinzu. Kein neuer Modell-/OCR-Aufruf. 2.932 historische,
  Quell-, Referenz- und Originaldateien hashgleich; keine GT-Datei verändert.
- Tests: **1.026 lokale Tests (122,11 s)** und **48 API-Tests (12,37 s)** bestanden.
  30 neue Regressionen: unabhängige Labels, fehlende Originale, Normalisierung,
  feste Nenner/Extras, Ursachen, Replay, Originalversion/-pfad und Browserfilter/
  JSON-Entwürfe mit Import/Export ohne Neuberechnung. 68 HTML-Dateien, 18.280 lokale
  Links, 62 Skripte/CSP-Hashes, 2 UI-JSON-Blöcke, PDF-Hashes und Zähler geprüft.
  Ruff und Diff-Check bestanden. Früherer Manifest-Einstieg ohne document_id
  rückwärtskompatibel über source_sha256/Originalseiten erkannt. Browser-
  Sichtabnahme offen; Originalseiten und ausgewählte Originalausschnitte visuell
  geprüft. Private Protokolle unter `software/data/document-causes-20261117/`.
- Dokumentation: `software/docs/document-availability.md`, wissenschaftlicher
  Einstieg, Framework-README und Übergabe. Vorgefundene Änderungen und PDF-
  Löschungen erhalten. Nächster Schritt: übrige 512 ungeprüfte/unklare Felder im
  Original prüfen und exportierte Annotation in neuem Report übernehmen;
  idealerweise unabhängige Zweitprüfung der assistierten Sichtbefunde.

### Vorausgesetzte Signaturspalte und bildbasierte Zellprüfung (16.11., abgeschlossen)

- Auftrag: Unterschriftenspalte voraussetzen, Position anhand Überschrift/
  Tabellengeometrie bestimmen und nur auf kompatible Folgeseiten derselben PDF
  übertragen; reine Präsenz statt Transkription, sichere Leerzellen außerhalb
  der Referenz ausschließen und unsichere Fälle manuell prüfen.
- Implementiert: `rules.signature_columns` verwendet vorhandene
  `column_context`-Diagnosen und `with_table_columns`. Textpräfix-Kompatibilität
  beweist keine hintere Signaturspalte. Andere PDFs, falsche Seitenfolge,
  fehlende/geänderte Geometrie und Kollisionen mit Textspalten sperren Übernahme.
- Gemeinsame `inspect_signature_cells` nach strukturierter Extraktion/Zuweisung
  für alle Verfahren. Präsenzbefund nur aus Zellpixeln; vorhandene OpenCV-
  Parameter unverändert. Negative Befunde erfordern gemessene Zeilengrenzen oder
  explizite ganze Zeilenboxen und alle Signaturzellen leer. Tinte, geschätzte/
  interpolierte/überlappende Zeilen und widersprüchliche Befunde bleiben unsicher.
  Teilnehmertexte und Teilnehmerboxen bleiben unverändert; Matching unverändert.
  Horizontale Grenzlinien müssen Text- und Signaturspalten durchlaufen; ein langer
  Signaturstrich allein darf den Zellbereich nicht verkürzen oder gelöscht werden.
- Optionaler VLM-Präsenzaufruf erhält nur bekannte Signaturzellen mit Kontext;
  keine separate Existenzfrage und keine zusätzliche Zeilenlokalisierung im
  neuen Zellmodus. Ohne verlässliche Zellen kein Präsenzaufruf. Legacy-
  Antwortschema bleibt kompatibel; `field_located`/`no_field` meint Lokalisierung.
  Prompt-/Cache-Version `signature-detail-v4-assumed-column-presence`.
- Aktiv: automatische Zellprüfung in neuen strukturierten Läufen, auch bei
  Backend opencv. Vorhandener Ausschluss weiterhin nach Matching; Referenzpersonen
  immer regulär bewertet. Alte Vergleiche/Extraktionen werden weder verändert
  noch bei `compare` stillschweigend anhand neuer Pixelbefunde neu interpretiert.
- Rohbelege: `signature_column_mapping`, `signature_column_context` und
  `signature_cell_checks` mit Zeilenbasis, einzelnen Boxen, Bildbefunden und
  Widersprüchen. Gemeinsames `evaluation_evidence`/`page_predictions` übernimmt
  diese in die bestehende Ausschlussentscheidung. Keine parallelen Metriken.
- HTML: bestehende Ausschluss-/Prüflisten zeigen vorausgesetzte Spalte,
  Zeilenbeleg und geprüfte Zellanzahl; Originalzellen direkt verlinkt. Signaturen
  bleiben ausschließlich Präsenzbefunde, kein fünftes Textfeld und keine
  Zeichenbewertung. Bestehende vier Textfelder und Exact-/Levenshtein-Regeln
  unverändert; zusätzliche Signatur-Konfusionsmatrix weiterhin getrennt.
- Getestet: **996 lokale Tests (122,78 s)**, 99 gezielte Tests (9,23 s),
  **48 API-Tests (12,89 s)** bestanden. 23 neue Regressionen in
  `software/tests/test_signature_columns.py`; vorhandene Signatur-/API-Fixtures
  mit tatsächlich lokalisierten synthetischen Zellen statt unbelegter Leerbilder
  aktualisiert. Ruff und abschließender Diff-Check bestanden. Zusätzliche
  69 gezielte Signaturtests (4,95 s) bestätigen den Strich-Grenzfall.
- Synthetischer Nachweis unter
  `software/data/signature-column-20261116/synthetischer-nachweis-v2/comparison/`:
  Standardvergleich schließt 2 Zusatzzeilen aus, 0 zusätzliche Teilnehmer/P-
  Beiträge; 1 fehlende Referenzperson mit 4 erwarteten Feldern bleibt vollständig
  negativ. Wissenschaftliche Best-Fit-Ansicht behält ihre eigenen unveränderten
  Paarungsregeln; Audit stimmt mit deren Zählern überein. 6 HTML-Dateien,
  117 lokale Links, 4 Skripte/CSP-Hashes und Zähler geprüft. Ausschließlich
  synthetisch; kein empirischer Nachweis realer Ausschlussgüte.
- Dokumentiert: `software/docs/signatur-referenzbewertung.md`, Framework-README
  und Übergabe. Keine Ground-Truth-Daten oder historischen Ergebnisse geändert.
  Vorgefundene Bachelorarbeitsänderungen und PDF-Löschungen erhalten.
- Offen: reale Fehlerraten nur mit unabhängig annotierten Entwicklungszellen
  nachweisbar; keine kalibrierte Wahrscheinlichkeit erfunden. Visuelle
  Browserabnahme mangels Anbindung weiterhin offen.

### Referenzbasierte Teilnehmerbewertung mit Signaturbelegen (16.11., abgeschlossen)

- Auftrag: Referenzpersonen immer bewerten; ungepaarte, wahrscheinlich nicht
  unterschriebene Zusatzpersonen separat ausschließen; Schreibabweichungen,
  Signaturunsicherheit und Widersprüche für die manuelle Prüfung erhalten.
- Implementiert: vorhandenes Matching bleibt unverändert. Erst danach greift
  `matching.exclude_probably_unsigned_extras`. Gemeinsame Interpretation
  gespeicherter Signaturzustände, Zellboxen und Detailprüfungen in `signatures.py`;
  `page_predictions` verwendet diese in Standardvergleich, wissenschaftlichen
  Varianten und Auswahlvergleich. Keine zweite Matching-/Metrikimplementierung.
- Ausschluss nur für ungepaarte Zusatzpersonen mit lokalisiertem negativem
  Signaturbeleg und ohne ähnliche Referenzanker. Namens-Levenshtein und
  konservative Kandidatenprüfung verwenden bestehende Funktionen/Schwellen.
  Doppelte/überlappende Zeilen, geschätzte VLM-Lokalisierung, widersprüchliche
  Detailbefunde und unbrauchbare Referenzidentitäten verhindern den Ausschluss.
- Aktiv konfiguriert: Flag in lokalen und API-Standardprofilen true. Fehlender
  Schlüssel in historischen Snapshots bleibt false. Zusätzliche Signatur-
  Modellaufrufe weiterhin standardmäßig deaktiviert. Keine neue Inferenz.
- Zähler: Roh-Ausgabedatensätze bleiben nachweisbar; bewertete Ausgaben,
  ausgeschlossene Personen und ungepaarte Prüffälle separat. Ausschlüsse liefern
  R=P=E=0. Alle erwarteten Referenzpersonen/-felder bleiben im Nenner.
  Vorher-/Nachher-Precision/F1 aus denselben gespeicherten Feldbeiträgen mit
  vorhandenem `scores`, ohne Neuzuordnung. Schriftartgruppen unverändert GT-only.
- Bericht: separate Ausschluss- und manuelle Prüflisten in bestehender
  `extraction_errors.html`, Signaturbefund/Unsicherheit, Matchingkandidaten,
  Feldprüfhinweise, Filter und vorhandene Seiten-/Crop-Links. G zeigt Ausschlüsse
  und Signaturangaben. Neue Rohartefakthashes schützen Signaturbelege im Replay.
- Referenznachweis: neuer Bericht
  `software/testframework/ergebnisse/signaturbewertung-20261116-v3/report.html`.
  Alle fünf Verfahren behalten je 46 Referenzpersonen und 184 erwartete Felder;
  sämtliche bisherige Qualitätswerte unverändert. Keine gespeicherte negative
  Signaturentscheidung, deshalb 0 Ausschlüsse. Zwei ungepaarte Ausgaben bleiben
  manuell zu prüfen; weitere Referenzfälle enthalten reguläre Prüfhinweise.
  752 historische/Quelldateien hashgleich. Private Nachweise ausschließlich in
  `software/data/signature-evaluation-20261116/`.
- Getestet: **973 lokale Tests (107,27 s)**, 100 gezielte Tests (7,52 s),
  **48 API-Tests (10,24 s)** bestanden; 28 neue Signatur-/Referenz-Regressionen.
  Ruff und Diff-Check bestanden. 21 HTML-Dateien, 3.502 lokale Links sowie
  Syntax/CSP-Hashes von 18 eingebetteten Skripten geprüft. Gespeicherte Feld-/
  Teilnehmerzähler und Fünfstatuspartitionen stimmen mit dem Report überein.
  Erster Gesamtlauf: 968 bestanden, eine veraltete DOM-Testsimulation
  fehlgeschlagen; korrigiert und um Teilnehmerfilter erweitert.
- Wissenschaftliche Grenze: keine kalibrierte Signaturwahrscheinlichkeit im
  vorhandenen Schema, daher keine neue probabilistische Schwelle. Bestehende
  OpenCV-Leerfeldschwelle an synthetischen Entwicklungsbildern geprüft; reale
  Ausschlussgüte/Fehlerraten ohne unabhängig manuell annotierte Signaturzellen
  nicht nachgewiesen. Visuelle Browserabnahme weiterhin offen.
- Dokumentation: `software/docs/signatur-referenzbewertung.md`, Framework-README,
  wissenschaftlicher Einstieg und diese Übergabe. Versionen v9/v6/Dashboard v4.
  Fremde Bachelorarbeitsänderungen und vorgefundene PDF-Löschungen erhalten.
- Nächster sinnvoller Schritt: unabhängig geprüfte Zeilen-/Signaturannotation
  auf Entwicklungsdaten; daraus reale Ausschlussfehler bestimmen. Keine
  Unterschriften oder Teilnehmeridentitäten aus fehlendem OCR-Text ableiten.

### Teilnehmerbezogene Schriftart in Ground Truth (16.11., abgeschlossen)

- Auftrag: optionale GT-Kennzeichnung h/m/g pro Teilnehmer, nicht klassifiziert
  bei fehlender Angabe, feste Matchingentscheidungen und sechs gruppierte
  Qualitätsdimensionen im bestehenden HTML-Report.
- Implementiert: GT-only `GroundTruthParticipant` und gemeinsame Annotation-
  validierung; Modell-/Extraktionsschemas unverändert. Excel-/CSV-Reader,
  Snapshot, Referenzexport/-vorlage mit XLSX-Auswahlliste, manuelle CSV-
  Datensätze, JSONL-Schema/-Vorlage und Seiten-Gruppierung erweitert.
- Gruppen aus gespeicherten Feld-/Teilnehmerzählervektoren nach vollständigem
  Matching, keine Identitätseindeutigkeit innerhalb gefilterter Teilmengen.
  Ungepaarte Ausgaben nur global plus separater Nachweis; P-/FP-/F1-Beiträge
  verschwinden nicht. Gemischte Zeilen werden nur einmal als g gezählt.
- Bericht: neuer Bereich H mit Filter, sechs Metriken, Dokumenten im Kursumfang,
  Teilnehmer-/Feldzahlen und Feldtypen; nicht klassifiziert explizit. G erhält
  GT-Schriftartfilter. Dokumentzählung behauptet keine Personenlokalisierung.
- Aktiv: Metrikversion v8, wissenschaftliche Analyse v5, Dashboard v3 mit Bereich
  H. Automatisch in neuen Vergleichen und Neuanalysen; CLI `reference-template`
  erstellt eine bearbeitbare Referenzkopie ohne Überschreiben vorhandener Dateien.
- Referenznachweis: neuer Report
  `software/testframework/ergebnisse/schriftart-20261116/report.html`, aus
  geöffnetem Vergleich `20261116T105322Z-37e601f2` ohne Inferenz neu ausgewertet.
  Bisherige Methoden-/Feld-/Coverage-/Exact-/Teilnehmerwerte unverändert.
  Alle 46 Referenzpersonen/184 Felder pro Methode bleiben mangels Annotation
  nicht klassifiziert; keine empirischen h/m/g-Ergebnisse behauptet.
  749 historische/Quelldateien hashgleich und 3.399 lokale Links geprüft.
- Getestet: **945 lokale Tests (102,85 s)**, **148 gezielte Tests (20,43 s)**,
  **48 API-Tests (10,22 s)** bestanden; 23 neue Schriftart-Regressionen.
  Ruff, Diff-Check, JS-Syntax und CSP-Hashes bestanden. Nullschlüssel bei
  Aggregation bleiben erhalten; gestreamte XLSX-Dateien mit fehlender leerer
  letzter Schriftartzelle werden in beiden Readern korrekt angenommen.
- Dokumentiert: `software/docs/schriftart.md`, wissenschaftlicher Einstieg,
  Framework-README, GT-Schema/-Vorlage und Übergabe. Private Nachweise unter
  `software/data/schriftart-20261116/`, dort auch `referenz-schriftart.xlsx`
  mit 170 GT-Personen und h/m/g-Auswahlliste, ohne erfundene Kennzeichnung.
- Offen / nächster Schritt: Referenzkopie manuell annotieren und `compare` auf
  demselben Quelllauf in neuem Ausgabeordner ausführen. `analyze` allein liest
  geänderte Excel-Zellen nicht nachträglich ein. Visuelle Browserabnahme mangels
  Anbindung offen; Kursdokumentzahlen sind keine Personenlokalisierung.
- Vorgefundene fremde Änderungen an Bachelorarbeit und gelöschte PDFs in
  `software/testframework/tmp_data/` erhalten. Keine realen GT-Werte oder
  Schriftarten geraten, keine Originalreferenz überschrieben, keine Inferenz.

### Vollständige wissenschaftliche und technische Überarbeitung der Bachelorarbeit (16.11., abgeschlossen)

- Auftrag: vollständige, konsistente und wissenschaftlich fundierte Überarbeitung
  der LaTeX-Bachelorarbeit unter `bachelorarbeit/` auf Basis des aktuellen
  Entwicklungsstands in `software/` und geprüfter wissenschaftlicher
  Originalquellen im IEEE-Stil; keine erfundenen Messwerte, fehlerfreie
  Kompilierung zu `thesis.pdf`.
- Implementiert / ausgearbeitet:
  - `bachelorarbeit/verified_sources.bib`: neun verifizierte Originalarbeiten
    ergänzt (`Jaume2019FUNSD`, `Smith2007Tesseract`, `Li2022PPOCRv3`,
    `Nassar2022TableFormer`, `Huang2022LayoutLMv3`, `Wang2024Qwen2VL`,
    `Yang2025Qwen3`, `Diaz2019Signature`, `Levenshtein1966Binary`); bestehende
    Einträge (`Kim2022Donut`, `Auer2024DoclingSelection` u. a.) ohne Duplikate
    erhalten; `references.bib` als Zotero-Exportziel unverändert.
  - `bachelorarbeit/frontmatter/`: `erklaerung.tex` (Eigenständigkeitserklärung
    und umfassende Erklärung zum Einsatz von KI-gestützten Werkzeugen für
    Brainstorming/Konzeption, Coding/Debugging/Testing,
    Auswertungs-/LaTeX-Aufbereitung und sprachliche Überarbeitung/Übersetzung),
    `kurzfassung.tex` (Deutsch), `abstract.tex` (Englisch) und
    `abkuerzungsverzeichnis.tex` (alphabetisch sortiert, alle verwendeten
    Fachabkürzungen) vollständig ausgearbeitet; Abkürzungen in Kurzfassung und
    Abstract über `\ac{...}`/`\acs{...}` direkt mit dem Abkürzungsverzeichnis
    verlinkt und vor Kapitel 1 mittels `\acresetall` in `thesis.tex`
    zurückgesetzt.
  - `bachelorarbeit/chapters/01_einleitung.tex` & `02_grundlagen.tex`:
    Praxisproblem im internen Schulungswesen der BMW Group (~6.000 historische,
    bereits manuell eingetragene BMW-Teilnehmerlisten-PDFs als Nachweis des
    angefallenen Erfassungsaufwands sowie als Referenzdatensatz für ein System,
    das künftig neu eingehende Teilnehmerlisten automatisiert überträgt; 5
    Zielfelder inkl. BMW-spezifischer Spalten `Benutzer`/`User ID` und
    `Kurzzeichen`, Sichtbarkeitsprüfung der Unterschrift ohne biometrische
    Verifikation, kein Datum, 16-GiB-VRAM- und BMW-Datenschutzrahmen), Stand der
    Technik, Forschungsfragen FF1–FF4 sowie theoretische Grundlagen (DIA/DLA,
    Hintergrundnormalisierung, OCR/HTR, TableFormer/Docling, LayoutLMv3,
    Qwen3/Qwen2-VL/Qwen3-VL, Levenshtein, CER/WER, Konfidenzkalibrierung mit
    Platt/PAVA/ECE/Brier) mit IEEE-Zitaten.
  - `bachelorarbeit/chapters/03_methodik.tex`: Forschungsdesign, Ground-Truth-
    Reflexion (manuelle Seitenreferenz vs. externe BMW-Excel-/CSV-Kursreferenz),
    Fokussierung auf die fünf ausgewählten Vergleichsverfahren aus
    `software/start_testframework_5.cmd` (`ocr_rules`, `ocr_llm`, `paddle_llm`,
    `vlm`, `ocr_vlm` in `configs/benchmark-five.yaml`), Vorverarbeitung,
    Spaltenvererbung v3, Namensaufteilung, Promptfamilie v26 (Regelmatrix
    R01–R10), mathematische Metriken v7 (inkl. bedingter mittlerer
    Levenshtein-Ähnlichkeit $S_{\mathrm{detected}} = \Sigma_s / |D|$,
    Legacy-Soft-F1, fünfstufigem Feldstatus, striktem Teilnehmer-Recall, fünf
    Matching-Ansichten, 95-%-Cluster-Bootstrap) und kausale Fehleranalyse-Taxonomie.
  - `bachelorarbeit/chapters/04_umsetzung.tex`: vollständige Systemarchitektur
    des Python-3.12-/`uv`-Frameworks (`vorverarbeitung/`, `participant_bench/`,
    `roster_benchmark/`, isolierte `*_runtime/`-Worker), zweistufige
    Orientierung (`orientation-v1-osd-ocr-comparison`), zerstörungsfreie
    Hintergrundnormalisierung (`MORPH_CLOSE` + `cv2.divide`), verlustfreies
    Beobachtungsregister, Spaltenkontext v3 mit `echo_corroboration`,
    zeilenindividuelle Namensaufteilung, `compact_assignment_rows`, Dashboard
    A–G und strikte Isolation von `software/api_firmen_pc/`.
  - `bachelorarbeit/chapters/05_ergebnisse.tex`: ausschließlich real belegte
    Entwicklungs- und Diagnoseergebnisse eingebunden (`140829.pdf` mit $R=72$,
    Dreidokumentvergleich mit $R=184$ inkl. Metrikversion v7 und Feldstatus v6,
    Zehndokument-Audit mit $R=620$ und Input-Kompaktierung, reale Laufzeit- und
    VRAM-Messungen); ausstehende Pilot-/Testläufe und empirische Euro-Prozesskosten
    explizit als `\TODO{...}`-Platzhalter markiert.
  - `bachelorarbeit/chapters/06_diskussion.tex`, `07_fazit.tex` &
    `appendices/anhang.tex`: kritische Diskussion, Beantwortung von FF1–FF4,
    Trade-offs, Limitationen, Fazit/Ausblick sowie technischer Anhang (`schema.py`,
    Promptstruktur v26, `benchmark.yaml`, CLI-Referenz) ohne Personendaten.
- Prüfungen: `bachelorarbeit/build.ps1` im Standard-Sandbox-Modus mit Exitcode 0
  durchgelaufen; **77 Seiten** (`bachelorarbeit/build/thesis.pdf` und
  `bachelorarbeit/thesis.pdf`), **35 zitierte Quellen**, **0 BibTeX-Warnungen**,
  **0 unaufgelöste Zitate/Referenzen**, **0 Overfull/Underfull-Boxen**.
  `git diff --check` ohne Befund; `software/` vollständig unverändert; keine
  personenbezogenen Daten in `.tex`- oder `.bib`-Dateien.
- Offen / nächster Schritt: konfirmatorische Pilot- (30–50 Listen) und
  Finalteststudie ($\ge 10$ unabhängige Gruppen) sowie Prozesskostenerhebung
  durchführen und die beiden `\TODO{...}`-Platzhalter in `05_ergebnisse.tex`
  durch die finalen Tabellen ersetzen, anschließend `\showtodosfalse` in
  `config/metadata.tex` setzen.

### Bedingte Levenshtein-Ähnlichkeit erkannter Felder (16.11., abgeschlossen)

- Auftrag: Levenshtein-Feld-F1 in der Darstellung durch arithmetisches Mittel
  normalisierter Ähnlichkeiten ausgefüllter Referenzpaare ersetzen; Coverage,
  Exact-Metriken, Matching und Teilnehmerzähler erhalten.
- Implementiert: `metrics.detected_value` verwendet vorhandene Normalisierung/
  Levenshtein-Funktion; neue Zähler `detected_fields` und
  `detected_similarity_credit`, Kennzahl `detected_similarity`. Nur lesbare
  nichtleere GT plus nichtleere nach bestehendem Profil bewertete Ausgabe.
  Falsche/mehrdeutige Paare und nichtleere ID-Platzhalter bleiben in D;
  zusätzliche Ausgaben sowie leere/unbekannte GT ausgeschlossen. D=0 undefiniert.
- Darstellung/Export: Dashboard neben Coverage/Exact-Metriken, Feld-/Kurs-/
  Detailbericht und CLI aktualisiert; Beiträge werden im Audit reconciliert.
  Statistische Ansicht poolt neue Zähler statt Kursmittel zu mitteln.
  Historische `soft_*`-/`score_percent`-Exportfelder bleiben ausdrücklich Legacy
  und unverändert, um bestehende gespeicherte Scores reproduzieren zu können.
- Aktiv: Metrikversion v7, wissenschaftliche Analyse v4; neue reguläre Vergleiche
  und Neuanalysen zeigen das Mittel automatisch. Neuer Bericht
  `software/testframework/ergebnisse/detected-similarity-20261116/report.html`
  aus eingefrorenen Ausgaben. Keine neue OCR-/Modellinferenz.
- Anhand gespeicherter Referenzen nachgewiesen: alle vorherigen Methoden-,
  Feld-, Coverage-/Exact-/Teilnehmerwerte sowie Legacywerte unverändert.
  Neue Mittel Regeln undefiniert, OCR+LLM 93,75 %, Paddle 87,78 %, VLM 89,61 %,
  Hybrid 89,19 %; jeweiliges D 0/91/126/96/120 bei R=184. Definitionswechsel,
  kein Extraktionsgewinn. 1.287 historische Vergleichs-/Quelldateien hashgleich.
- Tests: **922 lokal (101,83 s)**, **106 gezielt (12,01 s)** und **48 API
  (10,54 s)** bestanden; 18 neue Regressionen, Statistikfixtures ergänzt.
  Ruff, Diff-Check, 3.449 lokale Dateilinks, beide Skriptsyntaxen/CSP-Hashes
  sowie neue D-/Summen- und alte Feldbeiträge erfolgreich geprüft.
- Dokumentation: `software/docs/detected-similarity.md`, wissenschaftlicher
  Einstieg, Framework-README und Übergabe. Private Nachweise unter
  `software/data/detected-similarity-20261116/`. Keine historischen Ergebnisse,
  Extraktionsprofile oder Modelle geändert; frühere Arbeitskopieänderungen erhalten.
- Offen: visuelle Browserabnahme weiterhin mangels Anbindung; unabhängige
  Referenzannotation und kontrollierte Studien bleiben getrennte Aufgaben.
  Nächster Schritt: neuen Bericht lokal sichten und die bedingte Kennzahl stets
  gemeinsam mit Coverage, Exact-Metriken und Zusatzfehlern interpretieren.

### Feldstatus: Abweichung, Verfügbarkeit und unklare Zuordnung (16.11., abgeschlossen)

- Neuer Auftrag: fünf eindeutige Feldstatus, prozentuale bestehende Levenshtein-
  Ähnlichkeit und einfache Soll-/Ist-Tabellen, historische Ergebnisse erhalten.
- Implementiert: gemeinsames `roster_benchmark/field_assessment.py`, zusätzliche
  Statusfelder neben unveränderten R/P/E-Beiträgen; Integration in Metriken,
  Audit, Ursachen- und Standarddetailbericht. Normalisiert-Spalte entfällt in
  G; Originalwerte und maschinenlesbare Normalwerte bleiben erhalten.
- Strenge Identitäts-/Vollständigkeitszähler zählen ausdrücklich mehrdeutige,
  widersprüchliche oder duplizierte Paarungen nicht als bestätigte Personen.
  Einzelne Schreibfehler bleiben abweichend und verfügbar; keine neuen Treffer.
  Ganz fehlende Referenzpersonen behalten alle Feldstrafen. Niedrige Ähnlichkeit
  allein ist kein fehlender Wert oder Nachweis einer mehrdeutigen Paarung.
- Ursachen verwenden bestehende `diagnose_field`-/Pipelinebelege; keine OCR-
  Fehlerbehauptung aus fehlendem Referenztext im Volltext. Ausgabeindex 0 wird
  nun auch als Integer korrekt lokalisiert. Anzeigestatus und Metrikfehler sind
  getrennte Achsen, keine zusätzliche summierte Fehlerzählung.
- Aktiv: neue Vergleiche und Neuanalysen erhalten die gemeinsamen Status
  automatisch. Metrikversion v6, wissenschaftliche Analyse v3, Fehlerbericht v7.
  Neuer Bericht `software/testframework/ergebnisse/field-states-20261116/report.html`
  aus eingefrorenen Ergebnissen; sämtliche bisherigen primären Qualitätswerte
  identisch. Kein neuer Exact-Treffer, keine erhöhte Coverage durch Zelltexte.
- Anhand Referenzdaten geprüft: 928 Feld-/232 Teilnehmerfälle, Statuspartitionen
  und R/P/E-Zähler konsistent; 787 Dateien des historischen Vergleichs und
  Quelllaufs unverändert. 3.449 lokale Dateilinks, Skriptsyntax und beide
  CSP-Hashes geprüft. Private Nachweise `software/data/field-states-20261116/`.
- Tests: **904 lokale Tests (95,64 s)**, **90 gezielte Tests (10,12 s)** und
  **48 API-Tests (9,15 s)** bestanden; Ruff und Diff-Check bestanden. 15 neue
  Regressionen; alte Formel-Darstellungsassertion auf Prozentanzeige umgestellt.
  Frühe Fixture-Assertion zu nicht vorhandenem Prüfschlüssel korrigiert.
- Dokumentiert: `software/docs/field-assessment.md`, wissenschaftlicher Einstieg,
  Framework-README und Übergabe. Keine historischen Artefakte überschrieben,
  keine neue Inferenz, keine Extraktionskonfiguration geändert. Vorhandene
  uncommittete Extraktionsarbeiten erhalten.
- Offen: visuelle Browserabnahme wegen fehlender Browser-/Desktopanbindung;
  unabhängige PDF-Anwesenheits-/Leerzellenannotation weiterhin nötig. Nicht
  belegbare OCR-/Zuordnungsursachen bleiben unbekannt. Nächster sinnvoller
  Schritt: neuen Bericht lokal sichten, Referenzgültigkeit unabhängig prüfen.

### Evaluationsaudit und Einzelbewertungen (16.11., implementiert und geprüft)

- Auftrag: aktuellen Dreidokumentreport kritisch bis zur Feldbewertung prüfen;
  Qualitätsregeln erhalten, belegte Fehler beheben und filterbare Feld-/Personen-
  protokolle im bestehenden Dashboard ergänzen. Bestehende uncommittete
  Extraktionsänderungen vom 12.11. erhalten; keine neue Inferenz.
- Implementiert: `roster_benchmark/metric_audit.py` und `metric_audit_report.py`
  verwenden vorhandene `course_metrics`-Entscheidungen. Dashboardbereich G,
  Original-/Normalwerte, Kategorien, Gründe, PDF-Links, CSV/JSON und Abgleich
  mit Aggregaten. `scientific.py` integriert Audit und zusätzliche Codehashes.
- Zwei belegte Randkorrekturen in `metrics.py`: ausdrücklich leere Ausgabe mit
  Zustand `empty` und `null` gleichwertig zu `empty`/Leerstring; reine Leerzeichen
  bei zusätzlichen Personen zählen normalisiert nicht als Ausgabefeld.
  Im untersuchten eingefrorenen Vergleich kommen diese Randfälle nicht vor;
  sämtliche primären Qualitätswerte und Standardmetriken bleiben unverändert.
- Befund auf gespeichertem Report: primäres Paddle 94 exakte/32 falsche/58
  fehlende Felder, 126/184 vorhanden. 40 ausgegebene Datensätze, 22 nach strengem
  Identitätskriterium, zehn vollständig korrekt; Standard-Swapbewertung 96 exakt.
  VLM zwei ungültige Seiten mit je 8192 Ausgabetokens, Nenner bleibt 184.
  Baseline null Personen bei vorhandenen OCR-Belegen; erhebliche Cacheunterschiede.
- Anhand gespeicherter Referenzen geprüft: bestehender Report direkt aktualisiert,
  928 Feldfälle/232 Teilnehmerfälle mit vollständiger Zählerreconciliation,
  3.449 lokale Dateilinks ohne fehlendes Ziel; CSP-Hash und JS-Syntax geprüft.
  287 Quelllaufdateien unverändert, ebenso Referenzsnapshot, Standardbericht,
  `metrics.json` und historische CSVs. Keine neue reale Inferenz.
- Getestet: Gesamtlauf **888 bestanden (100,55 s)**; anschließend **44 gezielte
  Tests (3,90 s)** einschließlich zusätzlicher HTML-Escaping-Regression sowie
  **48 API-Tests (10,09 s)** bestanden. Acht neue Regressionen insgesamt;
  Ruff und Diff-Check ohne Befund. Anfängliche Umgebungsfehler (gesperrter alter
  Tempordner, Windows-Pfadlängen, API-Testdateien müssen außerhalb Repository
  liegen) durch geeignete Testpfade gelöst, keine Sicherheitsregel gelockert.
- Dokumentation: `software/docs/evaluation-audit-20261116.md`, wissenschaftlicher
  Einstieg und Framework-README aktualisiert. Automatisch aktiv für neue
  Vergleiche/Neuanalysen. Bestehende spätere Extraktionsreparaturen vom 12.11.
  nicht rückwirkend angewandt; private Original-HTML-Sicherung erhalten.
- Offen: unabhängige PDF-Anwesenheits-/Leerzellenannotation; Kursreferenz allein
  belegt keine sichtbaren Personen/Felder. Visuelle Browserabnahme wegen fehlender
  nativer Pipe und Browserhost nicht möglich. Nächster Schritt: Bereich G lokal
  sichten und Referenzgültigkeit vor unabhängiger Studie prüfen.
- Private Sicherung des Ausgangsreports und Hashinventar unter
  `software/data/evaluation-review-20261116/`; keine Personenwerte in Übergabe.

### Kopflose Folgeseiten: VLM-Kontext und native Absicherung (12.11., aktiv)

- **Auftrag / Ursache:** fehlende ID-/Organisationsfelder auf Folgeseiten prüfen,
  unabhängig von Handschrift. Beim neuesten Dreidokumentlauf sind Teile der
  Rohzellen vorhanden, werden aber nach falschen Modellüberschriften gesperrt.
  Weiße Seitenränder wurden als zusätzliche VLM-Spalten gezählt; außerdem fehlte
  der geprüfte Spaltenkontext vor der Generierung. Einzelne vermeintliche
  Organisationszellen enthalten tatsächlich Signaturtranskripte. Leere ID allein
  sperrt die Organisation nicht.
- **Implementiert / aktiv:** Kontext v3, physische Geometrie ohne Seitenränder,
  geprüftes Präfix aller Textspalten und gruppierte Feldrollen pro physischer
  Spalte im dynamischen VLM-Input. Kombinierte Namen bleiben eine Zelle.
  Echte neue Überschriften haben Vorrang; fehlende innere Rastergrenzen und
  widersprüchliche Modellspalten sperren weiterhin eine automatische Zuordnung.
  Keine früheren Teilnehmerwerte oder Referenzen im Kontext. Promptfamilie v26,
  Schema, Modelle, Grenzen und Bewertungsregeln unverändert.
- **Fehlerhafte Datenheader:** exaktes Echo der ersten aktuellen benannten Person
  wird erkannt. Die Feldreparatur benötigt zusätzlich einen eindeutigen aktuellen
  nativen Zeilenanker aus vollständigem Namen oder ID und eine einzelne aktuelle
  OCR-Zelle innerhalb der gemessenen Feldspalte. Vorhandene
  `complete_observed_cells` wiederverwendet, Werte prüfpflichtig. Hybrid kann seine
  bereits vorhandenen Paddle-Belege nutzen; direktes/API-VLM bekommt keine neue
  separate OCR. Ohne Beleg bleibt das Feld unbekannt. Drei explizit leere IDs
  bleiben leer. Feldbericht zeigt native Ergänzung getrennt von Modellantwort.
- **Endgültig gemessen:** neu validierte eingefrorene Antworten, unveränderte
  46 Kursreferenzpersonen/184 Felder pro Methode. Hybrid **exakt 92→96,
  falsch 28→29, fehlend 64→59, zusätzlich 4→4**, weiterhin 47 Datensätze und vier
  referenzgestützte Namenstausche. Vier exakte Gewinne, aber ein neuer falscher
  Wert; kein allgemeiner Halluzinationsfreiheitsnachweis. Übrige Feldzähler
  unverändert. Auf einer anderen Folgeseite fehlt eine nötige Rastergrenze;
  Übernahme dort weiterhin gesperrt.
- **Funktionsprüfung / offen:** zwei lokale VLM-Seitenaufrufe plus zwei Warm-ups.
  Erste Probe erfand getrennte Namensspalten und wurde verworfen. Finale Probe
  mit physisch gruppiertem Kontext: 3.971 Input-/101 Outputtokens, gültiges JSON,
  aber null Teilnehmer. Direktes VLM weiterhin ohne Qualitätsgewinn auf dieser
  Seite; technische Fehlerseiten 2→1 bedeutet keinen Erkennungserfolg.
  Keine neue OCR/Textmodell-/API-Inferenz oder Downloads. Kein vollständiger
  neuer Fünferlauf und kein Laufzeitvergleich.
- **Verworfen / zurückgenommen:** ungeprüfte Freigabe aller 17 Hybridzellen
  brachte fünf exakte, aber zwölf zusätzliche falsche Werte; nicht aktiv.
  Tesseract-Ergänzungsprobe brachte nur einen zusätzlichen falschen Wert und
  wurde vollständig aus dem Produktivpfad zurückgenommen. Tesseract/Paddle-
  Zuordnungslogik bleibt unverändert, abgesehen von gemeinsamer Kontextkennung.
- **Tests / Berichte:** 17 neue Regressionen, abschließend **881 lokale Tests
  (100,75 s)** und **48 API-Tests (10,00 s)** bestanden; Ruff ohne Befund.
  2.258 lokale HTML-Dateilinks geprüft, 783 historische Dateien unverändert.
  Endfassung unter
  `software/testframework/ergebnisse/headerless-columns-20261112-verified/report.html`;
  `after/` enthält genau eine neue finale VLM-Seite, `frozen-response-replay/`
  nur Neuvalidierung. Zwischenberichte ohne `-verified` als verworfen markiert.
  Private Belege: `software/data/handwritten-fields-20261112/`, insbesondere
  `quality_comparison_verified.json` und `publication_verification.json`.
- **Dokumentation / Transfer:** `software/docs/headerless-columns-20261112.md`,
  Spaltenkontext-Einstieg und API-Framework-README ergänzt. Aktuelles Paket:
  `software/api_firmen_pc/dist/firmen-pc-20261112-folgeseiten.zip`; ältere Pakete
  enthalten diese neue Reparatur noch nicht. API-Standardprofil weiterhin ohne
  automatische Drehung, reale Firmenmodellqualität nicht nachgewiesen.

### API-Transfer und gemeinsame Auswertung (12.11., geprüft)

- API-Einstieg verwendet unmittelbar dieselbe `roster_benchmark`-CLI und damit
  aktuelle Bewertung, Dashboard, Detail- und Fehlerberichte; `APIModel` erbt
  die gemeinsame VLM-Extraktion und verwendet `build_system`/Antwortschema.
  Keine Übernahme lokaler Vorhersagen in API-Prompts oder automatische
  Synchronisierung zwischen Rechnern. Gemeinsamer Bericht mit lokalem und
  API-VLM derzeit nicht automatisch möglich: beide Kandidaten heißen `vlm`,
  Zusatzbericht-Import verbietet doppelte Kennungen.
- **Konfigurationsgrenze:** API-Standardprofil erbt weiterhin ausdrücklich
  `pdf.auto_orient: false` aus `configs/vlm-comparison.yaml`. Gemeinsame
  Orientierungsreparatur ist enthalten, dort aber nicht aktiv. Korrekt gedrehte
  Eingaben verwenden oder auf dem Firmen-PC Tesseract mit `deu/eng/osd`
  bereitstellen und `pdf.auto_orient: true` im API-Profil aktivieren.
  Laufzeitkonfiguration in diesem Schritt nicht verändert.
- Neues lokales Transferpaket
  `software/api_firmen_pc/dist/firmen-pc-20261112-analyse.zip`: 127 Dateien,
  125 aktuelle Quellen bytegleich geprüft, zwei generierte Eingabe-READMEs,
  ZIP-CRC ohne Befund. Keine echten Dokumente, Referenzen, Zugangsdaten,
  Modellgewichte oder Ergebnisse enthalten. Prüfbeleg unter
  `software/data/api-transfer-20261112/verification.json`.
- API-Framework-README um diese Grenzen ergänzt. API-CLI-Hilfen `benchmark run`
  und `benchmark analyze` erfolgreich; **48 API-Tests bestanden (22,01 s)**,
  ohne Firmenendpunkt. Echter Firmenzugang/Modellfreischaltung nicht geprüft.

### Neuer Dreidokumentvergleich (12.11., abgeschlossen und geprüft)

### API-Anbindung und archivierte Ergebnisse für die Bachelorarbeit geprüft (07.12.)

- **Markdown auf Folgeauftrag erstellt:** vollständige Zusammenfassung unter
  `software/docs/api-anbindung-und-ergebnisse-bachelorarbeit.md`, mit relativen
  Quellenlinks, beiden Bewertungsansichten, Feld-/Personenmetriken und Grenzen.
  Für die Übernahme in die Bachelorarbeit beziehungsweise ChatGPT bestimmt.
- **Auftrag / Umfang:** ausführliche Zusammenfassung der API-Architektur,
  Verarbeitung und tatsächlich gespeicherten Ergebnisse für die Weiterverwendung
  in der Bachelorarbeit. Quellcode, Profile und vorhandene Artefakte gelesen;
  keine neue Firmenverbindung, Modellinferenz oder Änderung an Arbeitstexten.
- **Anhand archivierter Daten nachgewiesen:** API-Lauf
  `software/api_firmen_pc/runs/20261112T083033Z-ef379ba3`, Vergleich
  `software/api_firmen_pc/testframework/ergebnisse/20261112T083621Z-ba57e8ba`:
  zehn PDFs/zwanzig Seiten, zwanzig formal gültige Antworten, zwanzig
  Modellanfragen und eine OAuth-Tokenanfrage, keine Wiederholungen oder
  Ausgabetokenabbrüche. Modellkennungen stehen in `vlm/resources.json` und den
  Antwortmetadaten; daraus keinen unabhängig verifizierten Gewichtsstand ableiten.
  Ältere Hinweise auf nicht verifizierten Zugang sind für diesen archivierten
  Versuch durch die gespeicherten Ergebnisse überholt; heutiger Zugang ungeprüft.
- **Bewertungsansichten getrennt:** wissenschaftliches `original_roles`:
  425/620 exakte Felder, Recall 68,55 %, exakter F1 77,27 %, weicher F1 81,82 %;
  Standard mit referenzgestützter Namens-Swap-Toleranz: 427/620, Recall 68,87 %,
  exakter F1 77,64 %, weicher F1 82,17 %. In beiden 53/155 vollständig korrekte
  Vierfelddatensätze; strikter Identitäts-Recall 73/155, Best-Fit-Paarungen
  155/155 sind keine bestätigten Identitäten. Sieben zusätzliche Ausgaben,
  109 Prüfzeilen. ID-Normalisierung einschließlich führender Nullen aktiv.
- **Fehler / Grenzen:** 160 fehlende Referenzfelder (je achtzig ID/Organisation)
  im Fehlerbericht bei Spaltenzuordnung; alle 74 Ausgabepersonen auf zweiten
  Seiten dort unbekannt. Das beweist nicht die Lesbarkeit/Existenz jedes
  Referenzwerts im PDF. Wissenschaftlich zusätzlich 35 falsche und zwanzig
  zusätzliche Felder. Entwicklungsdaten, ungeprüfte Gruppen-/Phasenmetadaten,
  keine belastbaren Konfidenzintervalle, Kosten oder Signatur-Ground-Truth.
- **Tatsächlich konfiguriert im archivierten Lauf:** VLM allein, 220 dpi,
  keine automatische OCR-Ausrichtung, maximal 1.048.576 Bildpixel/8.192
  Ausgabetokens, keine OCR-Aufrufe. Signaturdetailchecks deaktiviert und
  `signature.backend: opencv` im gespeicherten Profil; die aktuelle API-Vorlage
  mit VLM-Signaturbackend ist davon zu unterscheiden. End-to-End 348,34 s,
  Methodenzeit 336,92 s; beobachtete Zeiten, kein kontrollierter Benchmark.
- **Prüfungen:** 48 API-Tests neu ausgeführt und bestanden (32,03 s), nur
  synthetische Daten/Loopback. Archivhashes von Quellzusammenfassung, Manifest,
  Extraktionen und Referenzsnapshot stimmen mit Vergleichsidentität überein;
  CSV-/JSON-Zähler, Feldbilanzen und F1-Formel konsistent. Nur diese Übergabe
  dokumentarisch ergänzt. Nächster Schritt: Zusammenfassung mit beiden
  Bewertungsansichten in Methodik/Ergebnisse übernehmen; keine allgemeine
  Modellrangfolge oder unabhängige Finalstudie aus diesem Lauf ableiten.

### Neuer Dreidokumentlauf (12.11., läuft)

- Auf ausdrücklichen Folgeauftrag neuer normaler Fünferlauf gestartet:
  `software/runs/20261112T071339Z-ca4962b3`, ausschließlich die drei bereits
  verwendeten Entwicklungs-PDFs `146079`, `143890`, `162575`, sechs Seiten.
  Isolierte, hashgleiche Eingabekopien unter
  `software/data/examples-three-20261112/input/`; Auswahl und unveränderte
  Referenzprüfsumme in `request.json`, Konsolenprotokoll in `run.log` daneben.
- Aktives Profil `configs/benchmark-five.yaml`: `ocr_rules`, `ocr_llm`,
  `paddle_llm`, `vlm`, `ocr_vlm`; keine Modelle, Prompts, Limits oder
  Bewertungsregeln für diesen Lauf verändert. Automatische Orientierung aktiv,
  kein manuelles Manifest: beide Seiten von `146079` um 90° korrigiert,
  übrige vier Seiten beibehalten. Alle sechs Seiten bereit, keine offenen
  Orientierungsentscheidungen. Cacheverwendung wird vom normalen Runner erfasst.
- **Unterbrochene Zwischenläufe:** `20261112T071339Z-ca4962b3` hat keinen
  Abschluss (`summary.json` fehlt; Log endet 07:53 UTC). Ebenfalls kein Abschluss
  bei `20261112T072241Z-43859e5c`. Diese Ergebnisse nicht als vollständigen
  Fünfervergleich ausgeben oder nochmals parallel starten.
- **Abgeschlossener neuer Lauf:** zwischenzeitlich separat gestarteter
  `software/runs/20261112T075916Z-2ed08591`, drei Entwicklungs-PDFs im normalen
  Eingabeordner: `146074`, `146079`, `162575`, sechs Seiten und alle fünf
  Verfahren. Neuer Vergleich
  `software/testframework/ergebnisse/20261112T082436Z-ffc71ce9/report.html`.
  Alle Verfahren auf sechs Seiten ausgeführt; direktes VLM nur vier gültige
  Seiten, zwei ungültige Antworten am Limit 8.192 Tokens (jeweils Folgeseite von
  `146074`/`146079`). Andere Verfahren sechs gültige Seiten; Regelbaseline
  weiterhin ohne Teilnehmer. Kein vollständiger Erfolg aller Seiten behauptet.
- **Referenznachweis:** gleiche drei Kurse aus historischem Vergleich separat
  aggregiert, 46 Referenzpersonen/184 Felder je Verfahren. Exakt vorher→nachher:
  Regeln 0→0, OCR+LLM 0→74, Paddle+LLM 0→96, VLM 25→67, Hybrid 45→92.
  Falsche Werte danach 0/17/30/29/28; zusätzliche Felder 0/4/0/0/4.
  Standardbewertung kann referenzgestützte Namensrollentausche enthalten
  (Paddle einer, Hybrid vier). Keine allgemeine Fehler-/Halluzinationsfreiheit
  und keine isolierte Wirkung einer einzelnen Reparatur behauptet.
- **Abschlussprüfung:** Referenzdatei/-snapshot und Bewertungsimplementierung
  unverändert, sechs tatsächlich verwendete Bilder hashgleich mit der zuvor
  unabhängig geprüften automatischen Ausrichtung; 1.125 lokale HTML-Dateilinks
  ohne fehlendes Ziel. Nachweis mit Vorher-/Nachherzahlen unter
  `software/data/examples-three-20261112/observed-latest/verification.json`.
  Die abgeschlossene Analyse vom 11.11. und deren begrenzter Gegencheck bleiben
  getrennte Artefakte. Weiterhin Entwicklungsbeispiele, kein unabhängiger Finaltest.

### Systematischer Fehleraudit und kontrollierter Gegencheck (11.11.)

- **Vollständiger Zehndokumentlauf zu Beginn des Audits:**
  `runs/20261111T091101Z-59c4b71d`, historischer Fünfervergleich
  `testframework/ergebnisse/20261111T110330Z-09f5d83e`. Die danach zunächst
  erzeugten Fehlerberichte waren keine neuen vollständigen Modellläufe;
  der abgeschlossene Dreidokumentlauf vom 12.11. steht separat oben. Der
  `testframework/ergebnisse/systematic-audit-20261111/after/` ist ein ausdrücklich
  gekennzeichneter **Teilgegenrecheck mit zwei neuen Textmodellaufrufen**, kein
  vollständiger Fünferlauf mit neuer Ausrichtung. Die zehn PDFs bleiben wegen
  ihrer dokumentierten Vorbenutzung Entwicklungsdaten; kein unabhängiger Finaltest.
- **Neu implementiert / aktiv:** `compact_assignment_rows` in
  `unlimited_assignment.py` lässt nur exakt aus unveränderten Zellrahmen
  rekonstruierbare doppelte Zeilenrahmen im LLM-Input weg. Texte, Reihenfolge,
  Positionen/Präzision und Validierungsbelege bleiben vollständig. Eigene
  Inputkompaktierungskennung, tatsächliche Prompts/Hashes und Fehlerstufe
  `input_budget` bleiben gespeichert. Keine Promptvorlagen-/Modell-/Limitänderung.
  Fehlerbericht v6 unterscheidet diesen Eingabeabbruch von ungültiger Modellantwort.
  `rules.layout` erhält außerdem das erste Datenband ab body_top; keine neue
  allgemeine Baseline-Headerheuristik aktiviert.
- **Technisch nachgewiesen:** beide früher vor Generierung blockierten
  Paddle-Seiten von 13.298/12.575 auf 11.170/10.384 Tokens bei unverändertem Limit
  12.000. Alle zwanzig gespeicherten Inputs aus zehn PDFs rückwärts exakt
  rekonstruierbar, danach keiner über Budget. Gesamte JSON-/JSONL-Bestände des
  Quelllaufs und Laufprotokoll geprüft. Reale Regelbaseline trotz Bandkorrektur
  unverändert null Teilnehmer; dort weiterhin Vorlagen-/OCR-Probleme.
- **Begrenzt gemessene Qualität:** zwei lokale Qwen3-4B-Textaufrufe plus ein
  unveränderter Warm-up, gleiches Modell/Gewichte/Systemprompt/Schema und gleiche
  Grenzen wie gespeichert, keine neue OCR/VLM-Inferenz/API/Downloads. Nur zwei
  Paddle-Seiten ersetzt, 18 erfolgreiche Paddle-Seiten und die vier anderen
  Verfahren unverändert. Paddle bei unveränderter Referenz: **exakt 122→133,
  falsch 36→44, fehlend 462→443, zusätzliche Felder 0→0**, Ausgabedatensätze
  45→55. Neue Gewinne ausschließlich Namen; ID/Organisation unverändert und im
  betroffenen Formular nicht vorhanden. Recall 19,68→21,45 %, F1 31,36→33,38 %,
  Precision verschlechtert 77,22→75,14 %. Kein Nachweis allgemeiner
  Halluzinationsfreiheit; zusätzliche falsche Namenswerte ausdrücklich offen.
- **Verworfene Gegenproben:** allgemeiner Baseline-Headerprototyp 64 exakte,
  aber 40 falsche Felder: nicht in Produktivcode/Profilen aktiviert. Eine erste
  Zwischenvalidierung ohne korrekt aus dem tatsächlichen Input rekonstruierte
  Feldbänder überzeichnete die Ausgabe und ist kein Nachweis. Maßgeblich nur
  `data/systematic-audit-20261111/validated-source-final/`, öffentlicher After-
  Bericht und `quality_comparison.json`. Keine Positionsprüfung gelockert.
  Frühere Parserreparaturen getrennt nachgeprüft: VLM +6 exakte/+3 falsche IDs,
  Hybrid +9 exakte ohne neue falsche Felder; keine neuen Erfolge dieser Korrektur.
- **Tests:** 14 neue Regressionen, abschließend **864 lokale Tests (94,81 s)**
  und **48 API-Tests (11,02 s)** bestanden; Ruff ohne Befund. Quellen/Referenz und
  numerische historische Bewertungen bleiben erhalten. Originaler HTML-Bericht
  erhält nur einen Link zur neuen Analyse; exakte Sicherung im lokalen Auditordner.
- **Dokumentiert / nächste Schritte:**
  `software/docs/systematic-error-analysis-20261111.md`, Software-README und
  Fehleranalyse-Einstieg ergänzt. Neue HTML-Übersicht unter
  `software/testframework/ergebnisse/systematic-audit-20261111/report.html`.
  Offen: neun Ausgabetokenabbrüche, vierzehn leere OCR+LLM-Antworten, falsche
  Zeichen/Handschrift und unzuverlässige Tabellenstruktur. Der neue Fünferlauf
  prüft die aktiven Reparaturen auf drei Beispielen, noch nicht auf allen zehn
  ursprünglichen PDFs. Unbekannte Felder und Kursreferenzabweichungen nicht raten.

### Seitenübergreifende Spaltenzuordnung (11.11., erneut abgesichert)

- **Implementiert / aktiv:** vorhandenes `column_context.resolve` auf Kontext v2
  erweitert; keine neue Pipeline. Dieselbe PDF, frühere zuverlässige Quellseite,
  vergleichbare Spaltenzahl/Geometrie und unverändert höchstens 0,035 normierte
  Kantenabweichung erforderlich. Mehrere kompatible Folgeseiten können denselben
  letzten Überschriftenbeleg nutzen. Aktuelle eindeutige Überschriften haben
  Vorrang; neue unvollständige/mehrdeutige Blöcke sperren den alten Gesamtzustand.
- **Belegte Korrekturen:** frühere Intervalle gelangen nach abgelehnter/fehlender
  Geometrie nicht mehr in den nativen OCR-Fallback. Tesseract/Paddle sammeln
  mehrzeilige Überschriften einschließlich ID/Organisation; Paddle verwendet die
  tatsächlichen physischen Spalten statt der Rangfolge erkannter Überschriften.
  Getrennte eindeutige VLM-Namensspalten haben ebenso wie ID/Organisation Vorrang
  vor semantischen Feldern. Die nachgelagerte dokumentweite Namensprüfung darf
  belegte getrennte Spalten nicht durch die globale Standardreihenfolge ersetzen
  oder allein deswegen unsicher markieren. Kombinierte Namensregeln bleiben bestehen. Gemessene
  Zwei-/Dreispaltenraster sind verwendbar. Keine Werte aus vorherigen Personen.
- **Kontextschutz:** erlaubte Überschriftenlabels/Feldrollen und Positionen statt
  vollständiger OCR-Zellen. Ein echter aufgebauter Test-LLM-Input reproduzierte
  zuvor angehängte Inhalte alter Überschriftenzellen in `previous_headers`;
  dies ist jetzt gezielt behoben. Aktuelle Originalbelege bleiben erhalten.
- **Berichte:** Haupt-/Fehlerbericht und `document_column_mappings.csv` nennen
  Feldspalten, Überschriftenquelle, Quellseite und deutsche Begründung sowie
  gemessene Quell-/Zielgeometrie, größte Abweichung und Grenze. Auch gespeicherte
  VLM-/Hybridentscheidungen sind enthalten. Historisch fehlende Werte bleiben
  unbekannt; keine nachträgliche Rekonstruktion aus Teilnehmerdaten.
- **Prüfung / Nachweise:** 30 neue Regressionen in
  `software/tests/test_column_continuation_audit.py`; **850 lokale Tests
  (98,07 s)** und **48 API-Tests (9,77 s)** bestanden. Abschließende lesende
  Berichtsergänzung zusätzlich mit **99 gezielten Tests (3,56 s)** geprüft.
  Ruff, regulärer Diff-Check und 908 lokale Bericht-Dateilinks ohne Befund.
  Synthetischer Dreiseiten-Replay mit zwei
  Übernahmen unter `software/data/column-context-20261111/synthetic-report/`.
  Realer bestehender Bericht neu gerendert unter
  `software/testframework/ergebnisse/column-context-20261111/`; gespeicherte
  Bewertungsdateien bytegleich, 1.762 historische Dateien unverändert.
  Historische sechs Übernahmen sind keine neuen realen Erkennungsnachweise.
- **Dokumentiert / Grenzen:** `software/docs/document-columns.md` und
  Framework-README aktualisiert. Aktive Kontextpfade: Tesseract+LLM, Paddle+LLM,
  VLM/Hybrid; zusätzlich verfügbares Docling-Mapping. Regelbaseline bleibt bei
  ihrer bestehenden Vorlagenlogik. Keine Modelle, Konfigurationen, Promptvorlagen oder
  Abhängigkeiten ergänzt. Kontext-/räumliche Zuordnung v2/v10, Fehlerbericht v5.
  Keine neue Inferenz auf realen Dokumenten und kein realer Qualitätsgewinn
  behauptet; synthetische OCR-Regressionen sind Teil der bestehenden Gesamtsuite.
  Nächster Schritt: normaler neuer Fünferlauf auf den bereits zur Entwicklung
  verwendeten, automatisch ausgerichteten Dokumenten; geometrisch identische
  semantische Spaltenvertauschung ohne Überschriften bleibt nicht sicher erkennbar.

### Automatische Seitenausrichtung (11.11., repariert, aktiv und geprüft)

- **Auftrag / umgesetzt:** der Folgeauftrag verlangt automatische Korrektur im
  normalen Lauf. Neues `orientation.py` und `OCR.orientation_evidence` ergänzen
  schwaches/fehlgeschlagenes OSD durch vier begrenzte CPU-Textdiagnosen. Keine
  Referenzen, Namen, Feldmuster, Dokumentkennungen, manuellen Winkel oder neuen
  Modelle gehen in die Entscheidung ein. Ausreichender OSD-Befund bleibt bestehen.
  Bei offenem Vergleich bleibt die Seite prüfpflichtig statt geraten gedreht.
- **Aktiv:** direkt in `pdf.prepare`, mit vorhandenem `pdf.auto_orient: true`.
  `start_testframework_5.cmd` genügt wieder ohne manuelles Manifest. Alle Methoden
  nutzen das gemeinsam ausgerichtete Vollbild; PDF-Metadaten werden vorher einmal
  berücksichtigt. Native Docling-PDFs kombinieren Zusatz-/Metadatenrotation passend.
- **Regel:** PSM 11, Diagnose höchstens 2.600 Pixel längste Seite; mindestens
  fünf lesbare Wörter/25 Buchstaben, gewichteter Zeichenscore, Abstand mindestens
  15 und Faktor mindestens 1,5 gegenüber Platz zwei. Konfidenzfilter 50 nur für
  diese Diagnose, keine Änderung der Feld-/OCR-Aufnahmebedingungen. Der Score
  ist keine Wahrscheinlichkeit. Vier Proben müssen vollständig/fehlerfrei sein;
  Timeouts oder unzureichende Evidenz bleiben offen. Je Aufruf maximal 15 Sekunden
  beziehungsweise kleineres OCR-Timeout. Nur gedreht, Extraktionspixel nicht
  zugeschnitten oder verkleinert.
- **Nachvollziehbarkeit:** OSD-Vorschlag/-Konfidenz getrennt von Methode,
  Entscheidung, vier Scores/Zählern und tatsächlicher Rotation im Manifest.
  Vorbereitungs-/Ausrichtungszeit enthält Zusatzaufwand. Haupt-/Fehlerbericht
  ergänzt. Neue Manifestkennung `orientation-v1-osd-ocr-comparison`; alte
  ungeprüfte automatische Manifeste müssen neu vorbereitet werden. Explizit
  kuratierte manuelle Manifeste bleiben hash-/konfigurationsgeprüft verwendbar.
  Kein unverändertes Resume eines alten Modelllaufs mit geändertem Code.
- **Realer technischer Nachweis:** reguläres automatisches prepare auf genau
  zehn vorhandenen Entwicklungs-PDFs/zwanzig Seiten, ohne manuelles Manifest:
  **20/20 passend zur vorherigen Sichtung, zwölf korrigiert, acht beibehalten**.
  Ein OSD- und neunzehn OCR-Vergleichsentscheide, keine offenen Seiten in diesem
  Bestand. Vollständige Pixel aller zwanzig Seiten gleich den zuvor gesichteten
  Rotationen. Original-PDFs und 1.762 geschützte historische Dateien unverändert.
  Beobachtete Vorbereitung 84,64 s; kein kontrollierter Laufzeitbenchmark.
  Lokaler Nachweis: `software/data/auto-orientation-20261111/validation.json`,
  visuell geprüfte Kontaktansicht und `preview.html`. Kein neuer LLM-/VLM-Lauf.
- **Tests:** 48 neue Regressionen einschließlich vier echter OCR-Fallbacktests
  bei kontrolliertem OSD-Ausfall und aller 16 Kombinationen aus PDF-Metadaten-
  und Zusatzrotation samt nativem Docling-Pfad. Blank-/Logo-/Ziffern-Diagnosen
  zusätzlich geprüft. Gesamtsuite **820 bestanden (96,21 s)**,
  **48 API-Tests bestanden (9,77 s)**, Ruff ohne Befund. Normales Diff-/Artefakt-
  und Starter-Check-Ergebnis siehe Protokoll. Keine neuen Abhängigkeiten/Prompts.
- **Dokumentiert / Grenzen:** `software/docs/automatic-orientation.md` und Links
  in README, Framework, local-methods und vorherigem Feldverlust-Audit. Vorab-
  verkleinerung auf 2.000 Pixel ließ eine dünn beschriftete Seite offen; bei der
  endgültigen Auflösung wird sie mit unveränderten Schutzschwellen entschieden.
  Keine allgemeine Zuverlässigkeitsgarantie für beliebige Handschrift/Sprachen.
  Die gemeinsame Vorverarbeitung verwendet jetzt OCR-Textdiagnosen auch für das
  direkte VLM, ohne OCR-Feldtexte weiterzugeben; in Methodik/Effizienz so berichten.
  Unabhängiger Feldqualitätsnachweis nach der Reparatur steht noch aus; übrige
  Header-/Token-/Referenzprobleme bleiben eigenständig. Nächster Schritt: normalen
  Fünferstarter für einen neuen Entwicklungsvergleich verwenden.

### Vorheriger Feldverlust-Audit (11.11., vor der automatischen Reparatur oben)

- **Untersuchter Lauf:** `20261111T091101Z-59c4b71d`, Vergleich
  `20261111T110330Z-09f5d83e`: zehn PDFs, zwanzig Seiten, fünf Verfahren,
  155 Kursreferenzpersonen/620 Referenzfelder je Verfahren. Docling dort nicht
  ausgeführt; separat den historischen Vergleich `20261110T123112Z-b454d615`
  untersucht. Alle zehn gesichteten PDFs künftig als zur Entwicklung vorbenutzt
  berücksichtigen; keine unabhängige Finalstudie behaupten.
- **Nachgewiesen:** zwölf seitliche gemeinsame Laufbilder, neunzehn OSD-
  Unsicherheitsmarkierungen/sieben OSD-Fehler/nur eine sichere Entscheidung.
  Alle hundert Methode-/Seitenbilder stimmen anhand der gespeicherten Hashes
  mit zwanzig gemeinsamen Laufbildern überein. Neun VLM-/Hybridseiten erreichen
  8.192 Ausgabetokens und fallen aus. Modellheader enthalten Metadaten oder
  Teilnehmerdaten; Zell-/Headerlängen passen teilweise nicht. Englische Rollen
  User/User Name fehlen im alten Parser. Ein Formular enthält tatsächlich keine
  ID-/Organisationsspalten, obwohl die externe Kursreferenz diese Werte hat.
  29 untersuchte ID-/Organisationsablehnungen: kein Vorschlag stimmt nach
  Normalisierung mit der Referenz überein; deshalb keine Validierungslockerung.
- **Implementiert / aktiv:** User als ID, User Name/Username als kombinierter
  Name; reproduzierten None-Geometrie-Absturz im vorhandenen Kontextmodul
  abgefangen (nicht als Ursache eines bestimmten historischen Feldfehlers belegt).
  Strukturell abgesicherter VLM-Seitenkontext samt Resume über vorhandenes
  `column_context.resolve`. Keine Übernahme aus Datenheadern, anderer PDF,
  ungemessener/abweichender Geometrie oder ungleichen Zellzahlen. Zustände
  enthalten keine Personenwerte. OSD-Vorschlag/Schwelle/Entscheidung separat
  protokolliert; automatische Rotationsregel und Konfidenzschwelle unverändert.
  Testframework reicht explizites `--manifest` an bestehenden Runner weiter.
- **Aktuelle Promptfamilie:** `participant-json-v26-roster-header-scope` klärt
  Teilnehmertabelle gegenüber Metadatentabellen und null-Header auf Folgeseiten.
  VLM-/Hybrid-System und Schema weiter identisch, Feldtypen/Schnittstellen gleich.
  v25 zuvor mit Hashes archiviert in
  `software/docs/prompt-history/pre-field-loss-20261111.json`. Keine Variantenstudie,
  keine neue neuronale Qualitätsmessung; neuer Code/Schemahash trennt Resume/Cache.
- **Berichte:** vorhandene Fehleranalyse um Feldstufen, gespeicherte Inputs/Hashes,
  Literal-/Positionsstände, Original-PDF, Ausrichtung, Bildhashabgleich und
  Spaltenkontext erweitert. Historische Warnungen bleiben maßgeblich; fehlende
  Übergabebelege bleiben unbekannt. Reine native Mapper als solche ausgewiesen.
  Neue Ausgabe ohne neue LLM-/VLM-Inferenz:
  `software/testframework/ergebnisse/field-loss-20261111-v2/extraction_errors.html`;
  historische Docling-Prüfung separat unter
  `software/data/field-loss-20261111/docling-report-v2/`.
- **Konkrete Prüfung:** acht Feldfälle in lokalem `cases.json`/`cases.csv`,
  aggregierter Nachweis in `software/data/field-loss-20261111/validation.json`.
  1.762 historische Dateien unverändert, 4.434 alte numerische Standardwerte
  identisch. Reines Neuparsen zweier gespeicherter englischer Antworten erhält
  18 wörtliche IDs einschließlich Nullen; kein gemessener Gesamtscoregewinn.
  24 CPU-OSD-Proben: vier synthetische Orientierungen korrekt, real weiterhin
  sieben Fehler/eine sichere Entscheidung. Geprüftes Korrekturmanifest für genau
  diese zehn PDFs und korrigierte Kontaktansicht; kein neuer vollständiger Lauf.
- **Tests:** 31 neue Regressionen; abschließend 772 lokale Tests (77,06 s),
  48 API-Tests (9,85 s) bestanden, Ruff ohne Befund. Normale Diff-Prüfung und
  Artefakt-/Linkprüfungen siehe Protokoll. Keine PDFs/Thesistexte bearbeitet.
- **Nächster Schritt / Grenzen:** für diese gesichteten Entwicklungsdaten aus
  `software/` optional `start_testframework_5.cmd --manifest
  data/field-loss-20261111/curated-manifest.json` verwenden; startet einen neuen
  Modelllauf und wurde im Audit nicht ausgeführt. Dokumente/Bildhashes müssen
  unverändert sein. Die sichere VLM-Fortsetzung bleibt bei inkompatiblen realen
  Header-/Rasterlisten bewusst gesperrt. OSD-Zuverlässigkeit, Tokenabbrüche,
  Vorlagenbindung der Regelbaseline und Referenzeignung bleiben offen. Belegte
  Übergänge nicht mit eindeutiger ursprünglicher Ursache verwechseln.
  Vollständige Dokumentation: `software/docs/field-loss-20261111.md`.

### Wissenschaftliches HTML-Dashboard (11.11., implementiert und technisch geprüft)

- **Implementiert / aktiv für neue Berichte:** bestehende Feldmetriken,
  Normalisierung, Matchingansichten, Metadaten und Cluster-Bootstrap wiederverwendet.
  `metrics.py` ergänzt vollständige Vierfeldreferenzen getrennt von Teilreferenzen
  und nicht bewertbaren Personen sowie strikten Teilnehmer-Recall. Eindeutiger
  Referenzanker und exakte bestimmbare Identitätsfelder sind erforderlich; Best-Fit-
  Paarzahlen allein genügen nicht. Neue Zähler werden gepoolt, historische Zähler
  und Standardbewertungen bleiben unverändert. Keine neuen Modelle oder Abhängigkeiten.
- **Darstellung:** `dashboard_report.py` mit sechs Bereichen, sortierbarer
  Haupttabelle, Feldheatmap, Ursachen-/Schulungs-/Dokument-/Feldfiltern, verlinkter
  vorhandener Einzelfallanalyse, robustheitsbezogenen Fallzahlen sowie Effizienz
  und Statistik. Primär Originalrollen auf festen referenzgestützten Paaren;
  alter Standardbericht in neuen Ausgaben als `standard_report.html` erhalten.
  Fehleraggregation und Einzelfälle verwenden dieselben Originalrollenentscheidungen;
  pro Feldfehler ein konservativer Ursachenbereich, Seitenereignisse getrennt.
- **Effizienz / zentrale Exporte:** `scientific_efficiency.py` ergänzt beobachtete
  Seitenmediane/Quartile, konsistente tatsächliche Aufrufe je Seite/PDF mit
  Namenshilfsschritten und separatem Warm-up. LLM/VLM nur bei eindeutigem Pfad
  trennen. Euro-Messartefakte fehlen; gemessene Kosten bleiben JSON-null und
  als nicht verfügbar markiert. Vollständige bestehende Kostenszenarien werden
  explizit getrennt auf 1.000 PDFs umgerechnet. Neue Definitionen und Teilnehmer-,
  Aufruf-/Kostenexporte in `scientific/analysis.json` und CSV verwenden dieselben Zähler.
- **Getestet:** 741 lokale Tests (73,11 s), 48 API-Tests (10,73 s), danach 94
  gezielte Nachtests (11,07 s) bestanden. 13 neue Dashboard-/Metriktests einschließlich
  tatsächlichem JavaScriptcode für Tabs, Sortierung und kombinierte Filter. Ruff
  und reguläres `git diff --check` bestanden. LaTeX/BibTeX Exitcode 0, 36 Seiten;
  Methodikseiten visuell geprüft, keine fehlenden Zitate/Boxüberläufe. Bekannter
  epstopdf-Shell-Escape-Hinweis bleibt; keine Downloads/Toolchainänderungen.
- **An gespeicherten Referenzen technisch nachgewiesen:** zwei getrennte Replays,
  keine neue Inferenz. `software/testframework/ergebnisse/dashboard-20261111-v1/`
  nutzt fünf Verfahren, eine Entwicklungs-PDF/zwei Seiten/18 Personen/72 Felder;
  `software/data/dashboard-20261111/synthetic/` vier gespeicherte neuronale Pfade,
  eine synthetische Druckseite/zwei Personen/sieben Felder/eine Teilreferenz.
  Jeweils nur eine unabhängige Gruppe. CSV/JSON, CSP-Skripthash und 89 lokale
  Dashboardlinks geprüft; 4.119 historische numerische Standardwerte identisch.
  Alle 863 geschützten Quelldateien unverändert. Lokaler aggregierter Nachweis:
  `software/data/dashboard-20261111/validation.json`.
- **Dokumentiert:** `software/docs/scientific-evaluation.md`, Framework-/Software-
  README und Methodik 3.7/3.8 ergänzt. Sokolova/Lapalme (Verlagsabstract/Metadaten)
  und Field/Welsh (Originalvolltext/Verlagsmetadaten) verifiziert und separat in
  `verified_sources.bib` ergänzt; Zotero-Export unverändert. Konkrete Anker-/GT-Regeln
  sind eigene Operationalisierungen, keine extern validierte Identitätsmethode.
- **Offen / Grenzen / nächster Schritt:** visuelle HTML-Browserabnahme wegen
  nicht unterstützter Windows-Browsersteuerung offen; DOM-/Skriptprüfung ersetzt
  keine Sichtprüfung verschiedener Bildschirmgrößen. Keine belastbaren CIs bei
  einer Gruppe, keine empirischen Eurokosten, unabhängige Handschrift-/Seiten-
  transkripte fehlen. Teilnehmerquotienten zunächst deskriptiv ohne eigene CIs.
  Referenzgestützte Paarung und mehrdeutige Identitäten bleiben transparent;
  feinere PDF-Qualität bei gemeinsamen Kursreferenzen nicht erfunden. Beispiele
  unterschiedlicher Promptstände nicht poolen. Vor unabhängiger Studie Metadaten/
  Gruppen prüfen und Code/Profile/Prompts einfrieren; Hauptbericht lokal sichten.

### Einmalige literaturbasierte Promptüberarbeitung (11.11., abgeschlossen)

- **Implementiert / aktiv:** eine feste Promptfamilie in
  `software/verarbeitung/src/participant_bench/extraction_prompts.py`, sechs
  Abschnitte (Aufgabe, Teilnehmer/Felder, Extraktion/Zuordnung, unbestimmte Werte,
  Mehrseitigkeit, JSON-Vertrag). Gemeinsame Regeln werden explizit zusammengesetzt;
  notwendige OCR-Zeilen-/Zellen-, Bild-, Page-/Record- und Legacy-Verträge bleiben
  erhalten. Keine zusätzlichen Kandidaten, Modelle, Abhängigkeiten oder
  Promptoptimierungsstudie. Fünferprofil unverändert; VLM/OCR-VLM verwenden identische
  Systemnachricht und Schema, Hybrid zusätzlich belegte OCR-Hinweise.
- **Versionen der Erstüberarbeitung:** `participant-json-v25-literature-guidelines`
  (technischer Nachfolger v26 im Feldverlust-Audit oben), Zellzuordnung
  `ocr-cell-assignment-v23-literature-guidelines`, vorhandener Positionseingabepfad
  v24, Namensregeln v4 und Rollenregeln v2. Vorherige Texte, sechs kompilierte
  Systemnachrichten, Schemas und Quellhashes archiviert in
  `software/docs/prompt-history/pre-20261111.json`, ohne Runtime-Auswahl alter Prompts.
- **Technische Konsistenz:** `name_order.basis` im neuen Generierungsschema
  verpflichtend und im Formbeispiel enthalten. Neue Antworten ohne explizite Basis
  erhalten unbekannte Namensentscheidung statt stiller Dokumentautorität; belegte
  Teilnehmerfelder bleiben erhalten. Historische Parser behalten ihre Lesbarkeit.
  Record-Antworten verlangen keine fremden Top-Level-Felder. Bestehende Matching-,
  Referenz-, Feldnenner-, Literal-/Positions- und Nachverarbeitungslogik bleibt bestehen.
- **Nachvollziehbarkeit:** `extraction_prompt_snapshot()` wird für reguläre Läufe,
  Neuzuordnung und Auswahlplan gemeinsam verwendet. `prompts.json` enthält Texte,
  kompilierte Nachrichten, Schemas und Hashes. Tatsächliche Systemnachricht mit
  Schema, dynamischer Benutzertext und beide Hashes sowie Schemahash werden auch
  pro Extraktions-/Namensaufruf gespeichert. Historische Ergebnisse bleiben erhalten;
  geänderte Lauf-/Prompt-/Schemaidentitäten verhindern unbemerkte Cache-/Resume-Mischung.
- **Literatur / Dokumentation:** fünf geprüfte Quellen (Prompt Report, GoLLIE,
  InstructUIE, Geng et al. zu Grammardecodierung, Huang et al. zu Halluzinationen),
  Regelmatrix mit Anforderungen, Herkunft und Fehlerklassen in
  `software/docs/prompt-design.md`. Gestaltungsentscheidungen und Evidenzgrenzen
  ausdrücklich getrennt; keine Übertragung von Fine-Tuning-Ergebnissen auf Qwen.
  Methodikabschnitt 3.6 mit fünf Literaturbelegen ergänzt; Zotero-Export unverändert.
- **Getestet:** zwölf zusätzliche Vertrags-/Provenienzprüfungen; drei synthetische
  Mock-Antworten um die nun verlangte Basis ergänzt. **728 lokale Tests in 81,63 s**,
  **48 API-Tests in 11,55 s**, Ruff und reguläres `git diff --check` bestanden.
  LaTeX/BibTeX Exitcode 0, **34 Seiten**, Methodikseiten visuell geprüft, keine
  LaTeX-Warnungen, fehlenden Zitate oder übervollen Boxen. Erneut genehmigter lokaler
  TinyTeX-Build außerhalb der Sandbox, keine Downloads/Toolchainänderungen.
- **Reale begrenzte Funktion nachgewiesen:** genau eine vorhandene synthetische,
  gedruckte PDF-Seite mit zwei Referenzpersonen, vier neuronale Pfade offline.
  Lauf `software/runs/20261111T075852Z-c0b6b30b`; Bericht
  `software/data/prompt-revision-20261111/reports/20261111T080047Z-a8f88de0/report.html`.
  Alle vier: gültiges JSON, zwei Personen, 7/7 bewertbare Felder exakt.
  Paddle-LLM und OCR-VLM weiterhin `partial` mit Prüfhinweisen, andere `success`.
  Vier tatsächliche Extraktionsnachrichten und vorhandene Namensschritte auf Hashes
  geprüft; aktuelle Promptfamilie stimmt mit Lauf überein, 30 geschützte Profile/
  historische Artefakte unverändert. Ein Fehler im nachgelagerten Zusammenfassungs-
  skript wurde allein aus gespeicherten Ergebnissen korrigiert, ohne neue Inferenz.
  Nachweis: `software/data/prompt-revision-20261111/functional.json`.
- **Offen / Grenze:** literaturbasiert konstruiert und technisch geprüft, nicht
  empirisch optimal oder nachweislich besser. Kein Vergleich mehrerer Promptkandidaten,
  keine unabhängige Pilot-/Finalstudie, keine Live-Validierung realer Handschrift/
  gemischter Dokumente. Vor der späteren Studie diese Familie samt Code/Profil
  einfrieren; finale Daten nicht zur weiteren Anpassung verwenden. Aktuell enthält
  der reguläre Eingabeordner zehn PDFs; für diesen Auftrag wurde ausschließlich
  die getrennte synthetische Ein-Seiten-Funktionsliste verarbeitet.

### Wissenschaftliche Berichtserweiterung (10.11., implementiert und verifiziert)

- **Implementiert und getestet:** `roster_benchmark/scientific*.py` ergänzt den
  vorhandenen Hauptbericht um manuelle Schrift-/Layout-/Qualitätsmerkmale,
  Feld-/Schulungsmetriken, Heatmap/Verteilung, fünf Matchingansichten, gepaarte
  Effekte, Cluster-Perzentilbootstrap aus gepoolten Zählern, die drei angefragten
  Pipelinegegenvergleiche und beobachtete Effizienz/Pareto. Fehlende Ergebnisse
  behalten Referenznenner, vollständig fehlende Gegenmessungen werden nicht als
  gemessene Verbesserung interpretiert. Kursreferenzen werden nicht auf PDFs/Seiten
  aufgeteilt. Bestehende Fehleranalyse erhält aggregierte Ursachen/Evidenzstufen,
  getrennte Seitenereignisse sowie Dokument-/Stufenfilter, keine zweite Analyseseite.
- **Aktiv konfiguriert:** reguläre neue Vergleiche enthalten die wissenschaftliche
  Ansicht automatisch; unbekannte Merkmale bleiben unbekannt. CLI
  `testframework/main.py metadata-template` und `analyze` ermöglichen manuelle
  Metadaten und Neuauswertung in einen neuen Ordner. Geprüfte Gruppen/Vorbenutzung,
  einheitliche bekannte Phase und standardmäßig mindestens zehn Gruppen sind
  Voraussetzungen für Intervalle (keine Poweranalyse). Das Fünferprofil und alle
  Extraktionsprofile bleiben unverändert; keine neuen Modelle integriert.
- **Anhand vorhandener Referenzen nachgewiesen:**
  `software/testframework/ergebnisse/scientific-20261110-v2/report.html`, ohne neue
  Inferenz. Quellen: Fünferbericht `20261110T124858Z-35a9b605`, Docling
  `20261110T123112Z-b454d615`, Assist `20261110T111751Z-9b5da18c`. Eine bekannte
  Entwicklungs-PDF, zwei Seiten, eine Gruppe, 18 Personen, 72 Referenzfelder.
  Vorhandene Schrift-/Layoutannotation ausschließlich über identische SHA256
  übernommen; Herkunft unter `software/data/scientific-20261110/` dokumentiert.
  Originalrollen: VLM→OCR-VLM neun korrigierte/fünf verschlechterte Felder
  (38→42 exakte Felder); Docling→Assist sieben/keine (28→35); OCR-LLM→Paddle-LLM
  13/zwei (29→40). OCR-VLM-Swapbewertung liefert auf denselben Paaren 43 statt 42
  exakte Felder. Dies ist ein Bewertungseffekt, keine Extraktionsverbesserung.
  Assist: ein gespeicherter zusätzlicher VLM-Aufruf und zwei neu gepaarte
  Referenzpersonen, kein unabhängiger Identitätsnachweis. Alle Gegenproben bleiben
  beschreibend (`causal_claim=false`); alle CIs `insufficient_groups`.
- **Verifiziert:** 23 neue Statistik-/Metadaten-/Integrationstests, bestehender
  Filtertest um Dokument/Stufe ergänzt. Gesamtsuite **716 bestanden in 72,78 s**;
  separate API-Suite **48 bestanden in 11,34 s**. Ruff und `git diff --check`
  bestanden. Reale Exportprüfung: 35 Bewertungsansichten, 140 Feldsummenzeilen,
  38 lokale Links; Zähler konsistent, alte Standardmetriken unverändert,
  **863 Originaldateien** aus drei Berichten und Quellläufen unverändert.
  Nachweise: `software/data/scientific-20261110/verification.json`.
  Methodik und Diagramme visuell geprüft, LaTeX/BibTeX erfolgreich, 32 Seiten,
  keine LaTeX-Warnungen/fehlenden Zitate oder übervollen Boxen. TinyTeX benötigte
  wieder den genehmigten lokalen Build außerhalb der Sandbox; keine Downloads.
- **Dokumentiert:** `software/docs/scientific-evaluation.md`, Software-/Framework-
  READMEs und Methodikabschnitte 3.7/3.8; offizielle Bootstrap-Dokumentation als
  geprüfter Primärbeleg ergänzt. Gemeinsame Snapshotprüfung in `references.py`;
  neue Vergleichsidentitäten sichern Referenzsnapshot und beide Konfigurationen
  zusätzlich durch Prüfsummen. Ältere Berichte können diese Zusatzhashes noch
  nicht enthalten. Auswahlpfad verwendet dieselbe Verifikation ohne verschachtelte
  automatische Analyse seiner eigenen Teilberichte.
- **Offen / nächster Schritt:** vollständiges, unabhängig geprüftes Inventar über
  alle Quellläufe und genügend unabhängige Pilot-/Testgruppen erstellen. Lokalisierte
  Seitentranskripte, Handschrift-CER/WER, kontrollierte Zeitmessungen, Energie-/Euro-
  und Nacharbeitskosten fehlen. Grobe Cache-Regime beweisen keine vergleichbaren
  Messbedingungen; CIs sind keine pauschalen Signifikanznachweise. Keine allgemeine
  Rangfolge oder endgültige wissenschaftliche Verfahrensauswahl behaupten.

### Aktuelle Nutzerwahl: fünf Verfahren einschließlich Tesseract+LLM (10.11.)

Die Rückfrage „und ocr llm auch noch“ ist ausdrücklich beantwortet:
**Tesseract+LLM zusätzlich aufnehmen, insgesamt fünf Verfahren.** Implementiert
und aktiv konfiguriert im neuen separaten Profil `software/configs/benchmark-five.yaml`
mit Starter `software/start_testframework_5.cmd`:
`ocr_rules`, `ocr_llm`, `paddle_llm`, `vlm`, `ocr_vlm`. Docling ist nicht ausgewählt.
Das Profil erbt `benchmark-four.yaml`; Vierer- und Sechsverfahren-Starter bleiben
erhalten. Beide Textpfade verwenden derzeit Qwen3-4B-Instruct-2507, Paddle
weiterhin PP-OCRv5/PP-StructureV3. PP-OCRv6 + Qwen3-8B und PaddleOCR-VL-1.6 sind
weiterhin nicht integriert und dürfen nicht als bereits aktiv bezeichnet werden.

Geprüft: Profil mit vorhandenem Lader geladen, genau fünf Methoden, kein Docling,
OpenCV-Signaturbackend und identische VLM-/Hybridparameter bestätigt. Neuer
Starter mit `--pruefen`: Exitcode 0, eine Eingabe-PDF und ein gemeinsamer Kurs,
keine Inferenz und kein Netzwerk. Inzwischen liegt der gespeicherte Nutzerbericht
`20261110T124858Z-35a9b605` mit allen fünf Verfahren auf einer Entwicklungs-PDF
vor; die wissenschaftliche Neuauswertung oben verwendet ihn ohne erneute Inferenz.
Die frühere synthetische Regelbaseline-Prüfung unten bleibt ein separater Funktionstest.
Software-README und Auswahldokumentation sind an die Nutzerentscheidung angepasst.

### Vorläufiger Vierverfahren-Start auf Nutzerwunsch (10.11.)

Implementiert, konfiguriert und ohne Inferenz geprüft: `software/configs/benchmark-four.yaml`
erbt `benchmark.yaml` und wählt nach der aktuellen Nutzerkorrektur genau
`ocr_rules`, `paddle_llm`, `vlm`, `ocr_vlm`. Docling wurde in diesem Laufprofil
durch Tesseract mit deterministischer Feldextraktion ersetzt. `main_comparison`
ist hier `false`, da das unveränderte alte Sechsverfahren-Protokoll `ocr_rules`
als Legacy-Verfahren sperrt. Der Validator und das alte Hauptprofil bleiben erhalten.
`software/start_testframework_4.cmd` nutzt den bestehenden Testframework-Starter
mit diesem Profil, einschließlich `--pruefen` und Arbeitsverzeichniswechsel.
Der bisherige Sechsverfahren-Standard bleibt unverändert. Es handelt sich um
einen ausdrücklich gewünschten vorläufigen Laufmodus, keine abgeschlossene
wissenschaftliche Auswahl. Profil geladen und Invarianten geprüft: Regelbaseline
ohne LLM/VLM, Signaturbackend OpenCV. Start mit `--pruefen`: Exitcode 0,
eine Eingabe-PDF und ein gemeinsamer Referenzkurs; keine Modellinferenz und kein
Netzwerkzugriff. Zusätzlich Tesseract-/Regelbaseline auf zwei vorhandenen
synthetischen Demo-PDFs mit regulärem Testframework vollständig ausgeführt:
Lauf `software/runs/20261110T123455Z-d8e15075`, Auswertung
`software/testframework/ergebnisse/20261110T123459Z-15843059/`; 2/2 Seiten technisch
erfolgreich, 3 Personen, 9/11 Felder exakt, Levenshtein-Feld-F1 90,00 %, Exitcode 0.
Dies ist ein Funktionstest, kein Qualitätsbeleg für reale Listen. Kein neuer
vollständiger Vierverfahren-Lauf. Die zusätzlich genannte Zielkombination
PP-OCRv6 + Qwen3-8B und PaddleOCR-VL-1.6 ist weiterhin nicht integriert.

### Wissenschaftliche Verfahrensauswahl (10.11., implementiert und verifiziert)

- **Implementiert und getestet:** `selection_config.py`, `selection_sample.py`,
  `selection.py`, `selection_report.py`, CLI `participant-bench selection
  {inventory,freeze,run,compare}` und `software/configs/selection.yaml`.
  Evidenzmatrix mit harten Ja/Nein/Offen-Bedingungen, konfigurierbaren Gewichten,
  Quellenpflicht für numerische Bewertungen und keinem Gesamtscore bei Lücken.
  Geprüfte Vorbenutzung/Abhängigkeitsgruppen, SHA256-IDs, Seed 42, feste Stichprobe
  (Ziel 40 Listen), gruppierter vorhandener Splitter und gesperrte finale Testdaten.
  Plan versiegelt Metadaten, Profile, Grundprompts, Code, Locks und relevante Pakete.
- **Aktiv konfiguriert:** ausschließlich neuer, expliziter Auswahlpfad. Die sechs
  Hauptverfahren in `benchmark.yaml` sowie `local.yaml`, Assist-Profil und
  API-Konfigurationen bleiben unverändert. Keine reduzierte Hauptkonfiguration.
  Optionale neue Inferenz verwendet bestehende lokale Profile ohne Referenz.
- **Bestehende Evaluation erweitert, keine zweite Feldpipeline:** optionaler
  Dokumentfilter in `roster_benchmark/evaluation.py` und optionales
  `score_original_roles=True` in `course_metrics`. Primär Original-Namensrollen
  auf unveränderten referenzgestützten Paaren; zusätzlich neue Paarung ohne Swap
  und referenzgestützter Swap-Vergleich. Defaults bestehender Auswertungen bleiben
  erhalten. Fehlende/gescheiterte/nicht verfügbare Ergebnisse bleiben sichtbar;
  keine günstige Schnittmenge mit kleinerem Nenner. `ocr_raw` nur diagnostisch.
- **Anhand vorhandener Referenzartefakte nachgewiesen:** lokale Gegenprobe
  `software/runs/selection-dev-20261110-v3/comparison/report.html`, ohne neue
  OCR-/Modellaufrufe. Quellen `20261110T110642Z-d0abb263` und Assist
  `20261110T111751Z-9b5da18c`. Eine vorbenutzte Entwicklungs-PDF, zwei Seiten,
  eine Gruppe, 18 Referenzpersonen, 72 Referenzfelder; null unabhängige Pilotlisten.
  Gleiche tatsächliche Laufbilder, Profile und Grundprompts geprüft; alle
  CSV-/JSON-Zähler der 18 Kandidaten-/Bewertungsansichten konsistent.
  Vorläufige Rollenbesetzung: `docling`, `paddle_llm`, `vlm`; optional `ocr_vlm`.
  Keine allgemeine Qualitäts-/Geschwindigkeits- oder finale Auswahlbehauptung.
- **Dokumentiert:** `software/docs/method-selection.md` und
  `method-selection-status.md`, relevante READMEs, Methodikabschnitt in
  `bachelorarbeit/chapters/03_methodik.tex`, fünf verifizierte Primärbelege in
  `verified_sources.bib`. Zotero-Export und übergeordnete Forschungsfrage unverändert.
- **Prüfstand:** 18 neue gezielte Tests; 693 lokale Volltests in 55,72 s,
  48 API-Tests in 7,78 s, Ruff bestanden. LaTeX/BibTeX erfolgreich (29 Seiten),
  Methodikseiten visuell geprüft; keine fehlenden Zitate oder übervollen Boxen.
  Wegen Windows-Pfadauflösung benötigte TinyTeX den genehmigten lokalen Build
  außerhalb der Sandbox. Keine Downloads oder Toolchainänderungen.
- **Offen / nächster Schritt:** unabhängiges Inventar mit geprüften Gruppen und
  Vorbenutzung sowie 30–50 Pilotlisten erstellen; Stufe-A-Nachweise für
  Speichergrenzen und konkrete zulässige Nutzung sowie Ressourcen-/Aufwandsdaten
  ergänzen. Korpusreferenz ist ohne Prüfung keine Seiten-/Handschrift-Ground-Truth.
  Das bestehende Assist-Serializerformat enthält derzeit Rollen/Überschriften und
  verankerte Zeilen, keine vollständige TableFormer-Zellgeometrie; ältere Aussagen
  dazu weiter unten sind überholt.

### Optionale Docling-VLM-Hybridstufe (`docling-vlm`, `vlm_assist`) ohne Veränderung der `docling`-Baseline (10.11.)

Implementiert, getestet, als separates Ablationsprofil (`software/configs/docling-vlm.yaml`)
konfiguriert und anhand der gecachten Referenzartefakte nachgewiesen:
1. **Strikte Kapselung der `docling`-Baseline (`config.py`, `structure.py`, `software/configs/docling-vlm.yaml`):**
   - `StructureConfig` in `config.py` besitzt den expliziten Opt-in-Schalter
     `vlm_assist: bool = False` (Standardwert `False`).
   - Im Hauptvergleich (`main_comparison: true`, `software/configs/benchmark.yaml` sowie
     `software/configs/docling.yaml`) bleibt `vlm_assist` auf `False`; ein Einschalten
     von `vlm_assist: true` bei `main_comparison: true` wird durch den Validator in
     `Config.unique_methods` mit einem `ValueError` abgelehnt.
   - `recognition_key` in `structure.py` schließt `vlm_assist` aus dem
     Erkennungs-Cache-Schlüssel aus, sodass `docling` und `docling-vlm` denselben
     warmen TableFormer-Erkennungs-Cache nutzen.
   - Separates Konfigurationsprofil `software/configs/docling-vlm.yaml`
     (`extends: benchmark.yaml`, `main_comparison: false`, `methods: [docling]`,
     `structures.docling.vlm_assist: true`) angelegt.
2. **Ressourcenschonende, selektive Docling+VLM-Hybridstufe (`hybrid.py`, `runner.py`):**
   - Sequenzielle GPU-Ausführung für 16 GiB VRAM: `runner.py` entlädt zunächst den
     `docling`-Subprozess (`model.close()`) vollständig, bevor bei aktivem `vlm_assist`
     das vorhandene lokale VLM (`Qwen/Qwen3-VL-4B-Instruct`, `models.vlm`) geladen wird.
   - `needs_docling_vlm_assist` prüft pro Seite, ob unvollständige/unsichere Namensfelder,
     OCR-Artefakte (`_`, `|`, `…`), Stufe-2-Geometrie-Fallbacks oder nicht zugeordnete
     Tabellenzeilen vorliegen. Vollständig und sicher gelesene Maschinenschrift-Seiten
     (`state == "read"`, `reasons = ["all_docling_rows_complete_and_read"]`) werden ohne
     VLM-Aufruf übersprungen (`status = "skipped_complete_docling"`).
   - `serialize_docling_hints` übergibt die TableFormer-Zellgeometrie, Spaltenzuordnung
     und vorläufigen Docling-Zeilen im Format `docling-vlm-assist-v1` an das VLM und
     nutzt `vlm_cells.py` (`parse_visual_response`) sowie `DocumentNameOrders` und
     `filter_page_people`.
   - `merge_docling_vlm_participants` bewahrt verankerte, hochkonfidente gedruckte
     Docling-Felder (`provenance = "docling"`), ergänzt/korrigiert unsichere, fehlende
     oder handschriftliche Felder (`provenance = "docling_vlm_assist"`,
     `assignment_rule = "docling_vlm_hybrid_cell"`) und fügt vom TableFormer übersehene
     handschriftliche Zeilen (`assignment_rule = "docling_vlm_hybrid_row"`) hinzu.
3. **Provenance-Kennzeichnung in Rohdaten und Berichten (`structured_mapping.py`, `table_mapping.py`, `report.py`, `roster_benchmark/error_report.py`):**
   - Jedes Feld in `row_evidence` trägt `provenance = "docling"` bzw.
     `provenance = "docling_vlm_assist"` (inkl. `original_docling_value` und
     `original_docling_state`).
   - `error_report.py` gibt `provenance` und `original_docling_value` in
     `diagnose_field`, `error_analysis/fields.json` und auf den HTML-Fehlerkarten aus;
     `runner.py` und `report.py` weisen Laufzeiten (`vlm_assist_seconds`), Aufrufzahlen
     und Modellnutzung separat aus.
4. **Nachweis:**
   - **Live-End-to-End-Lauf über das Testframework (`software/runs/20261110T111644Z-aa89a376` -> Auswertung `software/testframework/ergebnisse/20261110T111751Z-9b5da18c/`):**
     Auf `140829.pdf` überspringt `docling-vlm` Seite 1 (Maschinenschrift) in `0,1 s` aus dem warmen TableFormer-Cache mit `0` VLM-Aufrufen (`36` Felder mit `provenance="docling"`) und ruft `Qwen3-VL-4B-Instruct` nur für Seite 2 (Handschrift-Folgeseite, `1` VLM-Aufruf in `34,7 s`, `27` Felder mit `provenance="docling_vlm_assist"`) auf. Gegenüber der reinen `docling`-Baseline (`software/testframework/ergebnisse/20261110T101647Z-c41da01d/`) steigt der Levenshtein-Feld-F1 live von `65,19 %` auf **`77,77 %` (`+12,58 Prozentpunkte`)**, die exakten Felder steigen von `28/72 (38,89 %)` auf **`35/72 (48,61 %)`** (strikt ohne Swap-Toleranz von `22/72` auf **`28/72`**), die zugeordneten Teilnehmer steigen von `16/18` auf **`18/18` (`0` fehlend, `0` überzählig)** und die Vor-/Nachnamen-Dreher sinken von `6` auf **`1`** bei einer Gesamtlaufzeit von **`62,3 s`** (gegenüber `88,1 s` bei `vlm` und `110,7 s` bei `ocr_vlm`).
   - Auf den gecachten Artefakten zu Dokument `140829` (`20261110T085608Z-d06794be` +
     VLM-Ausgabe aus `20261110T100955Z-3cb60325`) steigen die exakten Felder von
     `28/72 (38,89 %)` auf `41/72 (56,94 %)` und der Gesamtscore (Best-Fit-F1) von
     `65,19 %` auf `82,76 %`.
   - Alle 675 lokalen Unit- und Regressionstests (`pytest software/tests`, inkl. 2 neuer
     Tests in `test_unified_pipelines.py`) sowie `ruff check` bestanden.

### Zeilenindividuelle Vorname-/Nachname-Erkennung bei fehlenden Überschriften und wechselnder Reihenfolge (10.11.)

Implementiert, getestet, aktiv konfiguriert und anhand gecachter sowie synthetischer
Referenzdaten nachgewiesen:
1. **Zeilenindividuelle Priorität vor Spalten-Default (`name_parts.py`, `document_names.py`, `structured_mapping.py`, `table_mapping.py`):**
   - `name_parts.py` klassifiziert Namensteile deterministisch (ohne LLM und ohne
     Nutzung der Ground Truth) über explizite Kommatrennung
     (`explicit_surname_comma_given_name`), Adels-/Namenspräfixe (`von`, `van`, `de`,
     `del`, `da`, `von der`, `van der` usw.), deutsche/internationale Vornamen- und
     Nachnamenindikatoren sowie morphologische Nachnamensuffixe (`classify_name_pair`,
     `lexical_given_family`, `lexical_family_given`).
   - Eindeutige Zeilenbelege (`"Max Mustermann"`, `"Schmidt, Anna"`, `"Weber Lukas"`,
     `"Julia Fischer"`) haben sowohl in `split_combined_name`, `structured_mapping.py`
     und `table_mapping.py` als auch in `DocumentNameOrders.prepare_assignment` und
     `DocumentNameOrders.apply` (`document_names.py`) strikten Vorrang vor der globalen
     Spalten-/Dokumentorientierung.
   - Die spaltenweite Mehrheitsorientierung (`infer_column_tiebreaker`,
     `_assignment_tiebreaker`, `_page_tiebreaker`) greift ausschließlich als
     Tie-Breaker bei echten mehrdeutigen Zeilen (z. B. zwei Vornamen als Gesamtname wie
     `"Thomas Martin"` oder zwei unbekannte Tokens) und überschreibt niemals eine
     bereits eindeutig klassifizierte Nachbarzeile.
   - Kopflose Tabellen (`partial_identity_fallback` und `_two_column_headerless_fallback`
     in `structured_mapping.py`) unterstützen nun sowohl kombinierte Namensspalten als
     auch zwei benachbarte unbenannte Namensspalten mit zeilenweise wechselnder
     Reihenfolge (ab mindestens zwei belegten Personen-Zeilen).
2. **Optimierung der bestehenden LLM-/VLM-Verfahren (`document_names.py`, `models.py`, `unlimited_assignment.py`):**
   - Die Systeminstruktionen für `ocr_llm`, `paddle_llm`, `vlm` und `ocr_vlm` weisen
     das Modell explizit an, bei fehlenden Spaltenüberschriften oder zeilenweise
     wechselnder Eintragungsreihenfolge (`"Vorname Nachname"`, `"Nachname Vorname"`,
     `"Nachname, Vorname"`) jede Zeile individuell semantisch zu prüfen und die
     dokumentweite `name_order` als Tie-Breaker für mehrdeutige Zeilen zu verwenden.
   - `DocumentNameOrders.prepare_assignment` und `DocumentNameOrders.apply` überschreiben
     eine zeilenindividuell stimmige LLM-/VLM-Zuordnung nicht mehr durch einen starren
     spaltenweiten Swap; `docling` und `ocr_raw` bleiben unverändert ohne LLM.
3. **Transparente Swap-Diagnose (`roster_benchmark/error_report.py`):**
   - `diagnose_field` weist verbleibende Vor-/Nachname-Vertauschungen ohne aktive
     Swap-Toleranz explizit als eigene Fehlerkategorie `name_swap`
     (`"Vor-/Nachname-Vertauschung (Swap)"`, `certainty="proven"`,
     `stage="name_role_assignment"`) aus und kennzeichnet durch Swap-Toleranz
     aufgefangene Treffer transparent mit `name_swapped=True`.
4. **Nachweis:**
   - Auf dem gecachten Referenzlauf zu Dokument `140829` (`software/runs/20261103T084429Z-e2834b34/docling`)
     sinkt `name_swapped_participants` für `docling` von `6` auf `0`; die Anzahl
     exakter Felder **ohne** Evaluations-Swap-Toleranz (`compare_name_orientations=False`)
     steigt auf diesem Dokument von `7` auf `15` (und im Gesamtlauf über 72
     Referenzfelder von `20/72 (27,78 %)` auf `28/72 (38,89 %)`, identisch zum Wert mit
     aktiver Swap-Toleranz).
   - Alle 673 lokalen Unit- und Regressionstests (`pytest software/tests`, inkl. 3 neuer
     Tests in `test_document_names.py` und `test_extraction_errors.py`) sowie
     `ruff check` bestanden.

### Ausbalancierte Pipeline für gemischte Dokumente in `ocr_llm` und `docling` (10.11.)

Konfiguriert, implementiert, getestet und anhand des gemischten Referenzdokuments
(`140829.pdf`, Seite 1: 8 maschinenschriftliche + 1 handschriftlicher Eintrag,
Seite 2: 9 handschriftliche Einträge ohne eigene Spaltenkopfzeile) nachgewiesen:
1. **Zerstörungsfreie Vorverarbeitung (`image_preprocessing.py`, `ocr.py`, `docling_backend.py`):**
   Lokale Hintergrundnormalisierung (`MORPH_CLOSE` mit `25×25`-Kernel und
   Graustufen-Division `cv2.divide`) vor der Otsu-Schwelle in `remove_grid_lines`
   ersetzt die bisherige globale Binarisierung. Dadurch bleiben grau hinterlegte
   Tabellenkopfzeilen (Median-Grauwert ~169 auf Seite 1) vollständig erhalten,
   während ausschließlich echte Tabellenlinien (`40×1` / `1×40`) auf dem
   hintergrundnormalisierten Graustufenbild geweißt werden. Zudem OCR-Ligaturvarianten
   (`benutzemame`, `teilnehmemame` in `unlimited_assignment.py` sowie `signetur`
   in `column_headers.py`) ergänzt, idempotentes Wrapping in `docling_backend.py`
   abgesichert und `image_preprocessing.py` in die `OCR`-Cache-Identität (`ocr.py`)
   aufgenommen.
2. **Zweistufiges Beobachtungs- und Evidenz-Modell (`ocr_layout.py`, `ocr_evidence.py`, `models.py`, `unlimited_assignment.py`):**
   In `ocr_layout.py` werden unterhalb erkannter Tabellenkopfzeilen auch
   niedrigkonfidente/handschriftliche Zeilen in den Textspalten (`selection_hint="unclassified_observation"`)
   mit zell- und zeilenweiser `ocr_confidence` an `ocr_llm` übergeben, während
   Vor-Tabellen-Metadatenzeilen ausgeschlossen werden. `ALL_ROW_INSTRUCTIONS` in
   `models.py` wird nun auch im Standardmodus `pattern` aktiviert, sobald
   unklassifizierte oder geerbte Zeilen im Prompt enthalten sind. Randartefakte
   (`_`, `|`) an Tokens in `models.py`, `unlimited_assignment.py` und
   `ocr_evidence.py` blockieren den Literalbeleg nicht mehr; niedrigkonfidente
   (`< 30`) oder partielle Belege werden konsistent als `state="uncertain"` markiert.
3. **Selektives Geometrie-Fallback mit festem Spaltenkontext (`column_context.py`, `structured_mapping.py`):**
   `column_context.py` speichert die normierten Spalten-X-Intervalle (`column_intervals`)
   und `text_width` der ersten Teilnehmerseite und erlaubt auf Folgeseiten neben
   exakter Spaltenanzahl auch kompatible Textspalten-Präfixe
   (`same_text_column_prefix_geometry`, wenn auf Folgeseiten nur nachgelagerte
   Signaturspalten entfallen). `structured_mapping.py` führt für `docling`
   (weiterhin strikt ohne LLM) ein zweistufiges Mapping aus: Stufe 1 übernimmt
   reguläre TableFormer-Zellen unverändert; Stufe 2 ergänzt ausschließlich
   leere/nicht zugeordnete Felder sowie verwaiste OCR-Rohbeobachtungen (`ocr_cells`)
   unterhalb der Tabelle über Y-Überlappung und feste Spalten-X-Intervalle als
   `state="uncertain"`.
4. **Nachweis (Validierungslauf `software/runs/20261110T083413Z-10042efe/`, Auswertung `software/runs/validation_balanced_pipeline/20261110T083532Z-dbdf20c4/` ggü. Baseline `20261106T080030Z-f1e4fa77/`):**
   - `ocr_llm`: zugeordnete Teilnehmer `9 → 17` (Seite 1: `9`, Seite 2: `0 → 8`),
     exakte Felder `25/72 (34,72 %) → 29/72 (40,28 %)` (`user_id` `7 → 8`,
     `short_code` `0 → 3`), fehlende Felder `47 → 24`, zusätzliche Felder `0`,
     Levenshtein-Feld-F1 (Best-Fit) `53,15 % → 64,85 %` (konservativ `53,15 % → 56,48 %`).
   - `docling`: zugeordnete Teilnehmer `8 → 16` (Seite 1: `9` über explizite
     Kopfzeile statt Fallback, Seite 2: `0 → 7` über Spaltenvererbung + Stufe-2-Fallback),
     exakte Felder `22/72 (30,56 %) → 28/72 (38,89 %)` (`first_name` `8 → 10`,
     `last_name` `8 → 9`, `short_code` `0 → 3`), fehlende Felder `48 → 17`,
     zusätzliche Felder `0`, Levenshtein-Feld-F1 (Best-Fit) `45,83 % → 65,19 %`
     (konservativ `45,83 % → 55,43 %`).
   - Alle 670 lokalen Unit- und Regressionstests (`pytest software/tests`, inkl.
     neuer synthetischer Tests für graue Kopfzeilen und gemischte Seiten +
     Folgeseite) sowie `ruff check` bestanden.

### Umgebungsprüfung und Verifikation des lokalen Testframeworks (09.11.)

Lokale Umgebung verifiziert: Python 3.12.15, `uv 0.13.1`, CUDA aktiv (NVIDIA
GeForce RTX 4090 Laptop GPU), `uv sync --locked --extra models --offline` ohne
Fehlbestand (71 Pakete aufgelöst, 55 geprüft). Isoliertes Verzeichnis
`software/api_firmen_pc/` unberührt gelassen. Minimal-invasiv behoben:
Berechtigungsfehler (`PermissionError`) auf fremden System-Temp-Ordnern
(`pytest-of-Marco`) und altem `.pytest_cache` sowie relative Pfadauflösung beim
Aufruf von `pytest software/tests` aus dem Repository-Root durch
`cache_dir = ".cache/pytest_cache"` in `software/pyproject.toml` und neues
`software/tests/conftest.py` (setzt Arbeitsverzeichnis `software/` und lokales
`basetemp` unter `.cache/pytest_tmp`). Zusätzlich `PYTHONUTF8=1` und
`PYTHONIOENCODING=utf-8` in `software/start_testframework.cmd` ergänzt.
Alle 668 lokalen Unit-/Regressionstests (`pytest software/tests`, 59,65 s) und
`ruff check` bestanden. Testframework-Vorabprüfung (`--pruefen`), synthetischer
Vergleichslauf (`20261109T120211Z-d892972b`, Levenshtein-Feld-F1 82,69 %),
synthetischer End-to-End-Lauf mit `ocr_raw` und `docling`
(`20261109T120326Z-beeb4b0a`, Docling 100,00 % / 11 von 11 Referenzfeldern exakt)
sowie Standardlauf mit `ocr_raw` (`20261109T120951Z-0d00bc7a`) fehlerfrei mit
Exit-Code 0 und vollständigen HTML-/JSON-/CSV-/XLSX-Artefakten abgeschlossen.

### Extraktionsqualität und separate Fehleranalyse (06.11.)

Ausgangsbericht `software/testframework/ergebnisse/20261106T081128Z-0011a735/`,
Quelllauf `software/runs/20261106T080030Z-f1e4fa77/`. Bestätigt: OCR-LLM auf
Seite 2 übergibt alle 51 Wörter, Modell liefert null Personen; Docling hält
66 Beobachtungen, aber keine verlässliche Spaltenzuordnung und null Personen.
Paddle erkennt Organisationszellen, das LLM lässt deren Zielfeld leer.
Implementiert: konservative Ergänzung fehlender skalarer Felder vorhandener
Personen ausschließlich aus einer einzelnen aktuellen OCR-Zelle innerhalb
gemessener, durch Überschriften belegter Spaltengrenzen; kompatible Übernahme
innerhalb derselben PDF. Unsicherheitsmarkierung statt Confidence-Löschung.
Neue Funktion `complete_observed_cells` in `structure_assignment.py`, Integration
in `unlimited_assignment.py`; sieben ergänzte Zellen auf der zweiten Paddle-Seite.
Kontrollierter Replay und zwei neue lokale LLM-Antworten bestätigen: Paddle
38 → 40 korrekt, 15 → 20 falsch, 19 → 12 fehlend; 18 Personen unverändert.
Alle bisherigen Treffer und Referenzpaarungen bleiben erhalten. Recall steigt
52,78 → 55,56 %, exakter F1 fällt 60,80 → 60,61 %; fünf zusätzliche falsche
Werte sind ein relevanter Zielkonflikt, keine uneingeschränkte Verbesserung.
OCR-LLM bleibt 23/72 exakt, Docling 19/72; dort keine neue Qualität behauptet.
Aktiver Schritt nur im räumlichen Zuordnungspfad; keine unsicheren Docling-
Spaltenrollen ergänzt, keine Modellgewichte oder Referenzen geändert.
Neue `roster_benchmark/error_report.py` wird über `detail_report.py` erzeugt,
mit statischer verlinkter HTML-Seite, sechs Filtern, OCR-Belegen, lokalen Crops
und expliziter Beleglage. Kursreferenzen ohne Paarung bekommen keine erfundene
Seitenzuordnung. Ausgabe folgt der PDF-/Seiten-/Modellreihenfolge.
Lokaler Vergleich: `software/runs/extraction-quality-20261106-final/report.html`,
Analyseseite in `after/extraction_errors.html`, Herkunft/Zähler in `qa.json` und
`comparison.json`. Neuer realer Paddle-Zuordnungslauf:
`software/runs/extraction-quality-20261106-live/`, Auswertung daneben in
`software/runs/extraction-quality-20261106-live-comparison/` (88,29 s nur Zuordnung,
zwei Generierungen, keine erneute OCR; keine neue End-to-End-Zeit behauptet).
668 lokale Volltests (48,80 s), 48 API-Tests (8,07 s) und 41 gezielte Tests
(1,41 s) bestanden; Ruff ohne Befund. Filter mit lokalem
Node ausgeführt; grafische Sichtprüfung wegen fehlendem Computer-Use-Laufzeitpfad
nicht möglich. Zahlen von HTML-Feldfällen, CSV und JSON-Metriken stimmen überein.
Dokumentation: `software/docs/extraction-error-analysis.md`.
Offen bleiben OCR-Handschriftqualität, belastbare native Folgetabellen und
unabhängige Referenzlokalisierung; keine erfundenen OCR-Ursachen bei fehlenden Belegen.

### Vollständige OCR-Beobachtungen und Verlustdiagnose (03.11.)

Neuer Auftrag aus Anhang `b06f9e5e-397e-49b1-a021-d44ca755020f`.
Ausgangspunkt `software/testframework/ergebnisse/20261103T103940Z-910665bc/`,
Quelllauf `software/runs/20261103T101357Z-d77317f7/`.
Nachgewiesen: Tesseract Seite 2 hat 51 Wörter/10 Zeilen; alle zehn sind im
tatsächlichen LLM-Eingang, Modellantwort enthält eine Person, keine spätere
Zeilenverwerfung oder Trainerausschlüsse. Docling hat 66 Zellen auf Seite 2,
native Tabelle 6×3, keine zuverlässigen Überschriften, keine Teilpersonen.
Keine Confidence-Löschung in den geprüften Tesseract-/Docling-CLI-Pfaden.

Implementiert und aktiv: zusätzliche Docling-Erfassung vor
SDK-Zusammenführung (Überlappung mit PDF-Text kann OCR-Zellen sonst verdrängen),
unabhängiges Beobachtungsregister mit Originaltext/Score/Geometrie/Quellbeleg,
Ausgabe nicht zugeordneter Texte und Zuordnungsgründe im Hauptbericht/JSON/CSV.
Fehlende/ungültige Confidence verwirft kein Wort. Hauptprompt v24, OCR-Cache v3,
nativer Mapper v7 mit Zeilenentscheidungen. Das kompakte Zeilenprotokoll umging zuvor
die vorhandene Unsicherheitsmarkierung unter Score 30; auch dort bleiben Werte
jetzt erhalten und werden bei niedrigem Score als unsicher markiert.

Realer Versuch `software/runs/20261103T135955Z-83a79dcb/`: neue OCR-/Docling-
Auslesung derselben zwei Bilder und zwei lokale Text-LLM-Antworten plus eine
Namensentscheidung. Vollständige Zeilenvariante 17 statt 10 Personen, aber nur
24 statt 25 exakte Felder, 19 statt 12 falsche; nicht als Standard übernommen.
`models.ocr_llm.ocr_row_selection` ist deshalb standardmäßig `pattern`, `all`
bleibt eine explizite Versuchsvariante. Rohbeobachtung und Diagnose sind immer aktiv.
Die regulären Eingabe-/Systemtexte sind auf beiden Seiten gegenüber `f90b397`
identisch; Gleichheitsprüfung separat gespeichert. Eine Benutzer-ID allein genügt
bei verlässlich zugeordneter ID-Spalte; ohne diesen Beleg bleibt die Namensprüfung.
Vollständig verworfene Modellzeilen werden mit Evidenzgrund ausgewiesen.
Separater negativer Vergleich der Versuchsvariante:
`software/runs/observation-retention-20261103-all-rows/comparison/report.html`.
Regulärer, konservativer Vergleich mit eingefrorenen bisherigen LLM-Antworten
und neuer Confidence-/Belegprüfung:
`software/runs/observation-retention-20261103-checked/comparison/report.html`.
Standard behält OCR-LLM 25/72 und Docling 19/72 exakt, keine verlorenen Treffer,
keine neuen nachgewiesenen korrekten Felder. Die vollständige Beobachtungsansicht
steht daneben in `source/report.html`. Historische Rohantworten/Referenzen unverändert;
JSON-/CSV-/Excel-Zähler und HTML-Beiträge gegengeprüft, `qa.json` gespeichert.
Docling vor/nach SDK-Zusammenführung 153/153 bzw. 66/66 Zellen; kein tatsächlicher
SDK-Verlust auf dieser bildbasierten PDF. Überlappungsverlust bei PDF-Text ist
als genereller SDK-Pfad nachgewiesen und synthetisch abgesichert.
652 lokale Volltests in 49,23 s, 48 API-Tests in 7,64 s und zuletzt
107 gezielte Tests in 2,57 s bestanden; Ruff ohne Befund.
Abschlussbericht: [software/docs/ocr-observation-retention.md](software/docs/ocr-observation-retention.md).
Weiterhin offen ist die eigentliche Handschriftqualität bzw. sichere Zuordnung
bei fehlenden Überschriften; keine zusätzlichen Modelle, Downloads oder Trainings.

### Dokumentbezogene Überschriften auf Fortsetzungsseiten (03.11.)

Zusatzauftrag aus Anhang `570ba3b0-a3be-432d-a8df-227d0fdda13d`.
Implementiert ist eine gemeinsame Kompatibilitätsprüfung für die bestehenden
Docling- und räumlichen LLM-Mappingkontexte sowie Tesseract-Zeilenanreicherung.
Zustand enthält ausschließlich Überschriften, Feldrollen, Dokument-ID, Quellseite
und normalisierte Geometrie. Übernahme verlangt dieselbe PDF, eine frühere Seite,
gleiche Spaltenzahl und vergleichbare gemessene Geometrie; bloße Seitenformatgleichheit
oder Modellwerte früherer Personen reichen nicht. Neue Überschriften haben Vorrang.
Neue aktuelle Überschriften ersetzen alte Rollen; mehrdeutige Überschriften
blockieren veralteten Kontext. Leere Seiten erhalten den Zustand. Fortsetzungs-
Herkunft steht im Hauptbericht/CSV und in den nativen bzw. LLM-Zuweisungsbeweisen.
Im Hauptprofil über die bestehenden nativen/räumlichen Pfade aktiv; keine neue
Modell- oder OCR-Konfiguration. Frühere Nachbearbeitungszustände werden bei
Neuzuordnung archiviert, nicht auf neue Personenwerte angewendet.

627 lokale Volltests in 166,99 s, 48 API-Tests in 18,99 s und abschließend
61 gezielte Tests in 13,45 s bestanden; Ruff und Berichtszähler geprüft.
Realer Paddle-Lauf mit zwei neuen lokalen LLM-Aufrufen bei identischer nativer
OCR: gegenüber dem reparierten Ausgangsstand 38/72 exakt unverändert,
15 → 19 falsche und 19 → 15 fehlende Felder. Keine zusätzlichen Teilnehmer,
alle früheren Treffer und maschinenschriftlichen Werte erhalten. Vier weitere
Organisationswerte sind falsch; kein realer Qualitätsgewinn behauptet.
Dieselbe neue Antwort ohne geerbte Positionsprüfung liefert 28 statt 19 falsche
Felder. Die Strukturprüfung verhindert damit netto neun falsche Zuordnungen
gegenüber dieser Ablation, ohne mehr exakte Treffer zu liefern. Tesseract/Docling
haben hier keine eindeutigen Überschriften; dort keine neue Übernahme/Treffer.

Abschlussbericht: [software/docs/document-columns.md](software/docs/document-columns.md).
Lokale Schlussauswertung `software/runs/document-columns-20261103-final/comparison/report.html`,
Ablation `software/runs/document-columns-20261103-ablation/comparison/report.html`,
Prüfprovenienz `software/runs/document-columns-20261103-check/check.json`,
Modelllauf `software/runs/document-columns-20261103-paddle/` (719,40 s;
GPU parallel belegt, kein belastbarer Laufzeitgewinn). Keine neuen OCR-Aufrufe.
Unabhängige Handschrifttranskripte und weitere reale Entwicklungsdokumente bleiben
für allgemeine Qualitätsaussagen erforderlich; keine Referenz in der Extraktion.
Neue Versionen: Dokumentkontext v1, native Zuordnung v6, räumliche Zuordnung v8,
LLM-Protokoll v19/v20, Hauptprompt v23. VLM/Hybrid inhaltlich unverändert.

### Handschriftauftrag vom 03.11.: Datenerhalt und kontrollierte OCR-Proben abgeschlossen

Ausgangspunkt `software/testframework/ergebnisse/20261103T092511Z-5be3affb/`,
Quelllauf `software/runs/20261103T091220Z-9a1bd0fb/`. Nutzer bestätigt, dass die
Excel-Kursreferenz auch die handschriftlichen Texte enthält, aber keine
Lokalisierungen. Dokumentweiter Feldvergleich ist möglich; separate OCR-CER/WER
der Handschrift bleiben ohne geprüfte regionale/seitige Zuordnung ungemessen.

Nachgewiesener Verlust: Paddle gibt auf Seite 2 neun Personen in der gespeicherten
LLM-Antwort aus; ein fehlendes Einzelzielfeld ließ bislang alle neun an der
Schema-Prüfung scheitern. Optionale fehlende Felder bleiben jetzt unbekannt;
Literal-, Positions-, Rollen- und Typprüfungen bleiben aktiv. Protokoll v17/v18.
Native Konfidenzen und Textbelege bleiben in Feldbeweisen, niedrige Scores und
sichtbare Teiltextmarker markieren `uncertain`, ohne Werte zu löschen.

Reiner Validierungs-Replay ohne neue OCR/LLM-Aufrufe:
`software/runs/handwriting-retention-20261103-final/comparison/report.html`.
Paddle 9 → 18 Personen, 29 → 38 exakte Felder, 7 → 15 falsche und 36 → 19
fehlende Felder bei identischem Referenznenner 72. Alle 29 bisherigen Treffer
erhalten; maschinenschriftliche Werte der ersten Seite unverändert. Das ist
Datenerhalt, keine verbesserte OCR-Erkennung. Zusätzliche Unsicherheit sichtbar.

OCR-Voruntersuchung `software/runs/handwriting-probe-20261103/`: sieben
Tesseract-Varianten, 24 native Zellausschnitte und kleine Paddle-/Docling-Proben,
insgesamt 44 zusätzliche Erkennungsaufrufe; keine neuen Gewichte oder Trainings.
Zusätzliche Paddle-3200-Probe mit zwei weiteren Aufrufen separat unter
`software/runs/handwriting-paddle-3200-20261103/`; keine Verbesserung belegt.
Ohne lokalisierte Transkripte keine OCR-Siegerwahl. Docling ohne Linienentfernung
mit/ohne FULL_PAGE verliert hier die bisherige Teilzuordnung; nicht übernehmen.
Keine globale Vorverarbeitungsänderung. **72 gezielte, 609 lokale Volltests in
81,90 s und 48 API-Tests in 17,60 s bestanden**, Ruff ohne Befund.
Abschlussbericht: [software/docs/handwriting-optimization.md](software/docs/handwriting-optimization.md).
Replays behalten identische OCR-/LLM-Antworten und maschinenschriftliche Werte;
Validierungsstufen, JSON-/CSV-/Excel-Zähler und HTML-Beiträge konsistent.
Zusätzlich ausgegebene Werte enthalten 13 nichtleere unsichere Felder. Höherer
Recall bei geringerer Precision offen ausgewiesen. Kein neuer LLM/VLM/HTR-Lauf,
kein verstecktes Verfahren und kein Qualitätsversprechen für echte Handschrift.

### Gesamtauftrag vom 03.11.: Docling, Metrikprüfung und vereinheitlichte Berichte

Aktueller Ausgangsvergleich: `software/testframework/ergebnisse/20261103T081036Z-c0340c5a/`,
Quelllauf `software/runs/20261103T075704Z-ae365514/`. Beide Docling-Seiten haben
OCR und native Tabellen, aber keine erkannten verwertbaren Spaltenüberschriften;
der bisherige deterministische Mapper gibt deshalb null Personen aus.
Ein begrenzter nativer Fallback erhält wiederholte Namens-/Nummernzellen als
unsichere Teilpersonen. Keine Organisations-/Signaturspalten geraten; keine Referenz
in der Extraktion. Praktischer regulärer Lauf `software/runs/20261103T084429Z-e2834b34/`:
9 unsichere Teilpersonen auf Seite 1, weiterhin 0 auf Seite 2; 19/72 exakt,
6 falsche, 47 fehlende Felder im Kursvergleich. Die vorhandene isolierte Laufzeit
wurde geladen; beide OCR-/TableFormer-Ergebnisse kamen aus dem validierten Cache.
Keine neuen Erkennungsaufrufe oder Downloads, keine sichere Organisationszuordnung.

Nachgewiesener Bewertungsfehler: maskierte Modell-IDs konnten lesbare Referenz-IDs
aus dem Nenner entfernen. Korrigiert im Kurs- und älteren Excel-Vergleich.
Fehlende Teilnehmer waren bereits berücksichtigt, die Soft-F1-Formel ist korrekt.
Neue Zähler trennen falsch/fehlend/zusätzlich, bekannte Leerzellen und unbekannte
Referenz; optionale Statusspalten dokumentieren explizite Referenzzustände.
Technischer Erfolg und bedingte Auswertung vollständig erfolgreicher Kurse separat.
Namensgruppenvergleich beider Orientierungen im aktiven Testframework eingeschaltet;
Rohwerte und Reihenfolge bleiben erhalten, Tausche werden protokolliert.
Metrikversion `roster-levenshtein-v5-reference-denominators`. Die Seiten-Ground-Truth
erhält getrennte Informations-/Leerzellenmetriken, WER und konsistente CER bei
unklaren Modellwerten. Historische Allfeldmetriken bleiben daneben erhalten.

Abschlussbericht und wissenschaftliche Empfehlungen:
[software/docs/evaluation-audit.md](software/docs/evaluation-audit.md).
Lokale neue Ansichten: `software/runs/evaluation-audit-20261103-final/report.html`
und darunter `repaired-docling/report.html`. Der Audit isoliert Regeländerung,
Namenstausch und neue Docling-Ausgaben; die anderen fünf Verfahren wurden nicht
erneut erkannt. `audit.json` belegt unveränderte historische Dateien und tatsächliche
Laufbild-Hashes. JSON/CSV/Excel/HTML-Zähler und Referenznenner wurden gegengeprüft.
Der Namenstausch erklärt die Scoreänderungen bei VLM/Hybrid; keine verbesserte
Modellerkennung behaupten. Aktuelle Referenz ohne maskierte Modell-IDs:
die reine Korrektur dieser Ausschlussregel ändert dort keine Scores.
Abschließende Prüfung: **591 lokale Tests in 106,49 s**, **48 API-Tests in 10,46 s**,
Ruff und Berichtszähler konsistent. API-Vorlage besitzt dieselben Matchingoptionen;
kein API-Modellaufruf. Offene Grenze bleibt die sichere Erkennung der Folgeseite
und eine unabhängige manuell geprüfte Seiten-/Handschriftreferenz.

### Aufbau und Einstieg

- `software/`: Python-/uv-Projekt. Befehle für die Software aus diesem Ordner
  ausführen. Kernpaket: `software/verarbeitung/src/participant_bench/`.
- `software/vorverarbeitung/`: PDFs sammeln, nach Schulungs-ID benennen und
  Arbeitskopien vorbereiten. Originaldaten liegen in `dateien/`.
- `software/configs/benchmark.yaml`: Hauptprofil mit `ocr_raw`, `ocr_llm`,
  `paddle_llm`, `docling`, `vlm`, `ocr_vlm`.
- Gemeinsame generative Modelle: `Qwen/Qwen3-4B-Instruct-2507` für Text und
  `Qwen/Qwen3-VL-4B-Instruct` für Bild-/Hybridverfahren. Revisionen und lokale
  Pfade stehen in den Konfigurationen.
- `software/testframework/`: nachträglicher Excel-/CSV-Abgleich. Nur gleiche
  Class ID vergleichen; die Referenzspalte `Organization` ist das Kurzzeichen.
  Führende Nullen in User IDs werden im aktiven Referenzvergleich ignoriert,
  bleiben aber in den extrahierten Originalwerten erhalten.
- `software/api_firmen_pc/`: separater API-Einstieg für den Firmen-PC mit eigener
  Umgebung. Lokale Analyse und API-Betrieb getrennt halten.
- `bachelorarbeit/`: LaTeX-Quellen; eigener Bereich mit eigener README.

Weitere Einstiege: [Repository-README](README.md),
[Software-Anleitung](software/README.md),
[Verfahrensbeschreibung](software/docs/local-methods.md),
[bisherige Verifikation](software/docs/verification.md).

### Nachtrag: Ausgabereihenfolge der Anwesenheitsliste

Auf Nutzerwunsch folgen Teilnehmerausgaben der PDF-Eingabereihenfolge, der
PDF-Seite und dem ursprünglichen erkannten Eintragsindex. Die Referenz wird
nur zugeordnet und darf die Modellzeilen nicht sortieren. Reine Referenzfälle
ohne zugeordnete Ausgabe stehen nach den tatsächlichen Ausgaben; in der
Detailansicht haben sie einen eigenen Abschnitt.

Gemeinsame Darstellungsregel in `output_order.py`, verwendet vom Hauptbericht,
neuem und älterem Referenzabgleich, Detail-/Namenszuordnung und Hybrid-Feldexport.
Excel-Modellblätter erhalten die Ausgaben direkt in Quellenreihenfolge statt
einer vorherigen Gruppierung nach Referenzkursen. Matching und Bewertungsregeln
bleiben erhalten. Tests decken umgekehrte Referenzlisten, durcheinander gespeicherte
Seiten, mehrere PDFs/Kurse, zusätzliche Ausgaben und fehlende Referenzpersonen ab.
Historische Berichte und Extraktionen nicht überschreiben.
Abgeschlossen: 571 lokale Volltests und 48 API-Tests bestanden. Zwei vorhandene
reale Vergleiche mit eingefrorenen Referenzen neu dargestellt, ohne Modellaufrufe:
`software/testframework/ergebnisse/source-order-20261102/opened-report/` und
`software/testframework/ergebnisse/source-order-20261102/latest-userids/`.
Die dortige übergeordnete `validation.json` bestätigt identische Kennzahlen,
unveränderte Quelldaten und gleiche Quellenreihenfolge sämtlicher Modellzeilen.

### Nachtrag: Nachname zuerst und vollständige Namensgruppen

Auf ausdrücklichen Nutzerwunsch gilt für neue Läufe standardmäßig
Nachname → sämtliche Vornamen. Klare Spaltenüberschriften haben Vorrang.
Ein Komma trennt vollständige Gruppen; mehrteilige/mit Bindestrich verbundene
Nachnamen werden nicht am zweiten Wort abgeschnitten. `name_order.basis`
unterscheidet Dokumentbeleg und Standardannahme. Spätere klare Überschriften
können die Annahme ohne künstlichen Dokumentwiderspruch ersetzen.
Unmarkierte mehrteilige Namen bleiben bei unklarer Gruppengrenze Prüffälle;
Originaltext und bereits gelesene Gruppen bleiben erhalten.

Implementiert in `name_parts.py`, `document_names.py`, den beiden Docling-
Zuordnungen und den gemeinsamen Modellanweisungen. Promptversionen:
`participant-json-v22-family-first-name-groups`, Zellzuordnung v15/v16.
Abgeschlossen: 69 gezielte Namens-/Strukturtests, 567 lokale Volltests und
48 API-Tests bestanden. Praktischer unabhängiger synthetischer Lauf:
`software/runs/20261102T092453Z-ffe0c48d/`. Die ergänzende Inhaltsprüfung
`software/runs/name-groups-20261102/report.html` zeigt 6/6 richtige Namensfelder
bei OCR-LLM und VLM, 4/6 bei Docling. Die Docling-OCR enthält den ersten Namen
samt Komma korrekt; die native Tabelle enthält in der Namenszelle jedoch einen
Organisationscode. Das ist `cell_assignment_failed`, kein belegter OCR-Lesefehler.
Die Aufteilung bleibt unklar. Die Inhaltsprüfung verwendet dieselben vorab verfassten
Referenzwerte ohne Positionslabels und den üblichen approximativen Namens-/
Organisationsabgleich. Ursprüngliche Positionsmetriken bleiben erhalten: Die
OCR-Textzeilenboxen unterschreiten gegenüber ganzen GT-Tabellenzeilen die strenge
IoU-Schwelle und liefern dort trotz richtiger Namensstrings keine Zuordnung.
Dieser Funktionstest belegt keine allgemeine Qualität auf realen Dokumenten.
Keine historischen Rohantworten
oder Ergebnisse umschreiben; keine Namenswerte aus Referenzen übernehmen.

### Nachtrag: User IDs unter „Benutzer“

„Benutzer“ wird bereits als `personnel_number` erkannt; „Benutzername“ bleibt
eine Namensspalte. Im vom Nutzer geöffneten Vergleich
`software/testframework/ergebnisse/20261102T074721Z-1c30943c/` stammen die
Ausgaben aus `software/runs/20261102T074109Z-328a26c1/`. Damals fehlten die
Textgewichte; VLM/Hybrid lasen auf Seite 1 neun ID-Zellwerte, bezeichneten die
Spalte aber als „Nr“. Der Parser ließ deren ID-Zuordnung deshalb unklar.
Die neueren Paddle-Läufe enthalten bereits neun Benutzer-IDs auf Seite 1.

Die gemeinsame VLM-Anweisung wurde unter Promptversion
`participant-json-v21-visible-benutzer-headings` präzisiert: „Benutzer“ ist
eine ID-Spalte, eine numerische erste Spalte nicht automatisch eine Zeilennummer.
OCR-LLM erhält dieselbe explizite Feldbedeutung. Zwei Integrationstests prüfen
gefüllte Benutzer-Spalten einschließlich führender Nullen bis zum Excel-Export.
65 gezielte Tests sowie anschließend 546 lokale Volltests und 48 API-Tests
auf v21 bestanden. Der erste reale Kandidat v20 übernimmt zwar neun IDs auf Seite 1,
erfindet jedoch auf der Folgeseite eine Benutzer-Spalte über Kurzzeichen.
Dieser Kandidat wird nicht übernommen; sein gezielt beendeter Lauf
`software/runs/20261102T084044Z-e1089296/` bleibt als negativer Befund erhalten.
v21 verlangt für jede Überschrift einen auf der aktuellen Seite sichtbaren Beleg.
Die vollständige v21-Gegenprobe ist abgeschlossen:
`software/runs/user-id-validation-20261102-v21/report.html`.
Modelllauf: `software/runs/20261102T084927Z-483e59b1/`; neuer Kursvergleich:
`software/runs/user-id-validation-20261102-v21/comparison/20261102T085935Z-8c47146d/`.
Beide Bildverfahren geben auf Seite 1 neun IDs aus; davon sind acht beim VLM
und neun beim Hybrid im konfigurierten Kursvergleich exakt (führende Nullen
werden nur beim Vergleich ignoriert). Auf Seite 2 bleiben neun ID-Felder unklar;
keine Kurzzeichen werden als IDs ausgegeben. Die exakten Trefferzahlen der
übrigen Textfelder bleiben gegenüber dem alten Bericht unverändert. Gleiche
tatsächliche Laufbild-Hashes, visuelle Modellparameter und Referenz geprüft.
Keine alten Ausgaben
umschreiben oder unbelegte „Nr“-Spalten nachträglich allein nach Zahlenformat
in Benutzer-IDs umdeuten.

### Docling-/Paddle-Fehleranalyse und Organisationszuordnung

**Status: technische Umsetzung, Vergleichsläufe und Regressionstests abgeschlossen.**
Manuelle Seitentranskripte für separate
Handschriftmetriken fehlen. Die reale PDF wurde gegen die vorhandene Kursliste
bewertet; ein realer Qualitätsgewinn wurde nicht nachgewiesen. Codebasis bei
Anlage dieser Übergabe: Commit `021e763`.

Bereits implementiert:

- `column_headers.py`: zusätzliche Organisationsüberschriften, etwa
  „Org.-Einheit“, „Organisationseinheit“ und „Organizational Unit“.
- `structured_mapping.py`: deterministische Zuordnung aus nativen
  TableFormer-Zellen mit Zellbelegen, statt ausschließlich aus HTML.
- `structure_diagnostics.py`: lokale Stufendiagnose und Bild-Overlays;
  CLI `diagnose-structures`. Unbelegte OCR-Ursachen bleiben unbekannt.
- `structure_experiment.py`: kontrollierter Vergleich von FAST/ACCURATE,
  Cell Matching an/aus und optional Full-Page-OCR; CLI `structure-experiment`.
- `structure_runtime/docling_backend.py`: konfigurierbare OCR-Skalierung,
  Full-Page-OCR, Cell Matching und protokollierte effektive Optionen.
- `unlimited_assignment.py` und `structure_assignment.py`: vorbereitete
  erweiterte Übergabe von OCR-Positionen, Konfidenzen und Überschriftenrollen
  sowie Zwischenstände vor/nach der Feldvalidierung.
- `configs/structures-baseline.yaml` erhält explizite bisherige Einstellungen;
  `configs/docling-full-page.yaml` ist ein gesondertes Experiment.
- `scripts/make_structure_diagnostics.py`: synthetische Entwicklungsfälle.
  Eine simulierte Schreibschrift ist ausdrücklich keine echte Handschrift.

**Im Hauptprofil seit der Wiederaufnahme aktiviert:**

- Docling verwendet `mapping: structured`, ACCURATE und `do_cell_matching: false`.
- Paddle behält nach der praktischen Gegenprobe `assignment_format: legacy_v13`.
  Der Kandidat `positioned_v14` ist in `configs/paddle-positioned.yaml` verfügbar;
  auf Entwicklungsdaten verliert er eine Zuordnung und gewinnt keine Organisation.
  Die frühere Docling-Konfiguration bleibt im Baseline-Profil verfügbar.
- Full-Page-OCR bleibt eine gesonderte Variante. Auf dem synthetischen
  Entwicklungsdatensatz war kein Vorteil gegenüber der Standard-OCR erkennbar.

Nachweisbarer Befund aus dem historischen Lauf
`software/runs/20261029T124104Z-ae17bebb/`:

- In den betrachteten Docling-Tabellen fehlen verwertbare erkannte
  Spaltenüberschriften; eine eindeutige deterministische Zuordnung ist dadurch
  blockiert. Die ursprüngliche OCR-Ursache ist damit noch nicht vollständig erklärt.
- Auf der ersten betrachteten Paddle-Seite sind Organisationswerte in den
  OCR-Belegen vorhanden, die damalige LLM-Antwort liefert aber keine Abteilungen.
  Ein Verlust bei der LLM-Zuordnung ist damit belegt; nicht pauschal die OCR
  als Ursache bezeichnen.

Lokal vorhandene Diagnose-/Vergleichsartefakte (gitignoriert):

- `software/runs/organization-diagnosis-historical-20261029/report.html`
- `software/data/structure-diagnostics-development-20261029/`
- `software/runs/structure-experiment-development-20261029-v3/`
  enthält **zwei abgeschlossene Varianten**: `accurate-matching-on` und
  `accurate-matching-off`. Dieser historische Versuch blieb unvollständig;
  seine vollständige neue Gegenprobe steht unter `structure-20261102/`.
- Neuer Vergleich `software/runs/structure-20261102/`: alle fünf Varianten
  abgeschlossen, einschließlich FAST an/aus und Full-Page-OCR. Identität,
  Vorher-/Nachher-Metriken und vollständiger HTML-Bericht liegen dort.
- Vorangegangene Versuchsausgaben ohne `-v3` blieben erhalten. Bei den frühen
  Versuchen wurden Manifest-Split- und Windows-Pfadlängenprobleme gefunden;
  der Versuchscode verwendet inzwischen reguläre flache Run-Ordner und kurze
  Diagnose-Unterordner.

Zusätzliche abgeschlossene Arbeiten:

- Exakte Textgewichte heruntergeladen, mit `download_manifest.json` verifiziert
  (zwölf Dateien) und tatsächliche Qwen3-4B-Instruct-2507-Inferenz ausgeführt.
- Vier Vorher-/Nachher-Läufe abgeschlossen; Index und Abschlussstatus:
  `software/runs/structure-acceptance-20261102/runs.json` und `state.json`.
- Realer Vergleich gegen dieselben 18 Kursreferenzpersonen:
  `software/runs/structure-acceptance-20261102/real-comparison-v2/report.html`.
  Docling vorher/nachher 0/72 Textfelder; Paddle jeweils 29/72, 3/18 Organisationen.
  Die zusätzliche Übergabe verbessert diesen realen Fall nicht.
- Zwei zusätzliche reale Docling-OCR-Läufe (PSM 11 und Full-Page-OCR ohne Cell
  Matching) abgeschlossen, ebenfalls null sicher zugeordnete Personen.
- Abschlussbericht mit Konfigurationstabelle, allen Kennzahlen, Diagnoseursachen
  und Reproduktionsbefehlen: `software/docs/structure-optimization.md`.

Für eine spätere belastbare Handschriftevaluation offen:

Manuelle Seitentranskripte/Zeilenreferenzen und weitere unabhängig getrennte
Dokumente beschaffen. `software/data/handwriting-review-20261102/` ist eine leere
manuelle Referenzvorlage, keine geprüfte Ground Truth. Vorhersagen nicht als
Referenz übernehmen. Die jetzige Excel-Referenz erlaubt nur die dokumentweite
Kursauswertung; aus bedingten Seitenwerten keinen Handschrift-Recall ableiten.

### Prüfstand

Am 2026-11-03 bestanden nach dem Handschriftnachtrag **609 vollständige lokale
Tests** in 81,90 Sekunden sowie **48 Tests des getrennten API-Projekts** in
17,60 Sekunden auf dem endgültigen geänderten Kerncode. Vergleichsskripttests prüfen unter anderem
veränderte Original-/Laufbilder, Referenzänderungen und maskierte Felder.
Ruff, Markdown-Dateiverweise und `git diff --check` ohne Befund. 22 lokale
Pipelineprofile sowie Excel- und Testframework-Konfiguration erfolgreich geladen.

Erneut ausführbar:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Softwaretests sind kein Nachweis verbesserter Erkennungsqualität auf realen
Teilnehmerlisten. Ältere Zahlen in `software/docs/verification.md` beziehen sich
auf die dort datierten Stände.

### Weiter geltende fachliche Vorgaben

- Dokumente und lokale OCR-/Modellergebnisse bleiben lokal. API-Aufrufe gehören
  ausschließlich zum ausdrücklich getrennten Firmen-PC-Einstieg.
- Keine zusätzlichen LLMs/VLMs oder versteckten VLM-Leseschritte für reine
  OCR-/LLM-Verfahren einführen. Docling bleibt im Hauptvergleich ohne LLM/VLM.
- Gleiche Eingabeseiten und nachvollziehbare Varianten; keine automatische
  Auswahl vermeintlicher Anwesenheitslisten vor der Extraktion.
- Fehlende Werte nicht erfinden; leere Benutzer-IDs dürfen Kurzzeichen nicht
  in die falsche Spalte verschieben. Kursleiter nur bei belegter Rolle ausschließen.
- Ground Truth nicht an die Extraktion übergeben. Kein Tuning auf dem finalen
  Testset und keine Qualitätskennzahlen ohne passende Referenzdaten.
- Historische Ergebnisse erhalten. Zugangsdaten, Originaldokumente, lokale
  Modellgewichte und personenbezogene Diagnoseartefakte gehören nicht in Git.

## Änderungsprotokoll

### 2026-11-10 – Tesseract+LLM zusätzlich: eigener Fünfverfahren-Starter

- **Auftrag / geklärte Präferenz:** Nutzer bestätigt Tesseract+LLM zusätzlich,
  damit insgesamt fünf Verfahren. Die vorherige Rückfrage ist erledigt.
- **Dateien:** neu `software/configs/benchmark-five.yaml`,
  `software/start_testframework_5.cmd`; ergänzt `software/README.md`,
  `software/docs/method-selection.md`, `software/docs/method-selection-status.md`
  sowie diese Übergabe.
- **Implementiert / aktiv:** Fünferprofil mit `ocr_rules`, `ocr_llm`,
  `paddle_llm`, `vlm`, `ocr_vlm` über den vorhandenen Extraktions- und
  Testframework-Einstieg. Docling nicht ausgewählt; Viererprofil erhalten.
  Keine Modellwechsel, keine neue Pipeline und keine Änderung alter Ergebnisse.
- **Prüfungen:** Konfigurationslader erfolgreich; Methodenliste, unverändertes
  Viererprofil, OpenCV-Backend, vorhandenes Textmodell und identische
  VLM-/Hybridparameter geprüft. Fünfer-Starter `--pruefen` mit Exitcode 0,
  einer PDF und einem gemeinsamen Referenzkurs. `git diff --check` ohne Befund.
- **Offen / nächster Schritt:** Nutzer kann `software/start_testframework_5.cmd`
  starten. Kein neuer kompletter Fünfverfahren-Lauf durchgeführt. Die genannten
  neuen Paddle-/8B-Modellvarianten bleiben gesonderte Integrationsaufgaben.

### 2026-11-10 – Klassische Tesseract-/Regelbaseline ersetzt Docling im separaten Laufprofil

- **Auftrag:** Docling aus dem vorläufigen Vergleich herausnehmen und stattdessen
  OCR mit regelbasierter Extraktion als klassische Baseline aufnehmen.
- **Dateien:** `software/configs/benchmark-four.yaml`, `software/README.md`,
  `software/docs/method-selection.md`, `software/docs/method-selection-status.md`
  sowie diese Übergabe.
- **Implementiert / aktiv konfiguriert:** Viererprofil mit `ocr_rules`,
  `paddle_llm`, `vlm`, `ocr_vlm`; vorhandener Vierer-Starter bleibt gültig.
  Separates Profil `main_comparison: false`, weil der unveränderte alte Validator
  Regelverfahren aus seinem eingefrorenen Hauptvergleich ausschließt.
  Docling und alle historischen Ergebnisse bleiben verfügbar.
- **Geprüft:** Profil mit bestehendem Lader und ohne generative Zusatzstufe der
  Regelbaseline erfolgreich geladen. Vorabprüfung mit Exitcode 0. Regulärer
  End-to-End-Funktionstest der Regelbaseline auf zwei vorhandenen synthetischen
  Demo-PDFs: 2/2 Seiten erfolgreich, 3 Teilnehmer, 9/11 exakte Referenzfelder,
  Levenshtein-Feld-F1 90,00 %, keine fehlenden/zusätzlichen Teilnehmer.
  Extraktionslauf `20261110T123455Z-d8e15075`, Vergleich `20261110T123459Z-15843059`.
  Keine LLM-/VLM-Inferenz, keine Downloads und keine historischen Dateien geändert.
- **Offen:** zusätzliche kurze Nutzeräußerung „und ocr llm auch noch“ ist zur
  Klärung gestellt (zusätzliches Tesseract+LLM als fünftes Verfahren, Austausch
  des Paddle-Verfahrens oder ebenfalls entfernen). Keine davon abhängige Änderung
  vor einer Antwort. PP-OCRv6/Qwen3-8B und PaddleOCR-VL-1.6 bleiben gesonderte
  offene Integrationsaufgaben; aktuelles Paddle+LLM ist weiterhin PP-OCRv5 + Qwen3-4B.

### 2026-11-10 – Einfacher Start für die vier vorgeschlagenen Verfahren

- **Auftrag:** Nutzer möchte den angepassten Vergleich mit genau vier Verfahren
  starten können.
- **Dateien:** neu `software/configs/benchmark-four.yaml`,
  `software/start_testframework_4.cmd`; ergänzt `software/README.md`,
  `software/docs/method-selection.md`, `software/docs/method-selection-status.md`
  und diese Übergabe.
- **Zweck:** separater vorläufiger Laufmodus für Docling, Paddle+LLM, direktes VLM
  und OCR+VLM; bestehende Extraktion und Evaluation wiederverwenden.
- **Prüfung:** Profil erfolgreich mit bestehendem Konfigurationslader geladen;
  genau vier Methoden, reine Docling-Baseline und identische VLM-/Hybridparameter
  bestätigt. Neuer Starter mit `--pruefen` erfolgreich (Exitcode 0), eine PDF,
  ein gemeinsamer Kurs. Keine neue Inferenz oder Änderung historischer Ergebnisse.
- **Offen / nächster Schritt:** Nutzer kann `software/start_testframework_4.cmd`
  starten; tatsächlicher Vierverfahren-Lauf ist noch nicht erneut durchgeführt.
  Wissenschaftliche Empfehlung bleibt mangels unabhängiger Pilotstichprobe vorläufig.

### 2026-11-10 – Wissenschaftliche Verfahrensauswahl und reproduzierbare Pilotmethodik

- **Auftrag:** bestehendes Framework um zweistufige Eignungsprüfung und
  gruppierten Pilotvergleich ergänzen, höchstens drei Hauptarchitekturen
  begründen, Methodik/Quellen aktualisieren; keine neue Evaluationspipeline.
- **Dateien:** neue `software/configs/selection.yaml`, vier `selection*.py`-Module
  unter `software/verarbeitung/src/participant_bench/`,
  `software/scripts/replay_method_selection.py`, `software/tests/test_method_selection.py`,
  `software/docs/method-selection.md`, `software/docs/method-selection-status.md`;
  erweitert: `cli.py`, `roster_benchmark/evaluation.py`, `roster_benchmark/metrics.py`,
  Repository-/Software-/Testframework-/Bachelorarbeits-README,
  `software/docs/local-methods.md`, `bachelorarbeit/chapters/03_methodik.tex`,
  `bachelorarbeit/verified_sources.bib`, `bachelorarbeit/BUILDSTATUS.md` und Übergabe.
- **Zweck:** unbekannte Evidenz bleibt unbekannt; keine Umgewichtung zu einem
  künstlichen Gesamtscore. Entwicklung, Pilot und Test gruppiert trennen;
  frühere Entwicklungsnutzung nicht umdeklarieren. Vorhandene Läufe, Grundprompts,
  Referenzsnapshots und tatsächliche Bildidentitäten kontrolliert wiederverwenden.
  Originalrollen auf festen Referenzpaaren zusätzlich zur neu gepaarten strikten
  und zur Swap-Auswertung zeigen. Ausfälle behalten Nenner und Fehlerstatus;
  Laufzeit-/Ressourcenbasis und Cacheeffekte explizit ausweisen.
- **Implementiert / getestet / aktiv / nachgewiesen:** Funktionen und neuer
  Auswahlpfad implementiert; Hauptprofile unverändert. 18 neue gezielte Tests,
  693 vollständige lokale Tests (55,72 s), 48 API-Tests (7,78 s), Ruff bestanden.
  Vorhandene reale Entwicklungsartefakte lokal erneut bewertet, keine neue
  Inferenz. Ergebnis: eine Gruppe, zwei Seiten, 72 Referenzfelder, Status
  `provisional`; dokumentierte Empfehlung `docling`, `paddle_llm`, `vlm` plus
  optional `ocr_vlm`. Keine reduzierte Hauptkonfiguration oder Qualitätsgarantie.
  LaTeX-/BibTeX-Build 29 Seiten erfolgreich, geänderte Seiten visuell geprüft.
  CSV-/JSON-Summen, Plan-Siegel und neue HTML-/Markdown-Verweise geprüft.
- **Offen / nächster Schritt:** unabhängige 30–50 Pilotlisten samt Gruppen- und
  Nutzungsprüfung; finale Testdaten unberührt halten. Harte offene Kriterien,
  passende Referenzen und vergleichbare Ressourcen-/Kosten-/Aufwandsmessungen
  ergänzen. Erst danach Rollenbesetzung abschließend begründen und gegebenenfalls
  bewusst ein reduziertes Profil anlegen. Personenbezogene Unterberichte verbleiben
  lokal unter gitignorierten Laufordnern.

### 2026-11-03 – Handschrift: Datenverlust bei Teilzeilen behoben und OCR-Varianten geprüft

- **Auftrag:** Tesseract/Paddle/Docling auf Handschriftverluste untersuchen,
  beobachtete Teiltexte erhalten, kleine kontrollierte Varianten vergleichen,
  Modelleignung und optionale HTR-Erweiterung wissenschaftlich einordnen.
- **Dateien:** `unlimited_assignment.py`, `structure_assignment.py`,
  `structured_mapping.py`, `structure_diagnostics.py`, `config.py`,
  `structure_runtime/paddle_backend.py`, neue Skripte `handwriting_probe.py`
  und `replay_partial_assignments.py`, `tests/test_handwriting_retention.py`,
  Software-README, `docs/local-methods.md`, `docs/structure-optimization.md`,
  neue `docs/handwriting-optimization.md`, `docs/verification.md`, diese Übergabe.
- **Änderung:** Fehlende einzelne Zielfelder bleiben unbekannt, statt ganze
  belegte Personen abzulehnen. Übrige Typ-/Literal-/Positionsprüfungen bleiben
  aktiv. Originalkonfidenzen/-texte in Beweisen erhalten; niedrige Engine-Scores
  und Teiltextmarker als Unsicherheit markieren. Unreferenzierte OCR-Belege
  separat exportieren. Optionale Paddle-Probeparameter ohne globale Umstellung.
- **Nachweis:** Gefrorene Antwort enthält neun Handschrift-Personen, früher
  wegen eines fehlenden Felds sämtlich Schemaausschlüsse. Replay jetzt neun
  zusätzliche Personen, neun neue exakte und acht zusätzliche falsche Felder.
  Alle bisherigen 29 Treffer erhalten; erste Seite inhaltlich unverändert.
  Neue Precision 71,70 % statt 80,56 %, Recall 52,78 % statt 40,28 %. Das ist
  Datenerhalt, keine neue OCR-Erkennungsleistung; zusätzliche Fehler sichtbar.
- **Versuche:** Sieben Tesseract-Varianten auf beiden Seiten, 24 native
  Zellausschnitte, Paddle mit zwei Detektionsgrößen und Docling ohne Linien-
  entfernung DEFAULT/FULL_PAGE. 46 zusätzliche OCR-/Strukturaufrufe insgesamt.
  Keine Modelle geladen, die nicht schon vorhanden waren, keine Downloads.
  Docling-Kandidaten verlieren die bisherige Teilzuordnung; nicht übernehmen.
  Mehr Zeichen oder nichtleere Ausschnitte nicht als Qualitätsgewinn interpretieren.
- **Prüfung:** 72 gezielte Tests, 609 lokale Volltests, 48 API-Tests, Ruff bestanden.
  Keine API-Modellaufrufe. Historische Artefakte/Referenzen unverändert; gleicher
  Referenznenner, Reihenfolge und Antworttext kontrolliert. Endgültiger Replay
  und Abschlussbericht oben verlinkt; Ressourcen- und Variantenartefakte lokal.
- **Grenzen:** Nutzer nennt Excel-Werte auch für Handschrift, aber keine
  Lokalisierung. Dokumentweite Kursübereinstimmung ist messbar, separate
  Handschrift-CER/WER/Regionserkennung nicht. Seitenreferenz vor solchen Messungen
  manuell prüfen; insbesondere IDs in der Kursliste können auf der PDF leer sein.
  HTR nur als getrennte spätere Option beschrieben; keine Modellgrenze durch
  beliebig komplexe Regeln oder erfundene Teiltexte kompensieren.

### 2026-11-03 – Docling-Teilinformationen, wissenschaftlicher Metrikaudit und Berichte

- **Auftrag:** Fehlende Docling-Ausgaben reparieren, Bewertungsnenner und
  Soft-F1/konservative Zuordnung prüfen, fehlende Felder sichtbar machen,
  redundante Tabellen vereinheitlichen; vorherigen Wunsch nach beiden
  Namensorientierungen im Referenzvergleich umsetzen.
- **Dateien:** `structured_mapping.py`, `structure.py`, `structure_diagnostics.py`,
  `evaluation.py`, `excel_reference.py`, `excel_comparison.py`, `reference_states.py`,
  `hybrid_evaluation.py`, Konfiguration/Referenzen/Matching/Metriken/Evaluation/
  drei Berichte unter `roster_benchmark/`; lokale und API-Testframework-Konfiguration,
  neue `tests/test_metric_audit.py`, betroffene bestehende Tests,
  `scripts/audit_metrics_docling.py`, Testframework-README,
  `docs/evaluation-audit.md`, `docs/excel-comparison.md`, `docs/verification.md`.
- **Änderungen:** Begrenzter nativer Fallback erhält nur wiederholt belegte
  Namens-/Nummernzellen als unsicher, ohne Organisations-/Signaturwerte zu raten.
  Nur Referenzzustände begründen Bewertungs-Ausschlüsse; Modell-Platzhalter
  bleiben Fehler. Neue Informations-/Leerzellenzähler, Recall/Abdeckung,
  technische Zuverlässigkeit und bedingte erfolgreiche Kurse. Gesamte
  Namensgruppen optional in beiden Orientierungen vergleichen und protokollieren;
  Quellen und Rohwerte erhalten. Einheitliche Feldtabellen und Metrikblätter
  in Excel; Formeln zentral, Nenner-/Zähler-Invarianten automatisch prüfen.
- **Prüfung:** 591 lokale Tests und 48 API-Tests bestanden; Ruff ohne Befund.
  Drei lokale Vergleichsberichte gegen eingefrorene Referenz und identische
  tatsächliche Laufbilder; historische Dateien hashgleich. Zähler aus JSON,
  CSV, Excel und HTML sowie Detailbeiträge stimmen überein. Docling-Regulärlauf
  erfolgreich mit 9 unsicheren Teilpersonen aus vorhandenen Erkennungsbelegen,
  keine neuen Erkennungsaufrufe/Downloads. Die API-Gegenprobe deckte eine
  abweichende Matchingoption auf; beide öffentlichen Vorlagen jetzt gleich.
- **Befund/Grenze:** F1-Formel und bisherige Behandlung fehlender Personen waren
  korrekt. Der Modellmaskierungs-Ausschluss und inkonsistente CER-Nutzung
  unbekannter Modelltexte waren Fehler. Reale Entwicklungs-PDF: 19/72 Docling-
  Felder exakt, aber 47 fehlen weiterhin; Folgeseite nicht sicher zugeordnet.
  Kursreferenz nicht als bestätigte Seitentranskription ausgeben. Keine allgemeinen
  Handschrift-/Identitätsaussagen. Primär exakten Feld-Recall plus Precision/F1
  und Vollständigkeit berichten; Softmetriken ergänzend. Details und Artefakte oben.

### 2026-11-02 – Anwesenheitsreihenfolge in allen Ergebnisansichten

- **Auftrag:** Ausgabe in der Reihenfolge der Anwesenheitsliste erhalten;
  Referenzreihenfolge nicht als Ausgabereihenfolge verwenden.
- **Dateien:** `output_order.py`, Hauptbericht, `excel_comparison.py`,
  `hybrid_evaluation.py`, Referenzabgleichsmetriken/-evaluation und die beiden
  Detailansichten, `tests/test_output_order.py`, Testframework-README,
  `docs/excel-comparison.md`, `docs/verification.md`, diese Übergabe.
- **Änderung:** Sortierung nach Eingabe-PDF, numerischer Seite und bestehendem
  Ausgabeindex, ohne Namen/Referenzzeilen als Sortierschlüssel. Reine Referenzfälle
  nachstellen und in Details separat kennzeichnen. Teilnehmer-Excel vor der
  Kursgruppierung aufbauen. Auch alte gespeicherte Detailansichten werden beim
  erneuten Rendern nach Quellenreihenfolge angezeigt, ohne neue Modellaufrufe.
- **Prüfung:** Neue Ende-zu-Ende-Tests prüfen CSV, Excel und HTML bei umgekehrter
  Referenz und unveränderten Kennzahlen/Quellvorhersagen. 119 gezielte Tests,
  571 lokale Volltests (93,03 s), 48 API-Tests (9,81 s) und Ruff bestanden.
  Zwei reale gespeicherte Vergleiche neu ausgegeben; Kennzahlen vollständig
  identisch und alle Quellartefakte unverändert. Keine erneute Modellinferenz.
  Neue Pfade und Quellenreihenfolge sind oben dokumentiert.

### 2026-11-02 – Standard Nachname zuerst, flexible Namensgruppen

- **Auftrag:** Nachname vor Vorname annehmen, mehrere Vornamen und doppelte
  Nachnamen vollständig erhalten.
- **Dateien:** `name_parts.py`, `document_names.py`, `models.py`, `schema.py`,
  `unlimited_assignment.py`, `table_mapping.py`, `structured_mapping.py`,
  `report.py`, Tests für Dokumentnamen und Strukturdiagnose, `docs/local-methods.md`,
  `docs/structure-optimization.md`, `docs/verification.md`, diese Übergabe.
- **Änderung:** Nutzerstandard als eigene Entscheidungsquelle, klare Überschriften
  weiterhin vorrangig. Kommagrenze korrigiert auch falsch abgeschnittene
  Nachnamengruppen vor der strikten Zellvalidierung. Native OCR-Fragmente nutzen
  die belegte Namensspalte. HTML/CSV weisen Standardannahmen und Neuaufteilungen
  getrennt aus. Mehrdeutige unmarkierte Dreier-/Mehrfachnamen werden nicht blind
  am ersten Leerzeichen geteilt; unvollständige Personen bleiben erhalten.
- **Prüfung:** 69 gezielte Tests, 567 lokale Volltests (155,44 s), 48 API-Tests
  (14,69 s) und Ruff bestanden. Praktischer Docling-/OCR-LLM-/VLM-Test abgeschlossen,
  Eingabe und Referenz unabhängig vor der Inferenz erstellt. OCR-LLM/VLM geben
  alle drei Namensgruppen korrekt aus; Docling lässt eine wegen fehlerhafter nativer
  Zellzuordnung unklar. Die OCR-Belege enthalten den vollständigen Namen samt
  Komma korrekt, die native Namenszelle enthält dagegen einen Organisationscode.
  Frühere Komma-/Punkt-Vermutung ausdrücklich verworfen; Ursache anhand Rohdaten
  geprüft. Die obige ergänzende Inhaltsprüfung und ihre Grenzen sind protokolliert.
- **Grenze:** Ohne Komma, Bindestrich oder andere Gruppierungsbelege kann ein
  doppelter Nachname nicht immer von mehreren Vornamen unterschieden werden.
  Dann keine blinde Worttrennung und keine Namen aus Referenzen übernehmen.

### 2026-11-02 – Benutzer-ID und Zeilennummer unterscheiden

- **Auftrag:** Fehlende User IDs bei der PDF-Überschrift „Benutzer“ untersuchen.
- **Dateien:** `models.py`, `tests/test_vlm_cells.py`, `docs/local-methods.md`,
  `docs/verification.md`, diese Übergabe.
- **Befund/Änderung:** Vorhandenes Alias-Mapping ist korrekt. Der ältere
  VLM-/Hybrid-Lauf gibt die Benutzer-Spalte als „Nr“ aus; seine neun Zellwerte
  werden deshalb nicht als IDs exportiert. Gemeinsame Modellanweisung und
  Beispiele für echte Benutzer-Spalten präzisiert, Promptversion erhöht.
- **Prüfung:** 65 gezielte Tests, 546 lokale Volltests, 48 API-Tests und Ruff
  bestanden. Vollständige reale Gegenprobe abgeschlossen: VLM 9 IDs, 8 korrekt;
  Hybrid 9 IDs, 9 korrekt; zuvor beide 0 IDs. Auf der Folgeseite jeweils 0
  ausgegebene IDs und 9 unklare ID-Felder. Andere Textfeld-Treffer unverändert.
  `user_id_audit.json` belegt gleiche Laufbilder, Modellparameter und Referenz;
  Rohwerte bleiben erhalten. Ein einzelner VLM-Lesefehler wird nicht anhand der
  Referenz korrigiert. v20 wurde wegen falscher IDs auf der Folgeseite verworfen.
- **Grenze:** Ein realer Entwicklungsfall; keine allgemeine Genauigkeitsgarantie.
  Auswertung und Bericht sind abgeschlossen. Die üblichen Starter verwenden
  die aktualisierte gemeinsame Modellanweisung für neue Läufe.

### 2026-11-02 – Abgeschlossene Messungen und begründete Profilwahl

- **Dateien:** `configs/benchmark.yaml`, neue `configs/paddle-positioned.yaml`
  und `configs/docling-sparse.yaml`; `scripts/compare_structure_runs.py` und
  dessen Tests; `docs/structure-optimization.md`, `docs/local-methods.md`,
  Software-README und diese Übergabe.
- **Befund:** Alle fünf Docling-Varianten und vier praktische A/B-Läufe sind
  abgeschlossen. Native Docling-Zellen ohne Matching verbessern synthetisch
  12/28 auf 16/28 Textfelder und 0/7 auf 4/7 Organisationsfelder, davon zwei
  korrekt leere Felder. Reale PDF: kein Qualitätsgewinn. Zusätzliche OCR-Modi
  helfen dort ebenfalls nicht. Alle Rohdaten/Overlays bleiben lokal erhalten.
- **Entscheidung:** Docling nativ aktiv. Paddle nach der negativen Gegenprobe
  bei `legacy_v13` belassen; `positioned_v14` bleibt ausdrücklich experimentell.
  Die beiden endgültigen Methodeneinstellungen wurden gegen die eingefrorenen
  tatsächlich geprüften Konfigurationen auf Gleichheit geprüft.
- **Vergleichsskript:** Prüft zusätzlich die tatsächlichen Laufbild-Hashes und
  gespeicherten Bilddateien, nicht nur die ursprünglichen Seiten. Friert die
  Referenz einmal ein. Feldwechsel und bedingte Seitendiagnose stehen separat.
- **Prüfung:** Abschließend 544 lokale Volltests bestanden (163,52 s), 48 API-Tests
  bestanden, Ruff und Dateiverweise ohne Befund. Ein während der Profiländerung
  laufender früherer Test las noch die alte Assertion; die endgültige Fassung
  wurde anschließend vollständig erneut geprüft. Beide finalen Methodeneinstellungen
  entsprechen den separat tatsächlich gemessenen Einstellungen; Beleg unter
  `software/runs/structure-acceptance-20261102/final_profile_selection.json`.
  Die Original-PDF ist hashgleich zur unveränderten Arbeitskopie.
- **Berichte:** Einstieg `software/runs/structure-acceptance-20261102/report.html`;
  Abschlussbericht `software/docs/structure-optimization.md`. Gewichte und
  personenbezogene Einzelartefakte sind gitignoriert und gehören nicht in den Push.
- **Offen:** Wissenschaftlich belastbare separate Handschriftmetriken benötigen
  die oben genannten manuellen Referenzen. Kein realer Qualitätsgewinn behaupten.

### 2026-11-02 – Wiederaufnahme: vollständiger Vergleich und praktische Modellprüfung

- **Auftrag:** Die noch offenen Schritte des Docling-/Paddle-Auftrags durchführen.
- **Dateien bisher:** `structure_experiment.py`, `structure_assignment.py`,
  `unlimited_assignment.py`, `structure_diagnostics.py`, `structured_mapping.py`,
  `tests/test_structure_diagnostics.py` im Softwareprojekt sowie diese Übergabe.
- **Änderung:** Der Variantenvergleich speichert Identität und HTML-Zwischenstand
  bereits vor der Inferenz und nach jeder Variante. Ergänzt sind Feld-/Datensatz-
  Exact-Match, Organisations-CER, nichtleere Organisationswerte, normalisierte
  Zeichendistanz und feldweise Vorher-/Nachher-Dateien. Absichtlich ausgeschlossene
  Trainer gelten in der Diagnose nicht mehr als Normalisierungsfehler;
  widersprüchliche Paddle-Spalten werden in der erweiterten Übergabe zurückgewiesen.
- **Prüfung bisher:** 44 gezielte Tests bestanden, Ruff ohne Befund. Vollständige
  Regressionstests folgen nach der endgültigen Konfiguration.
- **Zwischenstand:** Vollständiger Fünfvariantenvergleich abgeschlossen.
  Auf denselben sieben synthetischen Referenzpersonen erreicht natives
  ACCURATE-Mapping ohne Cell Matching 4/7 exakte Organisationsfelder und
  16/28 exakte Textfelder. Das ist ein kleiner Entwicklungsfunktionstest,
  kein allgemeiner Genauigkeitsnachweis. Modell-Setup ist verifiziert.
  Reale und synthetische Vorher-/Nachher-Läufe laufen sequenziell unter
  `software/runs/structure-acceptance-20261102/`; `runs.json` verlinkt sie.
- **Weitere Dateien:** `configs/benchmark.yaml` aktiviert die begründet gewählten
  Varianten. Der Erkennungscache in `structure.py` trennt jetzt OCR-Einstellungen
  von reiner Feldzuordnung, damit identische Paddle-OCR beim A/B-Vergleich geteilt
  wird; ursprüngliche OCR-Zeiten werden weiterhin zugerechnet.
  `scripts/compare_structure_runs.py` und dessen Tests ergänzen einen lokalen
  Vorher-/Nachher-Kursvergleich mit derselben eingefrorenen Referenz.
- **Prüfung erweitert:** 539 vollständige lokale Tests und 48 API-Tests bestanden;
  zusätzlich vier Tests des neuen Vergleichsskripts bestanden. Nach dessen
  endgültiger Fassung die vollständige Testzahl erneut bestätigen.
- **Reale Referenz:** Nutzer nennt `software/testframework/eingabe_pdfs/140829.pdf`.
  Die vorhandene Datei `software/testframework/referenz/143754Completions.xlsx`
  enthält 18 Referenzpersonen für diese Klassen-ID. Referenzwerte werden nur
  nachträglich zur Evaluation verwendet. Gesonderte manuelle Seitentranskripte
  für echte Handschrift wurden bisher nicht gefunden.
- **Handschrift:** Unter `software/data/handwriting-review-20261102/` ist über
  den vorhandenen `ocr-reference`-Befehl eine leere manuelle Referenzstruktur
  angelegt. Sie enthält keine automatisch übernommenen Modellvorhersagen.
- **Nächster Schritt:** Vergleich abschließen, aktive Konfiguration begründen,
  tatsächliche Paddle-/LLM-Läufe und lokalen Kursreferenzvergleich durchführen;
  danach Dokumentation, Abschlussbericht und Prüfstand aktualisieren.

### 2026-11-02 – Dauerhafte Agentenübergabe eingerichtet

- **Auftrag:** Änderungen fortlaufend in einer auffindbaren Datei dokumentieren,
  damit folgende Agenten den Stand auch ohne frühere Chatnachrichten kennen.
- **Dateien:** `AGENTS.md` neu, `AGENTEN_UEBERGABE.md` neu, `README.md` um
  Verweise auf beide Dateien ergänzt.
- **Änderung:** Repositoryweite Anweisung zum Lesen und Pflegen dieser Übergabe;
  bestätigten Stand und offene Punkte des Docling-/Paddle-Auftrags übernommen.
- **Prüfung:** Alle lokalen Verweise in den drei betroffenen Dateien sind gültig,
  die Dateien sind nicht gitignoriert; `git diff --check` ohne Befund.
  Keine zusätzliche Modellinferenz oder Änderung der Pipeline in diesem Schritt;
  Dokumentationsänderungen benötigen keine neuen Softwaretests.
- **Offen / nächster Schritt:** Den oben beschriebenen Docling-/Paddle-Auftrag
  fortsetzen. Die Einrichtung der Übergabe schließt diesen Auftrag nicht ab.

### 2026-11-03 – Spaltenüberschriften auf Fortsetzungsseiten

- **Auftrag:** eindeutige Überschriften innerhalb einer PDF weiterverwenden,
  aktuelle Überschriften bevorzugen und inkompatible Tabellen sicher ablehnen.
- **Dateien:** neue gemeinsame Prüfung `column_context.py`, Erweiterungen in
  `structured_mapping.py`, `table_mapping.py`, `structure.py`, `structure_assignment.py`,
  `unlimited_assignment.py`, `ocr_layout.py`, `ocr_evidence.py`, `models.py`, `runner.py`;
  Herkunft in `report.py`/`structure_diagnostics.py`, sichere Neuzuordnung in
  `unlimited_reassign.py`. Neue `test_document_columns.py`, ergänzte vorhandene
  Zuordnungs-/Pipeline-Tests. Neues `scripts/check_document_columns.py`, optionale
  Ablation in `scripts/replay_partial_assignments.py`; Software-README,
  `docs/local-methods.md`, `docs/verification.md`, `docs/document-columns.md` und Übergabe.
- **Zweck:** bestehende Mappingkontexte um PDF-/Seitenbindung, generische
  Überschriftenbelege, Spaltenrollen, gemessene Geometrie und Herkunft ergänzen.
  Keine Teilnehmerwerte im vererbten Zustand. Gleiche Spaltenzahl allein genügt nicht;
  normalisierte Kantenabweichung maximal 0,035 der Seitenbreite bei gleicher Basis.
- **Prüfungen:** 627 Volltests, 48 API-Tests, anschließend 61 gezielte Tests
  bestanden. Ruff ohne Befund. Gleichbleibende OCR-/Maschinenschriftwerte,
  historische Dateihashes, JSON-/CSV-/Excel-Zähler geprüft. Neue und alte
  Überschriften, Leer-/Deckblatt, Spans, neue Reihenfolge, geringe Breitenänderung,
  fehlende Geometrie, fremde PDF, Reihenfolge/Resume und Teiltexte abgedeckt.
- **Gemessen:** real keine zusätzlichen korrekten Felder/Personen; Paddle
  38/72 exakt, falsch 15 → 19, fehlend 19 → 15. Identische neue Antwort mit/ohne
  geerbte Positionsprüfung: falsch 19/28 bei gleicher Zahl exakter Treffer.
  Synthetisch 4/8 → 8/8 exakte Felder; kein Beleg realer OCR-Verbesserung.
- **Offen / nächster sinnvoller Schritt:** unabhängige regionale Transkripte
  und mehrere reale Entwicklungs-PDFs mit zuverlässig erkannten Überschriften
  ergänzen. Bessere Handschrifterkennung bleibt unbewiesen; keine Werte aus
  der Referenz auffüllen und keine der untersuchten Bildvarianten als Sieger übernehmen.

### 2026-11-03 – OCR-Beobachtung vor Teilnehmerzulassung erhalten

- **Auftrag:** vollständigen OCR-Text unabhängig von Confidence erhalten,
  konkrete Verluste der Folgeseite analysieren und sichtbar von Feldzuordnung trennen.
- **Dateien:** neues `ocr_observations.py`, Erweiterungen in `ocr.py`, `ocr_layout.py`,
  `ocr_evidence.py`, `models.py`, `runner.py`, `report.py`, `structured_mapping.py`,
  `config.py`, `structure_runtime/docling_backend.py`; `configs/benchmark.yaml`
  mit explizitem `ocr_row_selection: pattern`. Neue `tests/test_observation_retention.py`
  und `scripts/check_observation_retention.py`; Software-README, Methoden-/Verifikations-
  dokumentation und neuer `docs/ocr-observation-retention.md` aktualisiert.
- **Implementiert/aktiv:** Docling-Belege vor SDK-Zusammenführung, vollständige
  Beobachtungsansicht mit lokalen JSON-/CSV-Belegen, Ablehnungs-/Zeilenprotokoll,
  Wortbezüge und Score-30-Unsicherheit auch im kompakten OCR-LLM-Protokoll,
  scoreunabhängiger Erhalt bei fehlender/ungültiger Confidence. ID-Teilperson nur
  bei belegter ID-Spalte auch ohne Namen zulässig. Notwendige Literal-/Positions-/
  Rollenprüfungen bleiben bestehen; keine Referenz in der Extraktion.
- **Nachgewiesen:** Seite 2 hatte schon alle 51 Tesseract-Wörter/zehn Zeilen im
  Prompt, nur eine Modellperson und keine spätere Zeilenverwerfung. Docling hatte
  66 Zellen, aber keine sichere Spaltenzuordnung. Vor/nach SDK hier identisch,
  insgesamt unverändert 189 Tesseract-Wörter und 219 Docling-Zellen. Neuer
  vorgelagerter Messpunkt verhindert generelle Überlappungsverluste mit PDF-Text,
  aber kein solcher Verlust auf dieser bildbasierten PDF.
- **Versuch/Entscheidung:** vollständiger Zeileneingang erhöht die Ausgabe auf
  17 statt zehn Personen, senkt aber exakt 25 → 24 und erhöht falsch 12 → 19;
  deshalb `all` optional, `pattern` weiter aktiv. Standardprüfung erhält alle
  bisherigen Treffer (25/72 OCR-LLM, 19/72 Docling), keine neue Qualität behauptet.
- **Prüfungen:** 652 Volltests, 48 API-Tests, zuletzt 107 gezielte Tests;
  Ruff, originale Hashes, unveränderte OCR-Texte, reguläre Promptgleichheit gegen
  vorherigen Commit und konsistente JSON-/CSV-/Excel-/HTML-Zähler geprüft.
- **Offen / nächster Schritt:** unabhängige Handschriftregionen transkribieren
  und weitere reale Entwicklungsdaten ergänzen; danach gezielte Erkennungs-/
  Zuordnungsvarianten messen. Unzugeordnete Rohtexte nie als richtige Felder zählen.

### 2026-11-06 – Extraktionsqualität und feldweise Fehleranalyse

- **Auftrag:** aktuelle Verluste in OCR-LLM/Paddle/Docling untersuchen, belegte
  Verluste beheben und separate filterbare HTML-Analyseseite ergänzen.
- **Dateien:** `structure_assignment.py`, `unlimited_assignment.py` (eindeutige
  aktuelle skalare OCR-Zellen nach gemessener Überschriftenspalte ergänzen,
  aktuelle/geerbte Herkunft und vorherigen Zustand protokollieren, v9/v21/v22);
  `ocr_observations.py` (Paddle-Eingangsbelege und Vorschlagszahlen);
  `roster_benchmark/error_report.py` und `detail_report.py` (automatisch verlinkte
  Analyseseite, JSON, Prüfzähler, lokale Crops, CSP-Hash, sechs Filter);
  `scripts/check_extraction_quality.py`, zwei neue Testmodule,
  `software/testframework/README.md`, `software/docs/extraction-error-analysis.md`
  und diese Übergabe.
- **Ursachen:** Tesseract Seite 2 vollständig übergeben, aber leere LLM-Antwort;
  Docling ohne eindeutige Überschriften und beschädigter nativer Folgetabelle;
  Paddle liest Organisationszellen, Modell lässt Zielfelder leer. Keine
  nachgewiesene Confidence-Löschung in diesen Läufen. Belegablehnungen werden
  separat von OCR-Lesefehlervermutungen und unbekannten Ursachen angezeigt.
- **Getestet / aktiv / nachgewiesen:** räumliche Zellergänzung ist aktiv, alle
  Ergänzungen unsicher markiert; Originaltexte unabhängig von Scores erhalten.
  Replay bei gleichen Antworten und echter lokaler Paddle-Lauf mit zwei neuen
  Antworten liefern dieselben Feldwerte. Zwei neue exakte Organisationsfelder
  auf Seite 2, keine verlorenen Treffer oder geänderten Paarungen. Fünf weitere
  falsche Werte: Recall verbessert, exakter F1 geringfügig schlechter. Kein
  pauschaler Qualitätsgewinn; OCR-LLM und Docling unverändert.
- **Artefakte:** finaler Vorher-/Nachher-Vergleich unter
  `software/runs/extraction-quality-20261106-final/`, nachher
  `after/extraction_errors.html`; `comparison.json` und `qa.json` belegen
  identische Originaldateien, unveränderte Paarungen, Live-/Replay-Gleichheit
  und Übereinstimmung der HTML-Feldfallzahlen mit CSV-/JSON-Metriken.
- **Prüfungen:** 668 lokale Volltests in 48,80 s, 48 API-Tests in 8,07 s,
  41 gezielte Tests in 1,41 s; Ruff ohne Befund. Kombinierte Filter mit Node
  ausgeführt, HTML-Escaping und CSP geprüft. Grafische Sichtabnahme nicht
  möglich (Computer-Use-Node-Laufzeitpfad fehlt), in Dokumentation ausgewiesen.
  Reale Zuordnung 88,29 s ohne erneute OCR; Replay-Nachbearbeitung rund 0,0045 s,
  ausdrücklich keine neue vollständige Pipeline-Laufzeit.
- **Offen / nächster Schritt:** bessere OCR-Handschriftqualität und native
  Spaltenrekonstruktion an unabhängigen Dokumenten untersuchen. Kursreferenzen
  ohne Paarung bleiben ohne erfundene Seitenlokalisierung; für feldgenaue
  Trennung von Nicht-Erkennung/Lesefehler/Zuordnungsfehlern fehlen geprüfte
  Referenzkoordinaten. Historische Läufe, Referenzen und Modellgewichte bleiben
  unverändert; personenbezogene Ergebnisartefakte werden nicht eingecheckt.

### 2026-11-09 – Projektinitialisierung, Umgebungsprüfung und lokale Testframework-Verifikation

- **Auftrag:** Repository-Struktur und lokale Python-Umgebung (`uv`, Python 3.12)
  prüfen, Abhängigkeiten gegen `software/uv.lock` verifizieren,
  `software/start_testframework.cmd` und `software/testframework/main.py`
  analysieren sowie Unit-Tests und lokale Testframework-Durchläufe ohne externe
  Groß-Downloads und ohne Eingriff in `software/api_firmen_pc/` erfolgreich
  ausführen.
- **Dateien:** `software/pyproject.toml`, `software/tests/conftest.py` (neu),
  `software/start_testframework.cmd` sowie `AGENTEN_UEBERGABE.md`.
- **Zweck / Änderungen:**
  - `software/pyproject.toml`: `cache_dir = ".cache/pytest_cache"` unter
    `[tool.pytest.ini_options]` ergänzt, um `PermissionError` auf dem durch
    einen anderen Benutzer gesperrten `.pytest_cache`-Verzeichnis zu vermeiden.
  - `software/tests/conftest.py`: setzt bei Teststart das Arbeitsverzeichnis auf
    `software/` und `basetemp` standardmäßig auf `software/.cache/pytest_tmp`,
    sodass sowohl `pytest -q` aus `software/` als auch `pytest software/tests`
    aus dem Repository-Root ohne `PermissionError` auf `AppData\Local\Temp\pytest-of-Marco`
    und ohne relative Pfadfehler durchlaufen.
  - `software/start_testframework.cmd`: `PYTHONUTF8=1` und
    `PYTHONIOENCODING=utf-8` für konsistente UTF-8-Konsolenausgabe unter Windows
    gesetzt.
- **Implementiert / getestet / aktiv konfiguriert / nachgewiesen:**
  - *Aktiv konfiguriert & verifiziert:* Python 3.12.15 (`software/.venv`),
    `uv 0.13.1`, CUDA (NVIDIA GeForce RTX 4090 Laptop GPU), `uv sync --locked --extra models --offline`
    konsistent (71 Pakete aufgelöst, 55 geprüft).
  - *Getestet:* 668 lokale Unit- und Regressionstests via
    `.\software\.venv\Scripts\python.exe -m pytest software/tests -q` in 59,65 s
    bestanden (0 Fehler, 0 Warnungen); `ruff check` und `git diff --check` ohne
    Befund.
  - *Anhand von Referenz- und Demodaten nachgewiesen:*
    - `start_testframework.cmd --pruefen`: Exit-Code 0 (1 Eingabe-PDF, 170 Referenzzeilen,
      11 Kurse, 1 gemeinsamer Kurs).
    - `testframework/main.py compare` auf `testframework/beispiele/generiert/`:
      Ergebnisordner `software/testframework/ergebnisse/20261109T120211Z-d892972b/`,
      erwarteter Levenshtein-Feld-F1 von 82,69 % (10/11 Referenzfelder exakt) reproduziert.
    - `start_testframework.cmd --input testframework/beispiele/generiert/pdfs --reference testframework/beispiele/generiert/referenz.csv --method ocr_raw --method docling`:
      Extraktionslauf `software/runs/20261109T120214Z-f8f03d48/` und Vergleich
      `software/testframework/ergebnisse/20261109T120326Z-beeb4b0a/` mit Exit-Code 0
      (Docling: Levenshtein-Feld-F1 100,00 %, 11/11 Referenzfelder exakt).
    - `start_testframework.cmd --method ocr_raw` auf Standard-Eingabeordner:
      Extraktionslauf `software/runs/20261109T120944Z-f2d31016/` und Vergleich
      `software/testframework/ergebnisse/20261109T120951Z-0d00bc7a/` mit Exit-Code 0,
      SHA256-Hashes der Eingabe-PDF und Referenzdatei unverändert.
    - Sämtliche Output-Artefakte (`report.html`, `details.html`, `zuordnungen.html`,
      `extraction_errors.html`, `metrics.json`, `identity.json`, `config.json`,
      `reference_snapshot.json`, `participants.xlsx` sowie CSV-Tabellen) vollständig erzeugt.
- **Offen / nächster sinnvoller Schritt:** Testumgebung ist vollständig
  verifiziert und reproduzierbar; als nächster fachlicher Schritt können weitere
  unabhängige Entwicklungsdokumente und manuell geprüfte Seitenreferenzen für die
  Handschrift- und Folgeseiten-Evaluation herangezogen werden.

### 2026-11-10 – Ausbalancierte Pipeline für gemischte Dokumente in `ocr_llm` und `docling`

- **Auftrag:** Vorverarbeitung, Rohdaten-Durchreichung und Tabellenzuordnung für
  `ocr_llm` und `docling` als ausbalancierten Mittelweg für gemischte
  Teilnehmerlisten (Maschinenschrift + Handschrift + kopflose Folgeseiten)
  optimieren, ohne die Definition der sechs Hauptverfahren zu verändern (`docling`
  bleibt ohne LLM), ohne OCR-Rohbeobachtungen zu löschen und ohne Ground Truth in
  der Extraktion zu verwenden.
- **Dateien:**
  - `software/verarbeitung/src/participant_bench/image_preprocessing.py`
  - `software/verarbeitung/src/participant_bench/ocr.py`
  - `software/structure_runtime/docling_backend.py`
  - `software/verarbeitung/src/participant_bench/column_headers.py`
  - `software/verarbeitung/src/participant_bench/unlimited_assignment.py`
  - `software/verarbeitung/src/participant_bench/ocr_layout.py`
  - `software/verarbeitung/src/participant_bench/ocr_evidence.py`
  - `software/verarbeitung/src/participant_bench/models.py`
  - `software/verarbeitung/src/participant_bench/column_context.py`
  - `software/verarbeitung/src/participant_bench/structured_mapping.py`
  - `software/tests/test_handwriting_retention.py`
  - `AGENTEN_UEBERGABE.md`
- **Zweck / Änderungen:**
  - `image_preprocessing.py`: In `remove_grid_lines(image)` vor der Otsu-Binarisierung
    eine lokale Hintergrundschätzung mittels morphologischem Schließen
    (`cv2.MORPH_CLOSE`, Kernel `25×25`) und Division (`cv2.divide`) eingeführt;
    Linienmasken (`40×1` horizontal, `1×40` vertikal) weißen ausschließlich
    erkannte Gitterlinien auf dem hintergrundnormalisierten Graustufenbild.
    Verhindert das bisherige Auslöschen grau hinterlegter Tabellenkopfzeilen und
    erhält schwache Stiftstriche auf Folgeseiten.
  - `ocr.py` & `docling_backend.py`: `file_hash(image_preprocessing.py)` in
    `OCR.identity` aufgenommen; `configure_ocr_images` in `docling_backend.py`
    idempotent gemacht und `cell.rect`-Guard bei der Serialisierung von `ocr_cells`
    ergänzt.
  - `column_headers.py` & `unlimited_assignment.py`: OCR-Varianten `signetur`,
    `benutzemame` und `teilnehmemame` (`rn`→`m`-Ligatur) in der Header-Erkennung
    ergänzt; Wortgrenzen-Regex in `literal()` auf `(?<![^\W_])(?<!['/’–-])...`
    präzisiert, sodass Scan-Randunterstriche (`_`) an Personalnummern/Namen nicht
    scheitern, Bindestrich-Teilwörter (`Groß` in `Groß-Müller`) aber weiterhin
    strikt abgelehnt werden.
  - `ocr_layout.py`, `models.py` & `ocr_evidence.py`: Zweistufiges
    Beobachtungs-/Evidenzmodell für `ocr_llm`: sichere Maschinenschriftzeilen
    behalten `selection_hint="person_pattern"`; niedrigkonfidente oder
    handschriftliche Tabellenzeilen unterhalb der Kopfzeile bleiben im Modus
    `pattern` als `selection_hint="unclassified_observation"` samt
    `min_ocr_confidence` erhalten, während Vor-Tabellen-Metadatenzeilen
    ausgeschlossen werden. `ALL_ROW_INSTRUCTIONS` wird in `models.py` automatisch
    eingebunden, sobald `unclassified_observation`-Zeilen vorliegen.
    Niedrigkonfidente (`ocr_confidence < 30`) oder partielle Belege werden in
    `ocr_evidence.py` als `state="uncertain"` markiert.
  - `column_context.py` & `structured_mapping.py`: `column_intervals` und
    `text_width` im dokumentweiten Spaltenkontext verankert; Kompatibilitätsprüfung
    akzeptiert auf Folgeseiten auch `same_text_column_prefix_geometry` (innerhalb
    `MAX_EDGE_SHIFT = 0.035`), wenn auf der Folgeseite lediglich nachgelagerte
    Signaturspalten fehlen. Zweistufiges `docling`-Mapping in `structured_mapping.py`
    ergänzt leere/nicht zugeordnete Felder bestehender Zeilen (Stufe 2a) sowie
    verwaiste `ocr_cells`-Zeilen unterhalb der TableFormer-Tabelle (Stufe 2b)
    anhand der fixierten Spalten-X-Intervalle als `state="uncertain"`.
- **Implementiert / getestet / aktiv konfiguriert / nachgewiesen:**
  - *Implementiert & aktiv konfiguriert:* Alle genannten Änderungen sind im
    Standardprofil (`software/configs/benchmark.yaml` und
    `software/testframework/config.yaml`) aktiv; `docling` nutzt weiterhin kein LLM.
  - *Getestet:* 192 gezielte Tests in den 7 Kern-Testmodulen (`2,21 s`) sowie alle
    670 lokalen Unit- und Regressionstests (`pytest software/tests`, inkl. 2 neuer
    synthetischer Tests in `test_handwriting_retention.py` für graue Kopfzeilen und
    gemischte Seiten mit kopfloser Folgeseite) bestanden; `ruff check` ohne Befund.
  - *Anhand von Referenzdaten nachgewiesen:* Validierungslauf
    `software/runs/20261110T083413Z-10042efe/` und Auswertung
    `software/runs/validation_balanced_pipeline/20261110T083532Z-dbdf20c4/`
    gegenüber Baseline `20261106T080030Z-f1e4fa77/` auf Dokument `140829`
    (18 Referenzteilnehmer, 72 Referenzfelder):
    - `ocr_llm`: `predicted_participants` `9 → 17` (`missing_participants` `9 → 1`,
      `extra_participants` `0`), `exact_fields` `25/72 (34,72 %) → 29/72 (40,28 %)`,
      `missing_fields` `47 → 24`, `extra_fields` `0`, `field_coverage` `34,72 % → 66,67 %`,
      `soft_f1` (Best-Fit) `53,15 % → 64,85 %`, `soft_f1` (konservativ) `53,15 % → 56,48 %`.
    - `docling`: `predicted_participants` `8 → 16` (`missing_participants` `10 → 2`,
      `extra_participants` `0`), `exact_fields` `22/72 (30,56 %) → 28/72 (38,89 %)`,
      `missing_fields` `48 → 17`, `extra_fields` `0`, `field_coverage` `33,33 % → 76,39 %`,
      `soft_f1` (Best-Fit) `45,83 % → 65,19 %`, `soft_f1` (konservativ) `45,83 % → 55,43 %`.
    - Verlustfreie Beobachtungsbilanz (`ocr_observations.audit`): 0 verworfene
      SDK-Zellen, alle Rohbeobachtungen auf Seite 1 (`172` bzw. `155`) und Seite 2
      (`78` statt zuvor `51` bzw. `64`) vollständig im Ledger erhalten.
- **Offen / nächster sinnvoller Schritt:** Die verbleibenden Abweichungen auf
  Seite 2 resultieren primär aus der reinen Zeichenerkennungsqualität (Tesseract-OCR)
  bei stark kursiver Handschrift; als nächster Schritt empfiehlt sich die Prüfung
  auf weiteren mehrseitigen Dokumenten des Korpus sowie der Vergleich mit den
  visuellen Verfahren (`vlm`, `ocr_vlm`) und `paddle_llm`.

### 2026-11-10 — Zeilenindividuelle Vorname-/Nachname-Erkennung bei fehlenden Spaltenüberschriften und wechselnder Eintragungsreihenfolge

- **Auftrag:** Untersuchung und Optimierung der zeilenindividuellen
  Vorname-/Nachname-Aufteilung und -Zuordnung (`name_parts.py`, `document_names.py`,
  `structured_mapping.py`, `table_mapping.py`, `models.py`,
  `unlimited_assignment.py`, `roster_benchmark/error_report.py`), sodass bei fehlenden
  Spaltenüberschriften und zeilenweise wechselnder Eintragungsreihenfolge
  (`"Vorname Nachname"`, `"Nachname Vorname"`, `"Nachname, Vorname"`) jede Zeile
  individuell entschieden wird und die Spaltenorientierung ausschließlich als
  Tie-Breaker bei echten Mehrdeutigkeiten (`"Thomas Martin"`) dient, ohne `docling`
  oder `ocr_raw` um ein LLM zu erweitern.
- **Geänderte Dateien:**
  - `software/verarbeitung/src/participant_bench/name_parts.py`
  - `software/verarbeitung/src/participant_bench/document_names.py`
  - `software/verarbeitung/src/participant_bench/structured_mapping.py`
  - `software/verarbeitung/src/participant_bench/table_mapping.py`
  - `software/verarbeitung/src/participant_bench/models.py`
  - `software/verarbeitung/src/participant_bench/unlimited_assignment.py`
  - `software/verarbeitung/src/participant_bench/roster_benchmark/error_report.py`
  - `software/tests/test_document_names.py`
  - `software/tests/test_extraction_errors.py`
  - `AGENTEN_UEBERGABE.md`
- **Zweck / Änderungen:**
  - `name_parts.py`: Deterministische Token- und Paarklassifikation
    (`classify_name_token`, `classify_name_pair`, `has_surname_prefix`) für deutsche
    und internationale Vor-/Nachnamen, Adels-/Namenspartikeln (`SURNAME_PARTICLES`,
    `MULTIWORD_SURNAME_PREFIXES`) und morphologische Nachnamensuffixe
    (`SURNAME_SUFFIXES`) ergänzt. `split_combined_name` priorisiert explizite Kommas
    (`explicit_surname_comma_given_name`) und eindeutige zeilenindividuelle Evidenz
    (`lexical_given_family`, `lexical_family_given`) vor `default_order`. Neue
    Hilfsfunktion `infer_column_tiebreaker` berechnet die Mehrheitsorientierung einer
    Spalte ausschließlich aus eindeutig klassifizierten Zeilen als Tie-Breaker für
    mehrdeutige Zeilen (z. B. zwei Vornamen wie `"Thomas Martin"`).
  - `document_names.py`: In `DocumentNameOrders.prepare_assignment` und
    `DocumentNameOrders.apply` hat eindeutige zeilenindividuelle Evidenz Vorrang vor
    `selected.order`, sodass korrekte Einzelzeilen in gemischten Tabellen nicht mehr
    durch einen globalen Spalten-Swap invertiert werden. Mehrdeutige Zeilen nutzen
    `_assignment_tiebreaker` bzw. `_page_tiebreaker`. `INSTRUCTIONS` und
    `infer_text_order` weisen die bestehenden LLM-/VLM-Verfahren an, jede Zeile
    individuell auf Vor-/Nachname zu prüfen und die Dokumentorientierung als
    Tie-Breaker zu nutzen.
  - `structured_mapping.py` & `table_mapping.py`: Übergabe des spaltenweiten
    Tie-Breakers an `split_combined_name`, Korrektur zeilenindividuell vertauschter
    Einträge in getrennten Vor-/Nachnamenspalten sowie Erweiterung von
    `partial_identity_fallback` (inkl. `_two_column_headerless_fallback`) für kopflose
    Tabellen mit einer kombinierten oder zwei getrennten unbenannten Namensspalten.
  - `models.py` & `unlimited_assignment.py`: Präzisierung der Systemprompts für
    `ocr_llm`, `paddle_llm`, `vlm` und `ocr_vlm` für zeilenweise wechselnde
    Namensreihenfolgen.
  - `roster_benchmark/error_report.py`: Neue Fehlerkategorie `name_swap`
    (`"Vor-/Nachname-Vertauschung (Swap)"`) in `CATEGORIES` und `diagnose_field`
    sowie explizites Flag `name_swapped` zur transparenten Trennung zwischen
    striktem ungeswapptem Feld-Recall und Swap-Toleranz.
- **Implementiert / getestet / aktiv konfiguriert / nachgewiesen:**
  - *Implementiert & aktiv konfiguriert:* Alle Änderungen sind im Standardprofil aktiv;
    `docling` und `ocr_raw` bleiben vollständig ohne LLM, und es erfolgt keinerlei
    Zugriff auf Ground-Truth-Daten während der Extraktion.
  - *Getestet:* Gezielte Suite (`pytest software/tests/test_document_names.py software/tests/test_document_columns.py software/tests/test_evaluation.py software/tests/test_extraction_errors.py`:
    `71 passed`), Gesamttestsuite (`pytest software/tests`: `673 passed`) sowie
    `ruff check` ohne Befund bestanden.
  - *Anhand von Referenzdaten nachgewiesen:* Auf dem gecachten Referenzlauf zu
    Dokument `140829` (`software/runs/20261103T084429Z-e2834b34/docling` gegen
    `reference_snapshot.json`) sinkt `name_swapped_participants` für `docling` von `6`
    auf `0`; die exakten Felder ohne Swap-Toleranz (`compare_name_orientations=False`)
    steigen auf diesem Dokument von `7` auf `15` (bzw. über alle 72 Referenzfelder
    von `20/72` auf `28/72`).
- **Offen / nächster sinnvoller Schritt:** Seltene Namen, bei denen weder Vor- noch
  Nachname lexikalisch/morphologisch bekannt ist und kein Komma vorliegt, folgen
  weiterhin dem Spalten-Tie-Breaker bzw. bei den vier LLM-/VLM-Verfahren der
  semantischen Modellentscheidung; als nächster Schritt empfiehlt sich ein
  End-to-End-Benchmarklauf über alle sechs Verfahren auf dem Gesamtkorpus.

### 2026-11-10 – Konzeption und Implementierung einer optionalen Docling-VLM-Hybridstufe (`docling-vlm`)

- **Auftrag:** Untersuchung und Implementierung einer optional zuschaltbaren
  Kombination aus `docling` (TableFormer + Spaltenkontext) und dem lokalen VLM
  (`Qwen/Qwen3-VL-4B-Instruct`) für handschriftliche Einträge und die
  Vorname-/Nachname-Zuordnung unter strikter Beibehaltung der LLM-/VLM-freien
  `docling`-Baseline in `software/configs/benchmark.yaml`.
- **Geänderte Dateien:**
  - `software/verarbeitung/src/participant_bench/config.py`
  - `software/verarbeitung/src/participant_bench/structure.py`
  - `software/verarbeitung/src/participant_bench/hybrid.py`
  - `software/verarbeitung/src/participant_bench/structured_mapping.py`
  - `software/verarbeitung/src/participant_bench/table_mapping.py`
  - `software/verarbeitung/src/participant_bench/runner.py`
  - `software/verarbeitung/src/participant_bench/report.py`
  - `software/verarbeitung/src/participant_bench/roster_benchmark/error_report.py`
  - `software/configs/docling-vlm.yaml` (neu)
  - `software/tests/test_unified_pipelines.py`
  - `AGENTEN_UEBERGABE.md`
- **Zweck / Änderungen:**
  - `config.py`, `structure.py` & `software/configs/docling-vlm.yaml`: Explizite
    Opt-in-Option `vlm_assist: bool = False` in `StructureConfig` ergänzt, im
    Hauptvergleich (`main_comparison: true`) strikt gesperrt, vom
    TableFormer-Erkennungs-Cache-Schlüssel (`recognition_key`) entkoppelt und im
    separaten Ablationsprofil `software/configs/docling-vlm.yaml` aktiviert.
  - `hybrid.py` & `runner.py`: Funktionen `serialize_docling_hints`,
    `needs_docling_vlm_assist`, `merge_docling_vlm_participants` und
    `assist_docling_pages` implementiert. Nach dem Entladen des `docling`-Workers wird
    `Qwen/Qwen3-VL-4B-Instruct` nur für Seiten mit unvollständigen/unsicheren Feldern,
    Handschrift-Folgeseiten oder nicht zugeordneten Tabellenzeilen aufgerufen; saubere
    Druckseiten (`all_docling_rows_complete_and_read`) werden ohne VLM-Aufruf
    übersprungen. Verankerte gedruckte `docling`-Felder bleiben mit
    `provenance="docling"` erhalten, während unsichere/fehlende/handschriftliche Felder
    mit `provenance="docling_vlm_assist"` und Dokumentation von
    `original_docling_value` ergänzt werden.
  - `structured_mapping.py`, `table_mapping.py`, `report.py` &
    `roster_benchmark/error_report.py`: Durchgängige Provenance-Kennzeichnung
    (`provenance="docling"` vs. `"docling_vlm_assist"`) in `row_evidence`,
    `diagnose_field`, `error_analysis/fields.json` und `extraction_errors.html` sowie
    separate Ausweisung von `vlm_assist_seconds`, `vlm_assist_model` und
    `deterministic_headers_vlm_assist` in `resources.json`, `summary.json` und
    `report.html`.
  - `software/tests/test_unified_pipelines.py`: Zwei neue Unit-Tests
    (`test_docling_standard_profile_never_invokes_vlm_and_main_protocol_rejects_vlm_assist`
    und `test_docling_vlm_assist_merges_incomplete_and_handwritten_rows_with_provenance`)
    ergänzt.
- **Implementiert / getestet / aktiv konfiguriert / nachgewiesen:**
  - *Implementiert & aktiv konfiguriert:* Im Hauptprofil `software/configs/benchmark.yaml`
    und in `software/configs/docling.yaml` bleibt `vlm_assist: false` (100 % LLM-/VLM-frei);
    im neuen Profil `software/configs/docling-vlm.yaml` ist `vlm_assist: true` aktiv
    konfiguriert.
  - *Getestet:* Gezielte Testsuite (`pytest software/tests/test_vlm_cells.py software/tests/test_structure_methods.py software/tests/test_unified_pipelines.py software/tests/test_local_isolation.py`:
    `70 passed`), Gesamttestsuite (`pytest software/tests`: `675 passed in 64.83s`)
    sowie `ruff check` ohne Befund bestanden.
  - *Anhand von Referenzdaten nachgewiesen:*
    - **Live-Testframework-Lauf (`software/runs/20261110T111644Z-aa89a376`, Auswertung `software/testframework/ergebnisse/20261110T111751Z-9b5da18c/`):**
      Auf `140829.pdf` steigt der Levenshtein-Feld-F1 live von `65,19 %` (`docling` ohne VLM) auf **`77,77 %` (`+12,58 pp`)**, die exakten Felder steigen von `28/72` auf **`35/72`** (strikt ohne Swap-Toleranz von `22/72` auf **`28/72`**), alle **`18/18` Teilnehmer** werden zugeordnet (`0` fehlend, `0` überzählig) und die Namensdreher sinken von `6` auf **`1`** bei `62,3 s` Gesamtlaufzeit (`0` VLM-Aufrufe auf Seite 1, `1` VLM-Aufruf auf Seite 2).
    - **Replay auf gecachten Artefakten (`20261110T085608Z-d06794be` + `20261110T100955Z-3cb60325`):**
      Steigerung der exakten Felder von `28/72 (38,89 %)` auf `41/72 (56,94 %)` (bzw. strikt ohne Swap-Toleranz von `22/72` auf `34/72`) und des Best-Fit-Scores von `65,19 %` auf `82,76 %`.
- **Offen / nächster sinnvoller Schritt:** Optionales Einbinden des `docling-vlm`-Profils in `software/start_testframework.cmd` (falls der Nutzer den Ablationslauf bei jedem Standard-Start automatisch mit ausführen möchte) oder Ablationslauf über alle 6 PDFs in `daten/listen/`.

### 2026-11-10 – Wissenschaftliche Evaluation im bestehenden Bericht erweitert

- **Auftrag:** Aktuelles Framework anhand Code und gespeicherter Ergebnisse
  prüfen und um Dokumentmerkmale, strikte/assistierte Bewertungen, Unsicherheit,
  Fehlerstufen, Hybridbeiträge und Effizienz erweitern; keine neuen Modelle.
- **Geänderte Dateien:** Neu `software/verarbeitung/src/participant_bench/
  roster_benchmark/scientific.py`, `scientific_metadata.py`, `scientific_stats.py`,
  `scientific_report.py`; erweitert `roster_benchmark/{cli,evaluation,references,
  error_report}.py` und gemeinsame Snapshotnutzung in `selection.py`. Neu
  `software/tests/test_scientific_evaluation.py`, erweitert
  `tests/test_extraction_errors.py`. Dokumentation: `software/docs/scientific-evaluation.md`,
  `software/README.md`, `software/testframework/README.md`,
  `bachelorarbeit/chapters/03_methodik.tex`, `verified_sources.bib`,
  Bachelorarbeits-README/BUILDSTATUS und diese Übergabe. Frühere Änderungen anderer
  Aufträge erhalten, keine Extraktionsprofile verändert.
- **Zweck / implementiert:** Fünf Ansichten derselben Extraktionen mit bestehenden
  Metrikfunktionen, CSV-Metadaten mit Phasen-/Gruppenkontrollen, Clusterbootstrap
  aus Rohzählern und gepaarten Gruppen, Feld-/Schulungs-/Merkmalsansichten,
  HTML-Integration samt PNG/SVG, vorhandene Fehleranalyse mit Evidenzaggregation
  und zusätzlichen Filtern; drei Pipelinevergleiche und beobachtete Cache-/Zeit-/
  Ressourcen-/Paretoansichten. Fehlende Merkmale/Werte werden nicht geschätzt.
  Snapshotprüfung gemeinsam genutzt; neue Snapshots/Konfigurationen gehasht.
- **Aktiv konfiguriert:** Neue reguläre Vergleiche rendern die Analyse automatisch.
  Separate `metadata-template`-/`analyze`-CLI für gespeicherte Artefakte. Aktive
  Nutzerwahl bleibt das Fünferprofil; Docling/Assist stammen hier ausschließlich
  aus gespeicherten Vergleichsberichten. Auswahl-Teilberichte deaktivieren nur
  die sonst verschachtelte automatische Zusatzanalyse.
- **Getestet:** 23 neue Tests für gepooltes F1, identisches gepaartes Resampling,
  Prozentpunkte, Nullnenner, kleine/ungeprüfte Stichproben, reproduzierbare Seeds,
  Phasentrennung, Maskierung, fehlende Ergebnisse, fehlende Kandidaten, unveränderte
  Quellen und Referenzreplay ohne aktuelle CSV. Filtertest mit Node um Dokument/
  Stufe erweitert. Zwei in der ersten Gesamtprüfung gefundene Legacy-Fälle
  (unvollständige Manifeste und mehrdeutige Dokumentzuordnung) behoben; abschließend
  **716/716 lokale Tests in 72,78 s**, **48/48 API-Tests in 11,34 s**, Ruff und
  `git diff --check` bestanden. LaTeX/BibTeX Exitcode 0, 32 Seiten, ergänzte Seiten
  visuell geprüft; keine LaTeX-Warnungen oder übervollen Boxen. Genehmigter lokaler
  TinyTeX-Build außerhalb der Sandbox, keine Downloads.
- **An Referenzdaten nachgewiesen:** Neue lokale Auswertung
  `software/testframework/ergebnisse/scientific-20261110-v2/` aus den oben genannten
  drei Originalberichten, keine neue Inferenz. Eine Entwicklungsgruppe, 72
  Referenzfelder; Originalrollen VLM 38, OCR-VLM 42, Docling 28, Assist 35,
  OCR-LLM 29, Paddle-LLM 40 exakte Felder. OCR-VLM toleriert 43: ein reiner
  Bewertungstreffer. Neun Korrekturen/fünf Regressionen beim OCR-Hybrid, sieben/
  null beim Assist, 13/zwei beim OCR-Pipelinevergleich. 35 Ansichten und 140
  Feldsummenzeilen konsistent, 38 lokale Links gültig, 863 Originaldateien
  unverändert. Statistische Intervalle korrekt als unbestimmbar markiert.
- **Offen / nächster Schritt:** Unabhängiges Inventar/Klassifikation und genügend
  unabhängige Pilot-/Testgruppen; lokalisierte Transkripte, kontrollierte
  Laufzeitmessungen und tatsächliche Prozess-/Kostenmessungen. Historische
  Legacy-Hashes und manuelle Gruppierung begrenzen den nachträglichen Nachweis;
  keine Kausalitäts-, Signifikanz- oder allgemeine Qualitätsrangfolge ableiten.


### 2026-11-11 ? Einmalige wissenschaftlich begr?ndete ?berarbeitung der Extraktionsprompts

- **Auftrag:** Gepr?fte Literatur ausw?hlen und eine finale, reproduzierbare
  Promptfamilie pro notwendiger Schnittstelle implementieren; ausdr?cklich keine
  Optimierungsstudie, neue Modelle oder unn?tigen Abh?ngigkeiten.
- **Dateien:** neu `software/verarbeitung/src/participant_bench/extraction_prompts.py`,
  `software/tests/test_extraction_prompts.py`, `software/docs/prompt-design.md`,
  `software/docs/prompt-history/pre-20261111.json`. Angepasst: `models.py`,
  `unlimited_assignment.py`, `document_names.py`, `person_roles.py`, `hybrid.py`,
  `runner.py`, `unlimited_reassign.py`, `selection_sample.py`, bestehende Namens-/
  Textzuordnungstestfixtures sowie Software-, Verarbeitungs- und Framework-README.
  Methodik 3.6, `verified_sources.bib`, Bachelorarbeits-README/BUILDSTATUS und ?bergabe
  erg?nzt. Andere uncommittete ?nderungen fr?herer Auftr?ge nicht zur?ckgesetzt.
- **Implementiert / aktiv:** sechs klar getrennte Instruktionsabschnitte, gemeinsame
  semantische Regeln und feste Belegadapter. Benutzer/Benutzername/Kurzzeichen,
  vollst?ndige Personenzeilen, unbekannte/leere Felder und Fortsetzungen erhalten.
  Textmodelle bleiben an aktuelle OCR-Zeilen gebunden; der visuelle Hybrid pr?ft
  Zusatzbelege am Originalbild. Neue Basis-Pflicht im Generierungsschema mit
  konservativer Behandlung unvollst?ndiger neuer Antworten, historische Parser
  kompatibel. Acht kompilierte Systemvertr?ge im gemeinsamen Snapshot bilden
  vorhandene Schnittstellen ab und sind keine experimentellen Kandidaten.
- **Literaturbasis / Zweck:** Prompt Report und Halluzinations?bersicht, GoLLIE,
  InstructUIE und Geng et al. anhand Originalquellen gepr?ft. In der Regelmatrix
  zwischen Forschungsergebnissen, technischen Vertr?gen und eigenen Entscheidungen
  unterschieden. Insbesondere keine Fine-Tuning-Erfolge oder harte Formatgarantie
  f?r unsere unver?ndert eingesetzten Modelle behauptet; keine Grammardecodierung
  neu implementiert. Alte Texte/Schemas gehasht archiviert, neue Lauf- und konkrete
  Aufruftexte mit vollst?ndigem System-/Benutzer-/Schemahash protokolliert.
- **Pr?fungen:** gezielte Regression zun?chst 144 bestanden; nach dem Basis-Guard
  drei neue Mock-Antworten auf den expliziten Vertrag aktualisiert, historische F?lle
  erhalten. Abschlie?end **728/728 lokale Tests (81,63 s)** und **48/48 API-Tests
  (11,55 s)** bestanden, Ruff und regul?res `git diff --check` ohne Befund.
  LaTeX/BibTeX erfolgreich (34 Seiten), neue Methodikseiten visuell gepr?ft,
  keine LaTeX-Warnungen/fehlenden Zitate oder ?bervollen Boxen. Bereits genehmigte
  lokale TinyTeX-Ausf?hrung au?erhalb der Sandbox, keine Downloads.
- **Begrenzter realer Funktionsnachweis:** bestehende synthetische Ein-Seiten-PDF,
  zwei Personen, vier neuronale Pfade, genau eine finale Familie offline ausgef?hrt.
  Quelllauf `20261111T075852Z-c0b6b30b`, regul?rer Vergleich
  `software/data/prompt-revision-20261111/reports/20261111T080047Z-a8f88de0/`.
  Alle vier Pfade g?ltiges JSON mit zwei Personen und 7/7 bewertbaren Feldern exakt;
  Paddle-LLM und OCR-VLM mit Pr?fhinweisen weiterhin partiell. Vier konkrete
  Extraktionsaufrufe plus vorhandene Namensschritte gehasht gepr?ft. 30 gesch?tzte
  Profile/Historienartefakte unver?ndert, keine Neuauswertung finaler Daten.
  Zusammenfassungsskript nach einem KeyError aus gespeicherten Ergebnissen
  korrigiert, keine erneute Modellinferenz. Nachweis `functional.json` unter
  `software/data/prompt-revision-20261111/`.
- **Offen / n?chster Schritt:** gew?hlte Prompts samt Profil, Schema und Code vor
  Pilot/Finaltest einfrieren. Die gedruckte Funktionsliste ist kein Nachweis f?r
  reale Handschrift/gemischte Dokumente, keine Qualit?tssteigerung und kein
  empirisches Optimum. Keine zus?tzliche Varianten-/Suchumgebung erstellt.

### 2026-11-11: Wissenschaftliches Dashboard und additive Teilnehmer-/Effizienzmetriken

- **Auftrag:** bestehenden Modellvergleich wissenschaftlich korrekt in sechs
  HTML-Bereiche gliedern, fehlende Metriken ergänzen, vorhandene Läufe ohne neue
  Inferenz prüfen und Methodik/Softwaredokumentation aktualisieren.
- **Dateien:** neu `roster_benchmark/dashboard_report.py`,
  `roster_benchmark/scientific_efficiency.py` und `tests/test_dashboard_metrics.py`.
  Gezielt angepasst: `roster_benchmark/metrics.py`, `scientific.py`,
  `scientific_report.py`, `error_report.py` und `tests/test_scientific_evaluation.py`.
  Dokumentation: `software/docs/scientific-evaluation.md`, Software-/Framework-
  README, `bachelorarbeit/chapters/03_methodik.tex`, `verified_sources.bib`,
  Bachelorarbeits-README/BUILDSTATUS und diese Übergabe. Bereits vorhandene
  uncommittete Änderungen anderer Aufträge erhalten; keine Modell-/Prompt-/
  Profiländerung und keine zusätzliche Abhängigkeit in diesem Schritt.
- **Zweck / fachliche Entscheidungen:** vollständige Vierfeldreferenzen getrennt
  von Teilreferenzen bewerten; Identität verlangt eindeutigen Referenzanker und
  sämtliche bestimmbaren Identitätsfelder exakt. Nicht allein Best-Fit-Paarzahlen
  zählen. Historische `fully_exact_participants` behalten ihre bisherige Bedeutung.
  Neue Werte micro-aggregiert und mit Definitionen zentral für HTML/CSV/JSON.
  Exakte und weiche Feldmetriken unverändert; Originalrollen nun sichtbar primär,
  alter Standardbericht verlinkt erhalten. Fälle und konservative Ursachen ohne
  Doppelzählung aus denselben Feldentscheidungen, Seitenereignisse separat.
- **Effizienz:** vorhandene Seitenzeiten mit Median/Quartilen und tatsächliche,
  konsistente Aufrufzähler je Seite/PDF; Namenshilfsschritte enthalten, Warm-up
  separat. Fehlende oder gemischte Zähler offen. Kein belegtes Euro-Messartefakt;
  Konfigurationsflag ersetzt keinen Nachweis. Bestehende vollständige Szenarien
  getrennt mit beobachteten Seiten/PDF auf 1.000 Dokumente umgerechnet.
- **Wissenschaftliche Grundlage:** Sokolova/Lapalme 2009 (verifizierter Verlag,
  Metadaten/Abstract) motiviert mehrere Qualitätsdimensionen; Field/Welsh 2007
  (Volltext/Verlagsmetadaten) zu modellabhängigen Bootstrapeigenschaften.
  Konkrete Teilnehmer-/Referenzregeln als eigene Entscheidungen gekennzeichnet.
  Kein allgemeiner Gültigkeits-, Qualitätssteigerungs- oder Kausalitätsnachweis.
  Zotero-Export nicht verändert.
- **Prüfungen / Ergebnis:** 13 neue sinnvolle Metrik-/Provenienz-/Dashboardtests.
  Gesamte lokale Suite 741 bestanden (73,11 s), API-Suite 48 bestanden (10,73 s),
  nach Abschluss der Darstellung 94 gezielte Nachtests bestanden (11,07 s).
  Node führt tatsächlichen Dashboardcode für Tabs, beide Sortierrichtungen mit
  fehlenden Werten, kombinierte Filter und Merkmalswechsel aus. Ruff und
  `git diff --check` ohne Befund. LaTeX/BibTeX erfolgreich, 36 Seiten, ergänzte
  Methodikseiten gerendert und visuell geprüft; keine fehlenden Zitate/Boxüberläufe,
  bekannter epstopdf-Hinweis bleibt. Genehmigter lokaler TinyTeX-Build, keine Downloads.
- **Begrenzter Datenbeleg:** neue Ausgaben
  `software/testframework/ergebnisse/dashboard-20261111-v1/report.html` und
  `software/data/dashboard-20261111/synthetic/report.html`, jeweils ausschließlich
  gespeicherte Entwicklungsergebnisse. Fünf Verfahren im realen Fall, vier im
  synthetischen Fall; unterschiedliche Promptstände getrennt gehalten. Keine neue
  Inferenz und keine Übertragung an externe Dienste. CSV/JSON stimmen überein,
  CSP-Skripthashes und 89 Links geprüft. 4.119 numerische Werte der bisherigen
  Standardbewertung und 863 geschützte historische Dateien unverändert. Nachweis
  unter `software/data/dashboard-20261111/validation.json`; lokale Personen-/
  Fehlerfallexporte bleiben in ignorierten Ergebnisordnern.
- **Offen / nächster sinnvoller Schritt:** HTML visuell lokal prüfen; Browser-
  Computersteuerung endet hier wegen fehlender Unterstützung des Windows-Browsers,
  automatisierte Skriptprüfung ist keine visuelle Browserabnahme. Jeweils nur eine
  unabhängige Gruppe: keine belastbaren Intervalle oder allgemeine Rangfolge.
  Empirische Kosten und lokalisierte unabhängige Handschrifttranskripte fehlen.
  Teilnehmermetriken ohne eigene CIs, unklare Identitätsanker separat ausgeschlossen,
  Paarung weiterhin referenzgestützt. Vor der unabhängigen Studie gemeinsame
  Metadaten/Gruppen/Vorbenutzung prüfen und Code/Profile/Prompts einfrieren.

### 2026-11-11: Ursachenprüfung fehlender ID-/Organisationsfelder und gezielte Korrekturen

- **Auftrag / Vorgehen:** aktuellen Stand und neue Nutzerergebnisse lesen,
  Feldverluste vor Änderungen anhand Original-/Laufbildern, OCR-Ledgern,
  tatsächlichen Eingaben, Antworten und Validierungsständen untersuchen;
  nur belegte technische Fehler korrigieren. Ursachenanalyse und Reproduktion
  von Headerrollen/None-Geometrie erfolgten vor den Implementierungsänderungen.
- **Umfang / Daten:** Lauf `20261111T091101Z-59c4b71d`, Vergleich
  `20261111T110330Z-09f5d83e`, zehn PDFs/zwanzig Seiten/fünf Verfahren,
  155 Kursreferenzpersonen/620 Felder je Methode. Docling separat anhand des
  historischen Vergleichs `20261110T123112Z-b454d615`, kein Docling-Lauf über
  die neuen zehn PDFs. Alle zur Diagnose gesichteten Dokumente sind künftig
  als zur Entwicklung vorbenutzt zu berücksichtigen.
- **Belegte Ursachen / Grenzen:** zwölf gemeinsame Laufbilder seitlich;
  OSD neunzehnmal unsicher, sieben Fehler, eine sichere Entscheidung.
  Fehlende englische User-Rolle verliert ID-Zellen im deterministischen VLM-
  Zuordnungsschritt. Falsche Metadaten-/Datenheader und ungleiche Zellzahlen
  blockieren weitere Felder; neun Seitenantworten am 8.192-Tokenlimit.
  29 untersuchte ID-/Organisationsablehnungen stimmen nicht mit der Referenz
  überein: kein Nachweis korrekt gelesener Referenzwerte, die unberechtigt
  gelöscht würden. Ein Formular besitzt keine ID-/Organisationsspalten.
  Die Regelbaseline liefert mangels passender Vorlagenzuordnung keine Personen;
  dies ist kein Beweis vollständig fehlender OCR. None-Geometrie-Absturz im
  Code reproduziert, aber keinem historischen Feldfehler kausal zugeordnet.
- **Implementiert / Dateien:** `unlimited_tables.py` und
  `unlimited_assignment.py` um exakte englische Rollen ergänzt;
  `column_context.py` gegen gespeicherte None-Geometrie abgesichert;
  `vlm_cells.py`, `models.py`, `runner.py` für sicheren per-PDF-VLM-Kontext
  einschließlich Resume, ohne Teilnehmerwerte und ohne ungemessene Geometrie.
  `pdf.py` protokolliert OSD-Vorschlag/Schwelle/Entscheidung getrennt.
  `roster_benchmark/cli.py` und `runner.py` reichen optional `--manifest`
  an vorhandenen Extraktor weiter. Automatische Rotationsschwelle, fünf
  Verfahren, Modelle und YAML-Profile bleiben unverändert.
- **Promptvertrag:** `extraction_prompts.py` und `schema.py` präzisieren die
  Teilnehmertabelle gegenüber Kursmetadatentabellen, Datenzeilen und Fußzeilen.
  Neue Familie v26-roster-header-scope; Feldtypen und Schnittstellen gleich.
  Vorherige v25 in `docs/prompt-history/pre-field-loss-20261111.json` archiviert;
  kompilierte Hashes stimmen mit dem geschützten tatsächlichen Nutzerlauf überein.
  Keine Promptvariantenstudie und kein empirischer Verbesserungsnachweis.
- **Reporting:** neues `roster_benchmark/pipeline_trace.py`, gezielte Erweiterung
  von `error_report.py`. Anzeige Original-PDF/Ausrichtung/Laufbildhash/Kontext,
  exakter Modellinputs und Hashes sowie Feldketten mit Rohzellen und gespeicherten
  Vor-/Nach-Validierungswerten. Historische Zuordnungswarnungen bleiben maßgeblich;
  Rollenfilterindizes berücksichtigt, fehlende Daten nicht ergänzt. Unbekannte
  Übergaben nicht als gemessen dargestellt; ganze belegte Quellzeile statt nur
  Namensbox bei fehlenden Feldern. Deterministische Mapper explizit ohne LLM.
  Tokenabbrüche als getrennte Seitenereignisse, Feldfehler nicht doppelt gezählt.
- **Dokumentation:** neu `software/docs/field-loss-20261111.md`; Links/Standhinweise
  in `extraction-error-analysis.md`, `prompt-design.md`, Software-/Framework-README.
  Diese Übergabe aktualisiert; Bachelorarbeitstexte/PDF nicht geändert.
- **Tests:** neu `tests/test_field_pipeline_trace.py` mit 31 Regressionen;
  bestehender HTML-Integrationstest in `test_extraction_errors.py` erweitert.
  Abschließend **772 lokale Tests bestanden (77,06 s)**,
  **48 API-Tests bestanden (9,85 s)**, Ruff und normales `git diff --check`
  ohne Befund. Zwischenprüfungen 72/119 gezielte sowie 769/771 Gesamttests
  bestanden; abschließender Stand enthält zusätzlich die robuste Behandlung
  unbekannter Übergaben. Keine neuen Abhängigkeiten.
- **Artefaktprüfung:** neue Fehlerberichte unter
  `software/testframework/ergebnisse/field-loss-20261111-v2/` und
  `software/data/field-loss-20261111/docling-report-v2/`, acht einzelne Feldfälle
  als lokales `cases.json`/`cases.csv`. 1.762 historische Dateien unverändert,
  zehn Original-PDF-Hashes bestätigt, 4.434 alte numerische Standardwerte identisch.
  Hundert Bildhashprüfungen bestätigen zwanzig gemeinsame Seitenbilder;
  2.388 lokale Links/Anker geprüft. Reines Neuparsen zweier englischer Rohantworten
  erhält 18 wörtliche IDs einschließlich Nullen; keine Neuberechnung historischer
  Extraktionen als vermeintlich neuer Modelllauf. Ein zunächst zu eng gewählter
  Docling-Fallexport (keine lokalisierte fehlende Organisation vorhanden) wurde
  aus gespeicherten Daten auf einen vorhandenen ID-Fall korrigiert.
- **Ausrichtung:** 24 CPU-OSD-Proben, davon vier synthetische Rotationen korrekt;
  reale OSD-Grenzen unverändert bestätigt. Geprüftes `curated-manifest.json`
  für genau diese zehn PDFs, zwölf zusätzliche manuelle Seitendrehungen,
  Eingabe-/Bildhash-/Konfigurationsprüfung bestanden. Korrigierte Kontaktansicht
  visuell geprüft; originale Dateien bleiben erhalten. Keine neue LLM-/VLM-
  Inferenz, keine externe Übertragung personenbezogener Daten. Aggregierter
  Nachweis `software/data/field-loss-20261111/validation.json`.
- **Offen / nächster sinnvoller Schritt:** optional den bestehenden Fünferstarter
  mit `--manifest data/field-loss-20261111/curated-manifest.json` auf diesen
  unveränderten Entwicklungsdokumenten neu ausführen. Noch kein neuer neuronaler
  Nachweis für v26 oder Gesamtqualität nach Rotationskorrektur. VLM-Kontext
  bleibt bei real inkompatiblen Rastern/Headerlisten bewusst gesperrt; falsche
  Datenheader werden nicht geraten repariert. OSD-Zuverlässigkeit, Tokenabbrüche,
  Regelbaseline-Vorlagen und Referenzeignung bleiben transparent offen. Eine
  unabhängige Studie braucht danach getrennte Dokumente und eingefrorene Regeln.

### 2026-11-11 – Automatische Seitenausrichtung im normalen Lauf repariert

- **Auftrag:** nach dem Feldverlust-Audit die automatische Ausrichtung selbst
  reparieren; eine ausschließlich manuelle Manifestkorrektur genügt nicht.
  Ausgangsbefund: auf dem untersuchten Bestand blieben seitlich liegende Seiten
  wegen fehlgeschlagenem oder zu schwachem OSD unverändert und prüfpflichtig.
- **Implementiert:** neues `orientation.py`, `OCR.orientation_evidence` in
  `software/verarbeitung/src/participant_bench/ocr.py` und Integration in
  `pdf.py`. Schwaches OSD erhält einen vollständigen Vierlagenvergleich mit
  vorhandener lokaler Tesseract-OCR, begrenzter Auflösung/Laufzeit und expliziten
  Mindestbelegen. Unsichere Ergebnisse bleiben offen. Die tatsächlichen
  Extraktionsbilder behalten vollständige Pixel und werden nur gedreht.
  Originale OSD-Konfidenz, Vergleichsevidenz und angewendeter Winkel sind getrennt;
  native PDF-Metadatenrotation wird genau einmal berücksichtigt. Alte ungeprüfte
  automatische Manifeste werden durch eine Versionskennung abgewiesen;
  ausdrücklich kuratierte bleiben nach bestehenden Hashprüfungen verwendbar.
- **Reporting / Dokumentation:** `report.py`,
  `roster_benchmark/pipeline_trace.py` und `roster_benchmark/error_report.py`
  zeigen Methode/Status und getrennte OSD-/Vergleichsevidenz. Neu
  `software/docs/automatic-orientation.md`; aktualisiert `software/README.md`,
  `software/testframework/README.md`, `software/docs/local-methods.md`,
  `software/docs/field-loss-20261111.md` und diese Übergabe. Keine Änderungen
  an Modellen, Prompts, YAML-Konfigurationen oder Abhängigkeiten in diesem Schritt.
- **Aktiv konfiguriert:** vorhandenes `pdf.auto_orient: true` genügt. Der normale
  `software/start_testframework_5.cmd` verwendet die Reparatur automatisch für
  alle Verfahren. Kein manuelles Manifest und keine Referenzdaten als Input
  der Orientierungsentscheidung. Gemeinsame OCR-Diagnosen liefern keine
  extrahierten Feldtexte an das direkte VLM; die Gesamtvorverarbeitung ist
  gleichwohl nicht vollständig OCR-frei und muss methodisch so berichtet werden.
- **Tests:** neues `software/tests/test_orientation_fallback.py` mit 48 Fällen,
  darunter echte OCR-Proben bei kontrolliertem OSD-Ausfall für alle vier Winkel,
  Unsicherheits-/Timeoutfälle und alle 16 Kombinationen aus PDF-Metadaten- und
  Zusatzrotation einschließlich nativem Docling-Pfad. Gesamtsuite abschließend
  **820 bestanden (96,21 s)**, **48 API-Tests bestanden (9,77 s)**, Ruff und
  normales `git diff --check` ohne Befund. Eine anfänglich zu strenge
  Bytegleichheitsprüfung nativ neu gerenderter Vektorkanten wurde durch eine
  gerichtete Ausrichtungsprüfung ersetzt; Rasterausgaben werden weiter exakt
  geprüft. Starter `--pruefen` erfolgreich, zehn Eingabe-PDFs, keine Inferenz
  oder Netzverbindung. Neues automatisches und bestehendes kuratiertes Manifest
  nochmals mit den produktiven Hash-/Konfigurationsprüfungen validiert.
- **Anhand vorhandener Daten nachgewiesen:** reguläres automatisches `prepare`
  auf zehn Entwicklungs-PDFs/zwanzig Seiten ohne manuelles Manifest:
  **20/20 richtig ausgerichtet, zwölf gedreht, acht beibehalten**, ein OSD- und
  neunzehn Vergleichsentscheide, keine offenen Seiten in diesem Bestand.
  Erst nach der Entscheidung gegen die frühere visuelle Annotation geprüft;
  alle zwanzig vollständigen Raster pixelgleich mit den geprüften Drehungen.
  Original-PDFs und 1.762 geschützte historische Dateien unverändert.
  Beobachtete Vorbereitung 84,64 s, kein kontrollierter Laufzeitbenchmark.
  Vorabprobe bei 2.000 Pixeln ließ eine dünn beschriftete Seite offen; endgültig
  bis 2.600 Pixel ohne Absenkung der Entscheidungsschwellen. Lokale ignorierte
  Nachweise: `software/data/auto-orientation-20261111/validation.json`,
  `prepared/manifest.json`, `synthetic_validation.json`, Kontaktansicht und
  `preview.html`; Kontaktansicht visuell und zwei lokale HTML-Bildlinks geprüft.
- **Offen / nächster Schritt:** neuer vollständiger Fünferlauf zur Messung der
  tatsächlichen Feldqualität nach der Korrektur. Hier keine neue LLM-/VLM-
  Inferenz, kein Nachweis höherer Extraktionsscores und keine allgemeine
  Zuverlässigkeitsgarantie für beliebige Handschrift oder textarme Seiten.
  Frühere Header-, Token- und Referenzprobleme bleiben eigenständige Ursachen.
  Historische Ergebnisse bleiben unverändert; neue Läufe verwenden neue
  Code-/Manifestidentitäten. Die spätere Methodik muss gemeinsame Diagnose
  und Vorbereitungszeit des Vergleichs transparent berücksichtigen.

### 2026-11-11 – Spaltenkontext für headerlose Folgeseiten geprüft und abgesichert

- **Auftrag / vorhandene Grundlage:** die gemeinsame dokumentbezogene
  Spaltenzuordnung prüfen und für Personalnummer, Vorname, Nachname sowie
  Organisation/Abteilung absichern. Aktuelle eindeutige Überschriften sollen
  Vorrang haben, ungemessene/geänderte Layouts keine Übernahme erzwingen und
  vorherige Teilnehmerwerte niemals weitergegeben werden.
- **Ursachen vor Änderung reproduziert:** nativer OCR-Fallback benutzte bei
  fehlender Geometrie, abweichender Spaltenzahl oder ganz fehlender Tabelle
  trotzdem alte Intervalle. Tesseract verlor zweite Überschriftenzeilen;
  neue ID-/Organisationsüberschriften ohne Namensrollen konnten alte komplette
  Layouts nicht zuverlässig sperren. VLM las getrennte Namenszellen, gab aber
  zunächst den semantischen Modellnamen Vorrang. Ein tatsächlicher Test-LLM-
  Input enthielt angehängte Inhalte einer alten Überschriftenzelle. Die spätere
  Namensprüfung konnte belegte getrennte Spalten noch als unsicher behandeln
  beziehungsweise der globalen Standardreihenfolge unterordnen. Die neuen
  Regressionen prüfen genau diese technischen Fälle; kein bestimmter historischer
  Referenzfehler wird allein deshalb nachträglich als ursächlich erklärt.
- **Geänderte Implementierungen:** `column_context.py` (v2, strikte Intervall-
  weitergabe, sichere Überschriftenstruktur, Geometrieaudit, kompakte Begründungen
  und gemeinsame gespeicherte Diagnosequellen), `ocr_layout.py` (mehrzeilige und
  aktuelle partielle Überschriften), `structure_assignment.py` (v10, physische
  Spaltenindizes einschließlich führender Nichtzielfeldspalten, Überschriftenblöcke),
  `structured_mapping.py` (kein Umgehen abgewiesener Geometrie, explizite partielle
  Header und Ablehnungsdiagnose ohne Tabelle), `unlimited_assignment.py` (sichere
  Labels und Positionsattribute in `previous_headers`), `vlm_cells.py` (aktuelle
  getrennte Namenszellen und deren Audit), `document_names.py` (Vorrang belegter
  getrennter Spalten bei der Nachverarbeitung). Alle unter
  `software/verarbeitung/src/participant_bench/`.
- **Geänderte Berichte:** dort `report.py`,
  `roster_benchmark/pipeline_trace.py` und `roster_benchmark/error_report.py` (v5).
  Haupt-/Fehlerbericht und Mapping-CSV zeigen Feldspalten, Überschriftenquelle,
  Quellseite und deutsche Begründung mit Quell-/Zielgeometrie, größter Abweichung
  und bestehender Grenze 0,035. VLM-/Hybridentscheidungen und physisch zugeordnete
  Namensfelder sind vollständig in der gespeicherten Feldkette verwendbar.
  Fehlende historische Belege bleiben unbekannt; keine rückwirkende Extraktion.
- **Dokumentation:** `software/docs/document-columns.md` um aktuellen Stand,
  konkrete Ursachen, Schutzregeln, Nachweise und Grenzen ergänzt; historischen
  Vergleich vom 03.11. erhalten und als solchen gekennzeichnet.
  `software/testframework/README.md` und diese Übergabe aktualisiert. Keine
  Bachelorarbeitstexte oder PDFs geändert. Keine Modelle, Promptvorlagen,
  YAML-Konfigurationen oder Abhängigkeiten ergänzt. Dynamische Kontextinputs
  ändern sich gezielt; unveränderte Schnittstellen und vorhandene Speicherung
  tatsächlicher Prompts/Hashes bleiben bestehen.
- **Tests / Ergebnisse:** neues `software/tests/test_column_continuation_audit.py`
  mit 30 Regressionen. Positive/negative mehrseitige Fälle aller vier Felder,
  neue vollständige/partielle/mehrdeutige Überschriften, unabhängige PDFs,
  geänderte Geometrie, leere/unklare aktuelle Zellen, echte Rasterdetektion,
  reale Codepfade des Textmodellinputs, beide HTML-Berichte und abschließende
  Namensprüfung abgedeckt. Abschließend **850 lokale Tests bestanden (98,07 s)**,
  **48 API-Tests bestanden (9,77 s)**; die abschließende lesende Ergänzung des
  Feldanalyseberichts zusätzlich durch **99 gezielte Tests (3,56 s)** geprüft.
  Ruff und reguläres `git diff --check` bestanden. Frühere Prüfungen mit 845/846
  Gesamttests bestanden vor den zusätzlichen Nachverarbeitungsregressionen;
  ein dabei erfasster kombinierter Namensfall bleibt ausdrücklich von getrennten
  Namensspalten unterschieden. API-Prüfung verwendet deren eigene `.venv`.
- **An vorhandenen Artefakten geprüft:** neuer, rein lesend gerenderter Bericht
  `software/testframework/ergebnisse/column-context-20261111/extraction_errors.html`.
  Bewertungs-/Identitätsdateien bytegleich mit dem vorherigen Vergleich;
  1.762 geschützte historische Dateien unverändert. 908 lokale Dateilinks in
  historischem Analyse- und synthetischem Mappingbericht geprüft, keine fehlenden
  Dateien. Synthetischer Dreiseiten-Replay unter
  `software/data/column-context-20261111/synthetic-report/`: zwei Übernahmen,
  ausschließlich aktuelle Zellwerte. Aggregierte Nachweise in
  `software/data/column-context-20261111/validation.json`; private Artefakte bleiben
  lokal ignoriert. Keine neue Inferenz auf realen Entwicklungsdokumenten;
  vorhandene synthetische OCR-Regressionen gehören zur Gesamtsuite.
- **Aktiv / Grenzen / nächster Schritt:** vorhandene Tesseract+LLM-, Paddle+LLM-,
  VLM-/Hybrid- und optionale Docling-Kontextpfade nutzen den Code automatisch in
  neuen Läufen. Die deterministische Regelbaseline behält ihre Vorlagenlogik.
  Kontextversion v2 verhindert die Übernahme alter v1-Zustände. Kein gemessener
  realer Qualitätsgewinn und keine Behauptung, dass geometrisch identische
  inhaltliche Spaltenvertauschungen ohne neue Überschriften sicher erkennbar sind.
  Für Qualitätswerte einen neuen normalen Fünferlauf auf den bereits bekannten,
  nun automatisch ausgerichteten Entwicklungs-PDFs ausführen. Historische
  Ergebnisse bleiben historische Ergebnisse; unabhängige Finaldaten separat halten.

### 2026-11-11/12 – Systematische Reportanalyse mit begrenztem Gegencheck abgeschlossen

- **Auftrag / Grundlage:** neuesten tatsächlichen vollständigen Fünferlauf
  `20261111T091101Z-59c4b71d` und Vergleich `20261111T110330Z-09f5d83e`
  systematisch analysiert. Zehn bereits vorbenutzte Entwicklungs-PDFs mit
  zwanzig Seiten; keine unabhängigen Finaltestdaten zur Optimierung verwendet.
  Alle 100 Rohseitenergebnisse, 297 JSON-/23 JSONL-Dateien und 2.147 Logzeilen
  inventarisiert. Referenzen und Bewertungsregeln unverändert.
- **Nachgewiesene technische Korrekturen:** `unlimited_assignment.py` entfernt
  im Eingabe-JSON ausschließlich exakt rekonstruierbare doppelte Zeilenrahmen
  und protokolliert vor Generierung auftretende Eingabebudgetfehler separat.
  `rules.py` erhält das erste Datenband am Tabellenbeginn.
  `roster_benchmark/error_report.py` v6 ordnet Eingabebudgetfehler der
  Modelleingabe statt einer angeblich ungültigen Modellantwort zu.
  Keine Promptvorlagen, Modelle, Limits oder zusätzlichen Abhängigkeiten geändert.
- **Validierung / gemischte Qualität:** alle zwanzig gespeicherten Paddle-Inputs
  exakt rückrekonstruierbar, zwei zuvor übergroße Inputs nun unter unverändert
  12.000 Tokens. Genau zwei neue lokale Textmodellgenerierungen mit denselben
  Gewichten, Systemprompt, Schema und Grenzen, außerdem unveränderter Warm-up.
  Korrekte Literal-/Positionsprüfung anhand tatsächlich gespeicherter Feldbänder;
  eine davor unzureichende Zwischenvalidierung ausdrücklich verworfen.
  Paddle exakt 122→133, falsch 36→44, fehlend 462→443, zusätzliche Felder 0→0;
  zehn zusätzliche Teilpersonen. Exakter Recall 19,68→21,45 %, F1 31,36→33,38 %,
  Precision verschlechtert 77,22→75,14 %. ID/Organisation unverändert.
  Kein neuer vollständiger Lauf aller Verfahren und kein allgemeiner
  Halluzinationsfreiheitsnachweis. Andere Verfahren im Gegencheck unverändert.
- **Negative Befunde / Grenzen:** allgemeiner Baseline-Headerprototyp mit
  64 exakten und 40 falschen Feldern nicht aktiviert. Reale Regelbaseline
  trotz Bandkorrektur weiterhin null Teilnehmer. Neun VLM-/Hybridabbrüche am
  Ausgabelimit und vierzehn leere OCR+LLM-Antworten bleiben offen. Früher
  implementierte User-/Spaltenparser getrennt auf gespeicherten Antworten geprüft;
  deren Ergebnisse nicht als Gewinne der neuen Kompaktierung angerechnet.
- **Tests / Berichtsschutz:** 14 neue Regressionen in
  `software/tests/test_assignment_input_compaction.py`; abschließend 864 lokale
  Tests (94,81 s), 48 API-Tests (11,02 s), Ruff und regulärer Diff-Check bestanden.
  Abschließende Publikationsprüfung am 12.11.: 2.421 lokale HTML-Dateilinks
  ohne fehlendes Ziel. Von 1.413 geschützten Dateien 1.412 unverändert;
  historischer HTML-Bericht nur um autorisierten Analyselink ergänzt,
  exakte Sicherung und unveränderter Restinhalt geprüft.
- **Dokumentation / Artefakte:** neue
  `software/docs/systematic-error-analysis-20261111.md`, Einstiegslink in
  `software/docs/extraction-error-analysis.md`, Software-README und Übergabe.
  HTML: `software/testframework/ergebnisse/systematic-audit-20261111/report.html`,
  zugehöriger begrenzter Gegencheck unter `after/`. Lokale private Nachweise
  ausschließlich unter `software/data/systematic-audit-20261111/`, insbesondere
  `quality_comparison.json` und `publication_verification.json`.
- **Folgeauftrag / nächster Schritt:** Nutzer möchte normalen neuen Lauf für
  drei Beispiele einschließlich `146079` mit Berichtlink. Am 12.11. als
  `20261112T071339Z-ca4962b3` gestartet; Abschluss und Qualitätszahlen noch offen.

### 2026-11-12 – API-Start auf zweitem Laptop und tatsächliche Analysegleichheit geprüft

- **Auftrag:** erklären, wie das API-Modell auf dem anderen Laptop gestartet
  wird und ob die aktualisierte Analyse sowie Ergebnisse der lokalen Modelle
  dort verwendet werden. Gemeinsame CLI, Runner, API-Unterklasse, Systemprompt,
  Auswertung und Konfigurationsvererbung am tatsächlichen Code geprüft.
- **Befund:** gemeinsame neue Bericht-/Bewertungslogik ist automatisch aktiv
  für neue API-Vergleiche mit aktuellem Quellpaket. Lokale Ergebnisse werden
  weder synchronisiert noch als API-Belege verwendet. Gemeinsamer Vergleich
  lokales/API-VLM wegen gleicher Kandidatenkennung kein automatischer Import.
  Alte HTML-Dateien ändern sich nicht nachträglich. API-Standardprofil hat
  weiterhin `auto_orient: false`; reparierte Automatik dort nur nach bewusster
  Aktivierung mit vorhandener Tesseract-Installation nutzbar. Keine Änderung
  der API-Konfiguration, Modelle oder Extraktionslogik.
- **Änderungen / konkrete Bereitstellung:**
  `software/api_firmen_pc/testframework/README.md` um Analysegleichheit,
  Orientierung und Grenzen des Ergebnisimports ergänzt; diese Übergabe
  aktualisiert. Vorhandenen Exporter für neues Paket
  `software/api_firmen_pc/dist/firmen-pc-20261112-analyse.zip` benutzt.
  Vorhandene Oktober-Pakete erhalten. Nur ausgewählte Programmquellen,
  Konfigurationen, Tests, Anleitungen, Lockdateien und öffentliche CA-Datei;
  keine privaten Eingaben oder Ergebnisse.
- **Prüfungen:** 127 Archiveinträge, davon 125 vorhandene Quellen bytegleich
  und zwei vom Exporter generierte Platzhalter-READMEs; CRC und Vorhandensein
  der acht aktuellen Kernmodule für Prompt-/Orientierungs-/Spalten-/Analysepfade
  geprüft. API-CLI-Hilfen für `benchmark run` und `benchmark analyze` erfolgreich.
  **48 API-Tests bestanden (22,01 s)**; regulärer Diff-Check ohne Befund.
  Kein echter API-Aufruf und kein Nachweis gültiger Firmenzugangsdaten.
- **Parallel beobachteter lokaler Stand / nächster Schritt:** frühere Läufe
  `071339Z-ca4962b3` und `072241Z-43859e5c` ohne Abschluss. Separater neuer
  Fünferlauf `075916Z-2ed08591` auf `146074`, `146079`, `162575` läuft;
  nach Abschluss bestehenden Vergleichsbericht und seine Integrität prüfen,
  dem Nutzer Berichtlink geben. Keine fremden Prozesse beendet oder neue
  parallele Modellinferenz gestartet.

### 2026-11-12 – Neuen Dreidokumentreport nach extern fortgesetztem Lauf geprüft

- **Grundlage / Abgrenzung:** ursprüngliche Zwischenläufe ohne Abschluss
  erhalten. Den separat gestarteten und nun regulär abgeschlossenen Lauf
  `software/runs/20261112T075916Z-2ed08591` geprüft, keine neue Inferenz gestartet
  und keine fremden Prozesse beendet. Tatsächliche Beispiele `146074`, `146079`,
  `162575`: sechs Seiten, alle fünf vereinbarten Verfahren. Der Nutzer hatte
  drei Beispiele einschließlich `146079` verlangt; die beiden anderen nicht
  festgelegt. Neuer automatisch erzeugter vollständiger Vergleichsreport unter
  `software/testframework/ergebnisse/20261112T082436Z-ffc71ce9/report.html`.
- **Befunde:** vier Verfahren mit sechs gültigen Seiten; direktes VLM mit
  vier gültigen und zwei fehlgeschlagenen Seiten. Beide VLM-Folgeseiten
  (`146074`/`146079`) erreichen 8.192 Ausgabetokens und haben ungültiges JSON.
  Baseline weiterhin null Teilnehmer; übrige Ausgabedatensätze 26/40/32/47.
  Keine Änderungen an Code, Profil, Modell, Referenz oder Bewertung für diese
  nachträgliche Integritätsprüfung vorgenommen.
- **Gemessene Qualität / Grenzen:** dieselben drei historischen Kurse als
  Vorherbasis, unveränderte 46 Referenzpersonen/184 Felder pro Verfahren.
  Exakte Felder 0/0/0/25/45→0/74/96/67/92; falsche Felder
  0/0/0/17/13→0/17/30/29/28. Fehlende Felder
  184/184/184/142/126→184/93/58/88/64; zusätzliche Felder
  0/0/0/0/0→0/4/0/0/4. Reihenfolge Regeln, OCR+LLM, Paddle+LLM, VLM, Hybrid.
  Standardzähler mit möglicher referenzgestützter Namenstauschbewertung;
  danach Paddle ein und Hybrid vier Tausche. Mehr korrekte, zugleich mehr
  falsche und teils zusätzliche Felder; kombinierte Reparaturen, kein isolierter
  Kausalnachweis und keine unabhängige Finaltest- oder Laufzeitstudie.
- **Prüfungen / Artefakte:** Referenz-XLSX und eingefrorener Snapshot identisch
  zum historischen Vergleich; Hashes der Bewertung, des Matchers und der
  Referenzverarbeitung identisch. Aktuelle drei PDFs und alle sechs Bilder
  geprüft; Bilder hashgleich mit vorheriger unabhängiger Orientierungsprüfung.
  1.125 lokale HTML-Dateilinks ohne fehlendes Ziel. Aggregierter Nachweis unter
  `software/data/examples-three-20261112/observed-latest/verification.json`.
  Diese Übergabe fortgeschrieben; kein weiteres Umschreiben historischer Reports.
- **Offen / nächster Schritt:** Nutzer erhält den Reportlink zusätzlich zu
  API-Startanleitung und Transferpaket. Ausgabelimitfehler und verbleibende
  Erkennungsfehler bleiben sichtbar. API-Profil hat weiterhin deaktivierte
  automatische Drehung; vor Vergleich auf dem zweiten Laptop gleiche Ausrichtung,
  Referenz und Programmversion sicherstellen.

### 2026-11-12 – Fehlende Felder auf kopflosen Folgeseiten untersucht und abgesichert

- **Auftrag / tatsächlicher Befund:** anhand des neuesten abgeschlossenen
  Vergleichs `20261112T082436Z-ffc71ce9` und seines Quelllaufs Feldverluste
  verfolgen. Nutzer präzisiert: fehlende Überschriften auf der nächsten Seite,
  unabhängig von Handschrift. Quellbilder visuell geprüft; gemeinsame Drehung
  auf diesen sechs Seiten korrekt. Modellantwort enthält teilweise ID-/Org-
  Zellen, aber erste Person wird als Header ausgegeben. Teilweise stehen
  Signaturtexte in vermeintlichen Org-Zellen. Direktes VLM hat zusätzlich
  Ausgabelimitabbrüche. Tesseract verliert die untersuchten Werte überwiegend
  vor dem finalen Export; leere ID ist keine allgemeine Organisationssperre.
- **Geänderte Implementierungen:** `column_context.py` (v3, optionale physische
  Grenzen ohne synthetische Seitenränder, Diagnose), `vlm_cells.py`
  (gemeinsame Headerrollen, Textpräfixgeometrie, gruppierter sicherer Kontext,
  Echo-/Rasterkonflikterkennung und native aktuelle Zeilen-/Zellbelege),
  `models.py` (Strukturkontext vor VLM-/Hybridaufruf, tatsächliche
  Nachrichten/Hashes/Kontextversion gesichert), `roster_benchmark/pipeline_trace.py`
  (native Ergänzung als eigene Stufe). Alle unter
  `software/verarbeitung/src/participant_bench/`. Keine Modelle, Abhängigkeiten,
  JSON-Schemas, festen Prompttemplates oder Bewertungsregeln geändert.
- **Sicherungsprinzip:** nur Struktur derselben früheren PDF-Seite bei passenden
  aktuellen gemessenen Zielspalten. Neue echte Header haben Vorrang, fehlende
  Grenzen bleiben Sperrgrund. Bei fehlerhaftem Header-Echo braucht die Reparatur
  einen eindeutigen aktuellen nativen Anker aus Name/ID und eine einzelne
  aktuelle OCR-Zelle innerhalb der Zielspalte; keine Organisation als Anker,
  keine formatbasierte Feldvertauschung. Bestehende `complete_observed_cells`
  wiederverwendet. Werte bleiben unsicher markiert und manuell prüfpflichtig.
- **Verworfene Schritte ausdrücklich erhalten:** ungeprüfte Freigabe von 17
  Hybridfeldern ergab +5 exakte/+12 falsche Felder, darunter Signaturtext; nicht
  aktiv. Tesseract-Ergänzungsprobe ergab nur einen neuen falschen Wert; Änderung
  zurückgenommen, `structure_assignment.py` und Tesseract-Parser danach wieder
  unverändert. Erste lokale VLM-Probe erfand getrennte Namensspalten, deshalb
  physisch gruppierter Input und Rasterkonfliktsperre nachgebessert.
  Kein wissenschaftlicher Mehrvarianten-Promptvergleich.
- **Begrenzte Validierung:** zwei neue VLM-Seitenaufrufe plus zwei Warm-ups,
  keine neue OCR/Textmodell-/API-Inferenz oder Downloads. Finale VLM-Probe
  verwendet gleiche Gewichte, Systemprompt samt Schema, Bild und Grenzen:
  gültiges JSON mit 101 Outputtokens, aber keine Teilnehmer. Die nachfolgende
  native Belegprüfung auf eingefrorenen Antworten geprüft, tatsächlicher finaler
  Strukturinput gegen aktuelle Konstruktion auf Gleichheit geprüft; Generierungs-
  und Validierungscodehashes getrennt. Noch kein neuer vollständiger Fünferlauf.
- **Gemessene Endfassung / Risiken:** gleicher Referenzsnapshot und Matcher,
  46 Referenzpersonen/184 Felder je Verfahren. Hybrid exakt 92→96,
  falsch 28→29, fehlend 64→59, zusätzlich 4→4; Teilnehmer 47 unverändert,
  referenzgestützte Namenstausche vier unverändert. Fünf wiederhergestellte
  native Felder, davon vier exakte und ein falscher Referenzwert. Andere
  Methodenfeldzähler unverändert. Direktes VLM nur formal eine Fehlerseite
  weniger, kein Feldqualitätsgewinn; eine andere Folgeseite bleibt wegen
  fehlender gemessener Grenze gesperrt. Keine bestätigten Personenidentitäten,
  Halluzinationsfreiheit, unabhängige Finaltest- oder Laufzeitstudie behauptet.
- **Tests:** `software/tests/test_headerless_visual_context.py` mit 17 neuen
  Fällen; bestehenden Mock in `test_field_pipeline_trace.py` angepasst.
  Abschließend **881 lokale Tests bestanden (100,75 s)** und **48 API-Tests
  (10,00 s)**, Ruff ohne Befund. Zuvor aufgetretene Testfehler wegen unvollständiger
  Fixture, strenger Feldablehnung und geändertem Mockvertrag behoben; zwischenzeitliche
  883-Tests-Läufe nicht mit dem finalen Umfang nach Rücknahme verwechseln.
- **Dokumentation / Ausgabe:** neue
  `software/docs/headerless-columns-20261112.md`, Einstieg
  `software/docs/document-columns.md`, API-Framework-README und Übergabe.
  Endgültiger Bericht
  `software/testframework/ergebnisse/headerless-columns-20261112-verified/report.html`,
  getrennte reine Replay-/After-Ansichten. Unsichere Zwischenberichte klar
  verworfen markiert. 783 historische Dateien unverändert und 2.258 lokale
  Berichtlinks ohne fehlendes Ziel. Private Nachweise nur unter
  `software/data/handwritten-fields-20261112/`. Neues aktuelles Firmen-PC-Paket
  `software/api_firmen_pc/dist/firmen-pc-20261112-folgeseiten.zip`; keine echten
  Dokumente, Referenzen, Zugangsdaten, Gewichte oder Ergebnisse exportiert.
- **Offen / nächster sinnvoller Schritt:** Modellabdeckung auf kopflosen Seiten,
  verbleibende OCR-/VLM-Lesefehler und fehlende Rasterlinien getrennt weiter
  untersuchen. Auf weiteren Entwicklungs-Layouts regulär neu messen, bevor ein
  allgemeiner Qualitätsgewinn oder Einsatzfähigkeit beansprucht wird. API-Qualität
  nicht real geprüft; dessen automatische Drehung bleibt separat zu aktivieren.


### 2026-11-16 ? Evaluationslogik und aktueller Dreidokumentreport auditiert

- Auftrag: Exact Recall/F1, Coverage, Teilnehmeridentit?t/Vollst?ndigkeit,
  Normalisierung, globale Paarung, Folgeheader, Datenumfang und Laufzeit kritisch
  pr?fen; bestehendes HTML um nachvollziehbare Einzelbewertungen erweitern.
- Implementiert: neue `roster_benchmark/metric_audit.py` und
  `metric_audit_report.py`; vorhandene `course_metrics`-Entscheidungen ohne neue
  Punktevergabe, Kategorien f?r fehlende Personen/Werte, Platzhalter, falsche
  Werte, Feld-/Zeilenhinweise und Zusatzwerte. Halluzinationsnachweis nur gegen
  explizite Leerreferenzen; allgemeine Zusatzwerte bleiben unbest?tigt.
  `scientific.py`/`dashboard_report.py` integrieren Bereich G, kombinierte Filter,
  Suche, Original-/Normalwerte, Gr?nde, PDF-/Pipelinebelege und CSV/JSON.
  Implementationhashes erweitert. Keine Modelle/Profile/Referenzen ver?ndert.
- Belegte Randfehler in `metrics.py` korrigiert: `empty`/null gleichwertig zu
  `empty`/Leerstring; unbekannte Zust?nde bleiben unbekannt. Zus?tzlicher reiner
  Whitespace erh?ht P nicht mehr. Fehlende Leerzellenerkennung pr?fpflichtig.
- Tats?chlicher Nachweis: Report `20261112T082436Z-ffc71ce9` aus eingefrorenen
  Antworten direkt aktualisiert. Alle bisherigen Qualit?tswerte identisch,
  928 Feld-/232 Teilnehmerf?lle reconciliert. Unver?nderte 46 Referenzpersonen/
  184 Felder je Verfahren; 124 andere Kursreferenzen korrekt au?erhalb Eingaben.
  Paddle 40 Ausgabedatens?tze, 22 strikte Identit?ten, zehn vollst?ndig korrekt;
  zw?lf weitere Identit?ten scheitern ausschlie?lich an Organisation.
  Baseline null strukturierte Personen bei vorhandener OCR; VLM zwei ung?ltige
  Folgeseiten am Ausgabelimit. Cachezeiten verhindern kontrolliertes Zeitranking.
- Pr?fungen: 888 Gesamttests (100,55 s), danach 44 gezielte Tests (3,90 s) inkl.
  zus?tzlicher achter Regression; 48 API-Tests (10,09 s), Ruff, Diff-Check,
  JS-Syntax/CSP und 3.449 lokale Links bestanden. Fr?he Umgebungsfehler durch
  geeignete kurze beziehungsweise externe synthetische Testpfade behoben.
  287 Quelllaufdateien und numerische Standardartefakte unver?ndert.
- Dokumentation: `software/docs/evaluation-audit-20261116.md`,
  `software/docs/scientific-evaluation.md`, `software/testframework/README.md`,
  zwei bestehende Dashboard-/Replaytests und neues
  `software/tests/test_evaluation_transparency.py`. Vorhandene uncommittete
  Extraktionsarbeiten anderer Schritte erhalten. Private Sicherungen/Nachweise
  unter `software/data/evaluation-review-20261116/`; keine Personenwerte hier.
- Aktiv/offen: neue Vergleiche und Neuanalysen enthalten G automatisch.
  Keine neue Inferenz oder r?ckwirkende Extraktionsreparatur. Sichtpr?fung im
  Browser technisch nicht verf?gbar (native Pipe/Browserhost fehlen).
  Unabh?ngige Teilnehmer-/Leerzellenannotation und kontrollierte Zeitstudie
  bleiben n?tig; lokale Sichtpr?fung von G ist n?chster sinnvoller Schritt.


### 2026-11-16 ? Abweichende Erkennung von fehlenden und unklaren Werten getrennt

- Auftrag: f?nf konsistente Feldstatus mit vorhandener Levenshtein-?hnlichkeit,
  ?bersichtlichen Originalwerttabellen und Fehlerstufen; keine k?nstliche
  Exact-Match-Verbesserung und keine historischen Ergebnisse ?berschreiben.
- Implementiert: gemeinsames `roster_benchmark/field_assessment.py` liefert
  zus?tzliche Anzeigestatus und Prozent?hnlichkeit aus gespeicherten Feldwerten.
  `metrics.py` exportiert diese neben unver?nderten Feldbeitr?gen; strenge
  Identit?ts-/Vollst?ndigkeitsz?hler schlie?en ausdr?cklich mehrdeutige,
  widerspr?chliche und duplizierte Paarungen aus. Schreibabweichungen bleiben
  verf?gbar und exakt falsch, fehlende Personen vollst?ndig im Referenznenner.
- Berichte: `detail_report.py`, `error_report.py`, `metric_audit.py`,
  `metric_audit_report.py`, `dashboard_report.py` zeigen Soll/Original/Status/
  Prozent?hnlichkeit ohne doppelte Normalwertspalte, aggregierte f?nf Status
  und unver?nderte R/P/E-Beitr?ge als getrennte Achsen. Bestehende Diagnose-
  und Pipelinebelege ?bernommen; fehlende OCR nicht aus Volltextl?cken geraten.
  Ausgabeindex 0 funktioniert nun auch typisiert in `diagnose_field`.
- Versionierung: `evaluation.py` v6, `scientific.py` v3, Fehlerbericht v7;
  gemeinsame Statusimplementierung in Analysehashes. Keine Extraktionsmodelle,
  Prompt-/Profil-/Referenzwerte ge?ndert und keine neue Inferenz.
- Nachgewiesen: neuer Bericht `field-states-20261116/report.html` aus dem
  historischen Dreidokumentvergleich. Alle bisherigen prim?ren Qualit?tswerte
  identisch, 928 Feld-/232 Teilnehmerf?lle konsistent. 787 historische/Quell-
  Dateien hashgleich; 3.449 lokale Links ohne fehlendes Ziel, Skriptsyntax und
  beide CSP-Hashes gepr?ft. Nachweise privat unter
  `software/data/field-states-20261116/` ohne Personenwerte in dieser ?bergabe.
- Tests: 15 neue Regressionen in `test_field_assessment.py`, bestehende
  Darstellungsassertion in `test_benchmark_details.py` auf Prozent angepasst.
  Abschlie?end 904 lokale Tests (95,64 s), 90 gezielte Tests (10,12 s),
  48 API-Tests (9,15 s), Ruff und Diff-Check bestanden. Fr?her Gesamtlauf hatte
  nur die ?berholte Formelanzeige beanstandet; finale Suite vollst?ndig gr?n.
- Dokumentation: `software/docs/field-assessment.md`,
  `software/docs/scientific-evaluation.md`, `software/testframework/README.md`
  und diese ?bergabe. Historischen Vergleich nicht ver?ndert; vorhandene
  uncommittete Extraktions?nderungen anderer Schritte erhalten.
- Aktiv/offen: automatisch in neuen Vergleichen/Neuanalysen. Visuelle lokale
  Browserabnahme mangels Browser-/Desktopanbindung offen; Kursreferenz bleibt
  keine unabh?ngige Bildannotation. N?chster Schritt: neuen Bericht sichten
  und Referenzg?ltigkeit pr?fen, ohne unklare Feldtexte als Erfolge anzurechnen.


### 2026-11-16 ? Mittlere Levenshtein-?hnlichkeit erkannter Felder eingef?hrt

- Auftrag: Vollst?ndigkeit und Genauigkeit ausgef?llter Referenzfelder trennen,
  Levenshtein-Feld-F1 in der Darstellung ersetzen, ?brige Qualit?tswerte erhalten.
- Implementierung: `roster_benchmark/metrics.py` erg?nzt `detected_value`, D und
  ?hnlichkeitssumme, Mittelbildung in `scores` und vorhandene Mikroaggregation.
  Bestehende Normalisierung, Levenshtein-Funktion und Zuordnung unver?ndert.
  Falsche/pr?fpflichtige Paare und nichtleere Platzhalter bleiben im Mittel;
  leere/fehlende Ausgaben, Zusatzpersonen und leere/unbekannte GT geh?ren nicht D.
  D=0 bleibt undefiniert. Bestehende Coverage-/Exact-/Teilnehmerstrafen erhalten.
- Darstellung/Export: `evaluation.py` v7 und `scientific.py` v4,
  `scientific_stats.py`, `report.py`, `detail_report.py`, `dashboard_report.py`,
  `field_assessment.py`, `metric_audit.py`, `cli.py` verwenden neue Z?hler/Anzeige.
  Sortierbare ?bersicht neben Coverage/Exactwerten, ?s/D und D/R, Feldtypen und
  Einzelf?lle. Alte `soft_*`-/`score_percent`-Schl?ssel ausdr?cklich Legacy und
  unver?ndert zur Reproduktion; keine Umbenennung alter Werte als neues Mittel.
- Referenznachweis: neuer Bericht `detected-similarity-20261116/report.html`,
  ohne Inferenz aus `field-states-20261116/`. Alle bisherigen Methoden-/Feld-/
  Coverage-/Exact-/Teilnehmer- und Legacywerte identisch. D 0/91/126/96/120 bei
  R=184; neue Mittel undefiniert/93,75/87,78/89,61/89,19 Prozent. 1.287 historische
  Vergleichs-/Quelllaufdateien hashgleich, 928 Feld-/232 Teilnehmerf?lle erhalten.
- Tests: neues `software/tests/test_detected_similarity.py` mit 18 F?llen;
  Statistikfixtures in `test_scientific_evaluation.py` erweitert. 922 lokale
  Tests (101,83 s), 106 gezielte Tests (12,01 s), 48 API-Tests (10,54 s), Ruff
  und Diff-Check bestanden. Verkettete Approx-Testassertion korrigiert, keine
  Produktionsmetrik daf?r ver?ndert. 3.449 Dateilinks, JS-Syntax und CSP sowie
  D-/?hnlichkeitssummen und Legacybeitr?ge erfolgreich gepr?ft.
- Dokumentation: `software/docs/detected-similarity.md`, wissenschaftlicher
  Einstieg, Framework-README und ?bergabe aktualisiert. Private Belege unter
  `software/data/detected-similarity-20261116/`. Keine Referenz, Prompts,
  Extraktionsprofile, Modelle oder historischen Reports ver?ndert; bestehende
  uncommittete Arbeiten erhalten. Kein isolierter Modellqualit?tsgewinn behauptet.
- Aktiv/offen: automatisch in neuen Vergleichen/Neuanalysen; historische Reports
  bleiben historische Definitionen. Visuelle Browserabnahme mangels Anbindung
  offen. N?chster sinnvoller Schritt: neuen Bericht sichten, bedingtes Mittel
  gemeinsam mit Vollst?ndigkeit/Exactwerten/Extras interpretieren und Referenzen
  vor einer unabh?ngigen Studie pr?fen.


### 2026-11-16 – Vollständige wissenschaftliche und technische Überarbeitung der Bachelorarbeit

- Auftrag: vollständige Überarbeitung aller Kapitel (`01_einleitung.tex` bis
  `07_fazit.tex`), Frontmatter, Anhang und Literaturverzeichnis unter
  `bachelorarbeit/` auf Basis des aktuellen Stands in `software/` und geprüfter
  IEEE-Originalquellen; keine erfundenen Zahlen; fehlerfreier PDF-Build.
- Geänderte Dateien: `bachelorarbeit/thesis.tex`,
  `bachelorarbeit/config/preamble.tex`,
  `bachelorarbeit/frontmatter/kurzfassung.tex`,
  `bachelorarbeit/frontmatter/abstract.tex`,
  `bachelorarbeit/frontmatter/abkuerzungsverzeichnis.tex`,
  `bachelorarbeit/chapters/01_einleitung.tex`,
  `bachelorarbeit/chapters/02_grundlagen.tex`,
  `bachelorarbeit/chapters/03_methodik.tex`,
  `bachelorarbeit/chapters/04_umsetzung.tex`,
  `bachelorarbeit/chapters/05_ergebnisse.tex`,
  `bachelorarbeit/chapters/06_diskussion.tex`,
  `bachelorarbeit/chapters/07_fazit.tex`,
  `bachelorarbeit/appendices/anhang.tex`,
  `bachelorarbeit/verified_sources.bib`,
  `bachelorarbeit/README.md`, `bachelorarbeit/BUILDSTATUS.md`, `README.md` und
  `AGENTEN_UEBERGABE.md`.
- Zweck: durchgängige Synchronisierung der schriftlichen Bachelorarbeit mit dem
  implementierten und getesteten Stand des Evaluationsframeworks, fokussiert auf
  die fünf in `software/start_testframework_5.cmd` (`configs/benchmark-five.yaml`)
  konfigurierten Verfahren (`ocr_rules`, `ocr_llm`, `paddle_llm`, `vlm`, `ocr_vlm`
  mit Tesseract 5.4, PaddleOCR/PP-StructureV3 + PP-OCRv5,
  `Qwen3-4B-Instruct-2507` und `Qwen3-VL-4B-Instruct`) sowie konkretisiert auf
  den realen Anwendungsfall im internen Schulungswesen der BMW Group (~6.000
  historische BMW-Teilnehmerlisten, BMW-Spaltenkonventionen `Benutzer`/`User ID`
  und `Kurzzeichen`, BMW-Dateinamenskonvention mit 6-stelliger Class ID,
  zweistufige automatische Seitenorientierung, zerstörungsfreie
  Hintergrundnormalisierung, verlustfreies Beobachtungsregister, Spaltenkontext
  v3 mit `echo_corroboration`, zeilenindividuelle Namensaufteilung,
  verlustfreie Input-Kompaktierung, fünfstufiger Feldstatus v6, bedingte
  Levenshtein-Ähnlichkeit erkannter Felder v7, Dashboard A–G, isoliertes
  BMW-Firmen-API-Projekt). Abkürzungen in Kurzfassung und Abstract sind direkt
  mit dem Abkürzungsverzeichnis verlinkt.
- Prüfungen: `powershell -NoProfile -ExecutionPolicy Bypass -File bachelorarbeit/build.ps1`
  (Exitcode 0, **75 Seiten**, `bachelorarbeit/build/thesis.pdf` und
  `bachelorarbeit/thesis.pdf`), BibTeX-Prüfung (**35 zitierte Quellen**,
  0 Warnungen, 0 Dubletten), Log-Prüfung (0 undefined references/citations,
  0 Overfull/Underfull-Boxen), Datenschutz-Suche über alle `.tex`-Dateien
  (0 Klarnamen/Personalnummern), `git diff --check` (Exitcode 0) und `git status`
  (`software/` komplett unverändert).
- Offen / nächster Schritt: nach Durchführung der unabhängigen Pilot-/Testläufe
  und Erhebung der Prozesskostenparameter die beiden markierten `\TODO{...}`-Blöcke
  in `bachelorarbeit/chapters/05_ergebnisse.tex` befüllen und vor Abgabe
  `\showtodosfalse` in `bachelorarbeit/config/metadata.tex` setzen.


### 2026-11-16 ? GT-Schriftart pro Teilnehmer und Gruppenbewertung integriert

- Auftrag: h/m/g als optionale Teilnehmerannotation, R?ckw?rtskompatibilit?t,
  sechs gruppenspezifische Qualit?tsdimensionen und HTML-Filter; keine Ableitung
  aus Modellausgaben, keine ?nderung von Matching oder Extraktion.
- GT/Validierung: neue `writing_style.py`, GT-only `GroundTruthParticipant` in
  `schema.py`, optionale `ReferencePerson.schriftart`; CSV-/XLSX-Reader und
  Snapshot unterst?tzen fehlende/alte Angaben als None. `excel_columns.py`
  exportiert Annotation nur im Referenzblatt. `references.export_reference`
  und CLI `reference-template` erzeugen bearbeitbare neue XLSX-/CSV-Kopien mit
  unver?nderten Inhaltsfeldern, Statusspalten und h/m/g-Auswahlliste.
  Manuelle CSV-Datens?tze in `calibration/dataset.py`, JSONL-Schema und Vorlage
  sowie Metadaten im ?lteren `excel_comparison.py` erg?nzt.
- Bewertung: `roster_benchmark/metrics.py` speichert bestehende Feld-/Personen-
  z?hler pro Referenzentscheidung und gruppiert nach vollst?ndigem Matching.
  Gemeinsame Aggregation/Scorefunktionen; Eindeutigkeit bleibt kursweit.
  Ungepaarte Zus?tze behalten globale P-/FP-/F1-Strafen und werden separat
  ausgewiesen. Gruppen-F1 ist ausdr?cklich auf GT-Teilmenge bedingt.
  `evaluation.py` verwendet f?r manuelle Seitengruppen einmalig feste Paare.
- Darstellung: `schriftart_report.py`, `scientific.py`, `dashboard_report.py`,
  `metric_audit_report.py`, `detail_report.py`; Bereich H mit Filter, sechs
  Metriken, Teilnehmer-/Feld-/Kursdokumentzahlen und Feldtypen, G-Einzelfallfilter.
  g bleibt disjunkte Teilnehmerkategorie, keine feldgenaue Schriftunterscheidung.
  Nicht klassifiziert ist sichtbar; ohne Datenbasis Metriken undefiniert.
- Referenznachweis: `schriftart-20261116/report.html` aus vorhandenem Report
  `20261116T105322Z-37e601f2`, keine Inferenz. Alle alten globalen Qualit?tswerte
  identisch; 46 GT-Personen/184 Felder je Methode weiterhin nicht klassifiziert.
  749 historische/Quelldateien hashgleich, 3.399 Dateilinks und JS/CSP gepr?ft.
  Private Nachweise und bearbeitbare Kopie mit 170 GT-Personen unter
  `software/data/schriftart-20261116/`; Originalreferenzen nicht ?berschrieben.
- Tests: 23 neue F?lle in `test_schriftart.py`, XLSX-Exporttest erweitert.
  945 lokale Tests (102,85 s), 148 gezielte Tests (20,43 s), 48 API-Tests
  (10,22 s), Ruff und Diff-Check bestanden. Null-Counter-Schl?ssel erhalten;
  fehlende optionale XLSX-Endzellen statt Indexfehler als None behandelt.
- Dokumentation: neue `software/docs/schriftart.md`, wissenschaftlicher
  Einstieg, Framework-README und ?bergabe. Vorgefundene fremde Bachelorarbeits-
  ?nderungen und bereits gel?schte PDFs in `software/testframework/tmp_data/`
  unver?ndert gelassen. Keine Extraktionsschemas/Prompts/Profile ge?ndert.
- Aktiv/offen: automatisch in neuen Berichten, Versionen v8/v5/Dashboard v3.
  Manuelle Annotation erforderlich; dann `compare` mit der Referenzkopie und
  neuem Ausgabeordner. Alte `analyze`-Snapshots erhalten fehlende Labels.
  Lokale visuelle Browserabnahme mangels Anbindung offen; unabh?ngige
  Referenzlokalisierung bleibt n?tig. Keine reale h/m/g-Qualit?t behauptet.

### 2026-11-16 – Referenzzuordnung und Signaturbelege in der Teilnehmerbewertung

- Auftrag: Teilnehmer ohne Referenz bei zusätzlich wahrscheinlicher fehlender
  Unterschrift von Qualitätsbeiträgen ausschließen; Referenzpersonen immer
  bewerten; ähnliche Schreibweisen, widersprüchliche und unsichere Fälle sichtbar
  manuell prüfen. Vorhandene Feldzustände und Exact-Match-Regeln erhalten.
- Geänderte Berechnung/Belegintegration:
  `software/verarbeitung/src/participant_bench/signatures.py` sowie
  `roster_benchmark/{config,matching,metrics,evaluation,scientific,references}.py`
  und `participant_bench/selection.py`. Gemeinsame gespeicherte Zeilenbelege,
  nachgelagerte Ausschlussentscheidung, Namens-/ID-Schutz, separate Roh-/Bewertungs-
  und Ausschlusszähler; kein Signaturfilter vor der Referenzzuordnung. Auch
  vertauschte Namensrollen schützen im strengen Modus nur vor Ausschluss, ohne
  Punkte oder neue Paarungen zu erzeugen. Fehlende Referenzpersonen bleiben FN.
- Geänderte Darstellung:
  `roster_benchmark/{field_assessment,error_report,metric_audit,metric_audit_report,
  detail_report,dashboard_report}.py`. Ausschlussstatus, Signaturunsicherheit,
  Matchingkandidaten und Feldprüfhinweise, filterbare Ausschluss-/manuelle Listen,
  Seiten-/Crop-Links und Exact-F1-Beiträge vor/nach Ausschluss. Ausgeschlossene
  Feldfälle bleiben als nicht bewertbar mit Nullbeiträgen nachvollziehbar.
- Konfiguration/Dokumentation: lokale und API-`testframework/config.yaml`
  aktivieren `matching.exclude_probably_unsigned_extras`. Fehlender Schlüssel
  in historischen Snapshots bleibt false. Neue
  `software/docs/signatur-referenzbewertung.md`, Framework-README,
  `software/docs/scientific-evaluation.md` und Übergabe aktualisiert.
- Tests: neue `software/tests/test_signature_evaluation.py` mit 28 Regressionen,
  `software/tests/test_extraction_errors.py` um neue DOM-Selektoren und
  Teilnehmerfilter erweitert. **973 lokale Tests in 107,27 s**, **48 API-Tests
  in 10,24 s**, 100 gezielte Tests in 7,52 s erfolgreich. Ruff und Diff-Check
  erfolgreich. Synthetische Leerzellen-/Strichbilder prüfen vorhandene OpenCV-
  Parameter; geänderte/neue Signaturrohdateien werden im Replay abgewiesen.
- Referenz-/Reportnachweis: neuer Ausgabeordner
  `software/testframework/ergebnisse/signaturbewertung-20261116-v3/` aus dem
  gespeicherten Schriftartvergleich. Alle fünf Verfahren behalten 46 Personen,
  184 erwartete Felder und alle bisherigen Qualitätswerte. Mangels negativer
  Signaturbelege 0 automatische Ausschlüsse; 2 ungepaarte Ausgaben bleiben
  prüfpflichtig. Weitere reguläre Referenzfälle mit Fehlerhinweisen stehen in
  derselben manuellen Liste. Kein neuer Modellaufruf; 752 historische/Quelldateien
  hashgleich. 21 HTML-Dateien, 3.502 lokale Links und 18 JS-/CSP-Hashes geprüft.
  Aggregierte private Nachweise in `software/data/signature-evaluation-20261116/`.
- Aktiv/nachgewiesen/offen: Versionen v9/v6/Dashboard v4; neue Standardvergleiche
  aktiv, historische Konfigurationen unverändert. Regelwirkung und Nennererhalt
  synthetisch nachgewiesen; reale Ausschlussgüte ohne unabhängige Entwicklungs-
  annotation nicht belegt. Keine kalibrierte Signaturwahrscheinlichkeit vorhanden,
  daher keine neue probabilistische Schwelle. Visuelle Browserabnahme offen.
  Nächster Schritt: Signaturzellen und Zeilenzuordnung auf Entwicklungsdaten
  unabhängig annotieren und Ausschlussfehler prüfen. Fremde Bachelorarbeits-
  Änderungen und vorgefundene PDF-Löschungen erhalten; keine historischen
  Ergebnisse oder Ground-Truth-Werte überschrieben.

### 2026-11-16 – Signaturspalte vorausgesetzt und Zellprüfung vereinheitlicht

- Auftrag: die grundsätzlich vorhandene Signaturspalte nur lokalisieren;
  kompatible PDF-Folgeseiten übernehmen ihre Position. Unterschriften nur als
  sichtbare Markierungen behandeln, Referenzpersonen immer bewerten und nur
  belastbar leere Zusatzzeilen ausschließen.
- Geänderte Funktionen/Dateien: `software/verarbeitung/src/participant_bench/`
  `rules.py` (Spalten-/Zellprüfung), `signatures.py` (Beleginterpretation,
  Zellausschnitte, Prompt v4), `runner.py` (gemeinsame Präsenzstufe und optionale
  Detailaufrufe), `signature_review.py` (neue Zellbelege/Seitenkontext im neuen
  Prüflauf); `roster_benchmark/matching.py` und `error_report.py` übernehmen/
  erklären diese Belege über vorhandene Funktionen. Keine neue Metrikformel.
- Negative Zellbefunde nur mit nachvollziehbarer Zeilenbasis; mehrere
  Signaturspalten müssen sämtlich leer sein. Geschätzte/überlappende Zeilen,
  fehlende Geometrie, Spaltenkonflikte, Tinte und widersprüchliche Präsenz bleiben
  prüfpflichtig. Ein späterer negativer VLM-Befund löscht einen Widerspruch nicht.
  OCR-Pseudotext/Confidence beweist keine Signatur. Textwerte und Teilnehmerboxen
  werden nicht für die Signaturprüfung verändert; Referenznenner bleiben bestehen.
- Tests: neue `software/tests/test_signature_columns.py` (23 Regressionen),
  `software/tests/test_signature_details.py` und
  `software/api_firmen_pc/tests/test_api_models.py` mit geeigneter synthetischer
  Zellposition/Bildmarkierung erweitert. 996 lokale Tests (122,78 s),
  99 gezielte Tests (9,23 s), 48 API-Tests (12,89 s) erfolgreich; Ruff erfolgreich.
  Erste API-Fixture ohne belegte Zellposition wurde korrekt als partial/unklar
  behandelt und für den positiven Integrationsfall durch reale Fixture-Geometrie
  ersetzt. Keine externen Dienste/echten Modelle aufgerufen.
- Darstellung/Nachweis: bestehende Fehleranalyse zeigt Zellanzahl, Zeilenbasis,
  Unterschriftenspalte vorausgesetzt und verlinkte Originalzellen neben
  Ausschluss-/Prüfgründen. Synthetischer Report in
  `software/data/signature-column-20261116/synthetischer-nachweis-v2/comparison/`;
  6 HTML-Dateien, 117 lokale Links, 4 JS-/CSP-Prüfungen und Zählerabgleich
  erfolgreich. Im Standardvergleich 2 Ausschlüsse, 0 Extras/P-Beiträge;
  fehlende Referenzperson behält 4 Sollfelder. Keine Änderung historischer
  Vergleiche oder Ground Truth. Reale Ausschlussgüte damit nicht nachgewiesen.
- Konfiguration/Dokumentation: keine neuen Abhängigkeiten, Schwellen oder
  Konfigurationsschalter; bisherige Standardprofile und Ausschlussflag bleiben.
  `software/docs/signatur-referenzbewertung.md`, Framework-README und diese
  Übergabe aktualisiert. Aktiv automatisch in neuen strukturierten Läufen,
  Legacy-Belege und Antwortschema rückwärtskompatibel. Offen bleiben unabhängige
  Entwicklungsannotation und visuelle Browserabnahme. Fremde Änderungen erhalten.
- Zusätzlicher Grenzfall: reproduzierbarer zunächst fehlgeschlagener Test zeigte,
  dass ein langer Signaturstrich als horizontale Tabellenlinie interpretiert
  werden konnte. Die Grenze muss jetzt nachweisbar Text- und Signaturspalten
  durchlaufen; der Strich bleibt im vollständigen Zellbereich sichtbar. Der
  Regressionstest und 69 gezielte Signaturtests (4,95 s) bestehen. Abschließender
  Gesamtlauf mit 996 Tests, API-Suite und synthetischer Report inklusive
  Link-/JS-/CSP-/Zählerprüfung erfolgreich. Diff-Check erfolgreich.

### 2026-11-17 – Ursachen fehlender Felder mit unabhängiger Dokumentprüfung

- Auftrag: neue Seite „Ursachen fehlender Felder“ für den geöffneten Vergleich,
  Originalverfügbarkeit unabhängig von Modell-/OCR-Ausgaben, manuelle Annotation,
  zusätzliche lesbare Referenzteilmenge und unveränderte globale Qualitätswerte.
- Neue Dateien: `software/verarbeitung/src/participant_bench/roster_benchmark/`
  `document_availability.py` und `missing_fields_report.py` sowie
  `software/tests/test_document_availability.py` und
  `software/docs/document-availability.md`. Geändert: `scientific.py` (Version v7,
  Reportintegration), `cli.py` (`--document-annotations`), Framework-README,
  wissenschaftlicher Einstieg und diese Übergabe. Keine neue Abhängigkeit und
  keine parallele Metrik-/Matchingimplementierung; gespeicherte Zähler projiziert.
- Quellen: neuer Hauptbericht aus `20261117T083640Z-316aced8` ohne Inferenz,
  620 Felder/155 Personen je Verfahren. Teilprüfung zweier Original-PDFs:
  99 lesbare Felder, davon 13 Referenzabweichungen, 9 leere ID-Felder; 1 unklar
  und 511 ungeprüft. R_doc=86; assistierte Sichturteile ausdrücklich kein Goldset.
  Ursachen für VLM-Missing: 9 dokumentbedingt, 32 technische Übergänge,
  1 Zuordnungshypothese, 166 unbekannt. Keine OCR-Eingabeschuld beim direkten VLM.
- Docling-Archiv: auf Nutzerhinweis per Dateiname gesucht; exakte Quellprüfsumme
  unter `software/data/structure-real-20261102/pdfs/140829.pdf` wiedergefunden.
  Alte/neue Referenzreihenfolge unterscheidet sich in 16/18 Zeilen. Unabhängige
  Personenanker statt gleicher Zeilennummer zur Annotation verwendet; beide
  Archivseiten zusätzlich gesichtet. Separater Ein-Dokument-Bericht (72 Felder),
  44 geprüft / 30 für Zusatzmetrik geeignet. Von 17 fehlenden Docling-Feldern
  8 tatsächlich leere Dokumentfelder, 8 unbekannt, 1 Zuordnungshinweis.
- Berichte: `software/testframework/ergebnisse/ursachen-fehlender-felder-20261117-v4/`
  und `.../ursachen-fehlender-felder-docling-20261117-v3/`. Alle bisherigen globalen
  Scores und Teilnehmerwerte unverändert; v5-Docling behält alle gemeinsam
  vorhandenen Metrikwerte. 2.932 geschützte Dateien hashgleich, einschließlich
  aktueller Referenz/Originale und der Archivkopie. Keine historischen Reports,
  Ground Truth oder Quellausgaben überschrieben. Private aggregierte Nachweise
  unter `software/data/document-causes-20261117/`.
- Geprüft: 1.026 lokale Tests (122,11 s), 48 API-Tests (12,37 s), 30 neue
  Regressionen (zuletzt 3,55 s), 68 HTML-Dateien, 18.280 lokale Links, 62 JS-/
  CSP-Prüfungen, 2 UI-JSON-Blöcke, Original-PDF-Hashes und Zählerabgleiche
  erfolgreich. Ruff/Diff-Check erfolgreich. Ein im Gesamtlauf gefundener älterer
  Manifesttyp ohne document_id wird unterstützt; Originalseitenzahl maßgeblich.
- Aktiv/offen: Seite automatisch in neuen wissenschaftlichen Reports; manuelle
  Entwürfe bleiben ohne verbindliche Python-Übernahme wirkungslos für Scores.
  Ungeprüfte Fälle bleiben vollständig im Ausgangsnenner. Noch 512 Felder
  ungeprüft/unklar; weitere Originalprüfung und unabhängige Zweitannotation
  erforderlich. Visuelle Browserabnahme weiterhin offen. Vorgefundene fremde
  Änderungen und PDF-Löschungen erhalten; keine personenbezogenen Inhalte hier.

### 2026-11-17 – Wissenschaftliche Validität, Zusatzdiagnostik und Bachelorarbeit

- Auftrag: bestehende Komponenten an geeigneten Document-AI-Primärquellen prüfen,
  notwendige Evaluations-/Reportlücken ergänzen und LaTeX mit tatsächlicher
  Implementierung synchronisieren; keine Änderungen der Extraktionsverfahren,
  Ground Truth oder historischen Versuche.
- Neue Dateien: `software/verarbeitung/src/participant_bench/roster_benchmark/`
  `scientific_validity.py`, `scientific_validity_report.py`,
  `software/tests/test_scientific_validity.py`, `software/docs/scientific-validity.md`.
  Geändert: `scientific.py` (Analyse v8, technische Ergänzungen/Integration),
  `scientific_efficiency.py`, `cli.py` (`--anls`, `--page-annotations`),
  wissenschaftlicher Einstieg, Framework-README und diese Übergabe.
- Ergänzt: optionale ANLS-Feldadaption auf unveränderten Feldgutschriften mit
  R-Nenner und Distanzschwelle <0,5; Originalrollen-Dreifeldkonsistenz auf dem
  vorhandenen Identitätskriterium; unabhängige Seiten-/Personenannotation und
  Strata mit vollständigen FN-Nennern; mehrere Ursachenbefunde je Feld;
  Rohtextauffindbarkeit ohne CER/WER- oder Identitätsbehauptung; JSON-Syntax,
  gespeicherte Schemaquoten und wiederholte Seitenversuche. Fehlende Messwerte
  nicht geschätzt, Extras global erhalten, Signaturen weiterhin reine Präsenz.
- Methodische Auswahl: bestehende Feldstatus, h/m/g, Dokumentverfügbarkeit,
  Matchinggegenproben und Effizienzmessungen wiederverwendet. Kein TEDS ohne
  Tabellenbaum, kein Beziehungs-F1 ohne Kanten, kein Gesamtmittel inkompatibler
  Qualitätsdimensionen. Zusatzwerte nicht automatisch Halluzinationen. Referenz-
  und technische Stufenbelege getrennt; direkte VLMs ohne vorgeschaltete OCR.
- HTML/Export: `validity.html` mit allen Zusatzdimensionen, Originalwertpaaren,
  ANLS-Beiträgen, Zeilenzählern, fünf kombinierbaren Ursachenfiltern und CSV/JSON.
  Zusatzübersicht hinter der bestehenden Haupttabelle. Erster Gesamtlauf fand
  zwei Regressionen wegen deren Verschiebung; Darstellung korrigiert, bestehende
  Sortier-/Nennerprüfungen danach unverändert erfolgreich. Alte Manifestseiten
  können für technische Erwartungszähler `source_sha256` statt document_id nutzen.
- Reale Neuanalyse: `wissenschaftliche-validitaet-20261117-v3` auf zehn PDFs,
  20 Seiten, 155 Referenzpersonen und 620 Feldern je Verfahren. Alle bisherigen
  Qualitätswerte aller fünf Matchingansichten exakt erhalten; 4.492 geschützte
  Dateien hashgleich. 57 Extraktionsmodule und vorhandene Matching-/Metrik-
  Quellen unverändert; keine neue Inferenz. 34 unabhängige Seitenlokalisierungen
  aus vier gesichteten Originalseiten; 121 unknown, Qualität unklassifiziert.
  ANLS und Zeilenkonsistenz nur zusätzliche Diagnosen, kein Qualitätsgewinn.
- Bachelorarbeit: `chapters/02_grundlagen.tex`, `03_methodik.tex`,
  `04_umsetzung.tex`, `05_ergebnisse.tex`, `06_diskussion.tex`,
  `frontmatter/abkuerzungsverzeichnis.tex`, `verified_sources.bib`, README,
  BUILDSTATUS. Fünf neue verifizierte Primärquellen; bestehende Donut-/Docling-/
  FUNSD-Einträge erhalten. Bootstrap-Falschzitat am Zuordnungsalgorithmus entfernt,
  Garantie-/Überlegenheitsbehauptungen eingeschränkt, Methodik und Limitationen
  erläutert. Ausschließlich nachgewiesene Entwicklungsdiagnosen ergänzt.
- Prüfungen: 1.053 lokale Tests (122,20 s), 48 API-Tests (11,84 s), 27 neue
  Regressionen (zuletzt 1,76 s), 45 gezielte Tests (3,25 s), Ruff und Diff-Check
  bestanden. 58 HTML-Dateien, 16.367 Dateilinks, 55 Skript-/CSP-Prüfungen,
  1 UI-JSON-Block, Originalhashes/Zähler erfolgreich; fünf kombinierte Filter
  in Node. Edge-Headless-Screenshot der Zusatzübersicht visuell geprüft.
- LaTeX: lokaler Build erfolgreich, 81 Seiten, 41 zitierte Einträge,
  keine doppelten Schlüssel, fehlenden Zitate/Verweise oder Overfull-/Underfull-
  Boxen. Neue relevante Seiten und Kontaktübersichten visuell geprüft;
  PDF im Buildordner und als `bachelorarbeit/thesis.pdf`. Keine neuen Pakete.
  Der bekannte epstopdf-Hinweis bleibt. Windows-Pfadauflösung/GPU-Unterprozess
  in Sandbox blockiert; lokale Build-/Headless-Prüfungen vom automatischen Review
  mit erweitertem Zugriff zugelassen, danach erfolgreich.
- Aktiv/offen: Zusatzdiagnostik automatisch bei neuen Analysen, ANLS opt-in;
  Seiten-/Qualitätslabels ohne Eingabe unknown. Private Nachweise unter
  `software/data/scientific-validity-20261117/`. Weitere unabhängige Annotation,
  Zweitprüfung, vollständige Seitentranskripte, kontrollierte Effizienzstudien und
  unberührte Testdaten bleiben offen. Vorgefundene Änderungen/Löschungen erhalten;
  keine personenbezogenen Einzelinhalte oder Modellantworten in dieser Übergabe.

### 2026-11-17 – Einfacher PDF-Umfang und Zufallsauswahl in CMD-Startern

- Auftrag: vor einem Testframework-Lauf bequem z.B. drei zufällige Dokumente
  auswählen. Lokaler Basisstarter ergänzt die Frage; Vierer-/Fünferstarter erben
  sie. API-Starter reicht Anzahl/Seed ebenfalls an die gemeinsame CLI durch.
- Implementiert in neuer `document_sampling.py`: einmalige Auswahl eindeutiger
  PDF-SHA256-IDs, frischer oder expliziter Seed, prüfbare Population/ausgewählte
  IDs, sichere Wiederverwendung und HTML-/JSON-Nachweis. Aliasdateien bleiben
  für bestehende Mehrdeutigkeitsprüfungen erhalten. `pdf.prepare` rendert nur
  ausgewählte PDFs mit sämtlichen Seiten, `validate_manifest` prüft den ganzen
  gespeicherten Eingabepool. Globaler/Framework-Runner und CLI reichen die
  Auswahl durch, ohne Referenzdaten an die Extraktion zu geben.
- Optionen: `--documents N`, `--sample-seed S`, `--all-documents`, für CMD intern
  `--prompt-documents`. Enter/alle = Gesamtbestand, ungültige Zahl erneut fragen,
  EOF = Abbruch mit Erklärung. Resume/Manifest verwendet gespeicherte Auswahl
  ohne Rückfrage und ohne neue Anzahl/Seed. `--pruefen` bleibt nicht interaktiv.
  API-CMD alternativ mit PowerShell-Parametern `-Documents`, `-SampleSeed`,
  `-AllDocuments`. Private API-Umgebung/Schutzregeln beibehalten.
- Dateien: neue `software/verarbeitung/src/participant_bench/document_sampling.py`,
  `software/tests/test_document_sampling.py`,
  `software/api_firmen_pc/tests/test_document_sampling_start.py`; geändert:
  `pdf.py`, `runner.py`, `roster_benchmark/{runner,cli,evaluation,scientific}.py`,
  `software/start_testframework.cmd`, API-CMD/`run-private-api.ps1`, beide
  Framework-READMEs und diese Übergabe. Keine Konfigurations-/Metrikänderung.
- Geprüft: 1.073 lokale Tests (125,51 s), 51 API-Tests (12,24 s), 95 gezielte
  Tests (15,14 s), 20 neue lokale Regressionen zuletzt 2,17 s, drei neue
  PowerShell-Parameterregressionen 0,93 s; Ruff/Diff-Check bestanden. Echter
  Fünfer-CMD mit `--help`, Legacy-Weitergabe, Anzahl/Seed, Gruppenmehrdeutigkeit,
  alle Seiten, unveränderte Originale und Resume-/Manifestgrenzen getestet.
- Reale Vorschau: zehn vorhandene PDFs, drei ausgewählt mit Seed 42, sechs
  Seiten gerendert, Originalhashes gleich, kein Modellaufruf. Nachweise unter
  `software/data/document-sampling-20261117/`. Bestehende Daten/Ergebnisse/GT,
  fremde Änderungen und PDF-Löschungen erhalten. Aktiv in neuen CMD-Starts;
  normale Python-Aufrufe ohne Promptflag bleiben wie bisher nicht interaktiv.
- Grenze/nächster Schritt: PDF-Auswahl ist ein verkürzter Funktionstest, kein
  Ersatz für einen geprüften Studienplan. Kursreferenzen bleiben vollständig
  für ausgewählte Schulungen, auch bei mehreren PDFs desselben Kurses. Für
  einen echten Modelllauf CMD starten und gewünschte Anzahl eingeben.

### 2026-11-18 – Detaillierte Erkennungsqualität nach Teilnehmer-Schriftart

- Auftrag: h/m/g-Verteilung und Qualität der vier Textfelder transparent nach
  Verfahren, Dokument und Feldtyp auswerten, ohne GT/Extraktion/alte Ergebnisse
  zu ändern. Zunächst Repository-/Übergabestand und vorhandene Funktionen geprüft.
  GT-Schriftart ist teilnehmerbezogen; keine feldgenaue Annotation vorhanden.
- Geändert: `software/verarbeitung/src/participant_bench/roster_benchmark/`
  `schriftart_report.py` (neue Projektion `analyse_fields`), `scientific.py`
  (Einbindung und Analyseversion v9); neu: `schriftart_analysis_report.py` und
  `software/tests/test_schriftart_analysis.py`. Dokumentation aktualisiert:
  `software/docs/schriftart.md`, `scientific-evaluation.md`, beide Framework-
  READMEs und diese Übergabe. Keine neuen Abhängigkeiten oder Konfigurationen.
- Berechnung: bestehende Feld-Auditvektoren, `project`, `scores`, `sum_counts`
  und Statusaggregation wiederverwendet. GT-Population einmal pro Filterumfang;
  Gleichheit der Referenzwerte/-labels zwischen Verfahren und konsistente Labels
  innerhalb einer Person geprüft. Global P/FP einschließlich unpaariger Ausgaben
  nachgewiesen erhalten; keine Schriftart aus Modellergebnissen abgeleitet.
- Darstellung: separate `handschrift_maschinenschrift.html`, CSV und JSON;
  Tabellen, drei SVG-Diagramme, fünf kombinierbare Filter, GT/Originalwert/Status/
  Ähnlichkeit/PDF-Links pro Feld. R-Verteilung und Feldtypen, E/W/M, fehlende
  Original-Endwerte vs. vorhandene, nicht nutzbare Endwerte, Exact Recall,
  Coverage, bedingte Ähnlichkeit mit D/Σs und unklare Zuordnungen. Fehlerzahlen,
  W/R, M/R und Anteile an allen Gruppenfehlern getrennt, auch g und unbekannt
  im Anteilsnenner; Schriftartfilter verändert diesen Nenner nicht. R/D=0 führt
  zu nicht definierter Qualität. Breite Tabellen horizontal scrollbar, damit
  mehrstellige Zähler nicht innerhalb der Zahl umbrechen.
- Dokumentbasis: unabhängige lesbare/referenzgleiche Teilmenge separat; unbekannte
  Originale bleiben in der Referenzbasis. Unabhängige Personenseitenzuordnung
  aus bestehendem Protokoll, einzelne Kurs-PDFs als Kursumfang, sonst ungeprüfte
  Kursgruppe. Fehlende Referenzpersonen bleiben enthalten. Unterschriften sind
  ausgeschlossen, g wird nicht in h/m aufgeteilt; keine neue Dokumentannotation.
- Referenznachweis: neue Ausgaben `handschrift-maschinenschrift-20261118-aktuell`
  (3 PDFs/47 Personen/188 Felder, h16/m31), `-zehn-pdfs` (10 PDFs/155 Personen/
  620 Felder, h44/m111), `-docling` (1 PDF/18 Personen/72 Felder, alle unbekannt).
  Vollständige `metrics.json` und Übersichten aller fünf Matchingansichten
  identisch mit Quellen; 4.077 historische Dateien hashgleich. Gesicherte
  Metrik-/Matching-/Feldbewertungs-/Dokumentverfügbarkeitsdateien unverändert.
  Keine Inferenz. Nachweise in `software/data/handwriting-analysis-20261118/`.
- Tests: 13 neue Regressionen für h/m/g/unknown, ungleiche Gruppengrößen,
  Teil-/Leer-/maskierte GT, ungültige IDs, Zusatzpersonen, fehlende Personen,
  unbekannte Dokumentverfügbarkeit, unabhängige Lokalisierung, inkompatible
  Referenz-/Labelstände, Signaturausschluss, Reportintegration und echte
  JS-Filterlogik über Node. 1.086 lokale Tests erfolgreich (223,64 s), 51 API-
  Tests (21,28 s), nach reinem Tabellenbreitenfix 13 neue Tests erneut (2,63 s).
  Ruff und Diff-Check bestanden. Finale Offline-QA: 96 HTML-Dateien, 27.455 lokale
  Dateilinks, 87 Skript-/CSP-Prüfungen, sechs JSON-Blöcke und 170 vorberechnete
  Ansichten geprüft; Feldpartitionen und Auditabgleich konsistent. Aktueller
  Bericht und Docling-Unknown-Verteilung in Edge-Headless visuell geprüft.
  Sandbox blockierte Edge-Grafikprozess; automatisches Review genehmigte die
  lokale Sichtprüfung mit isoliertem Projektprofil und erweitertem Zugriff.
- Grenzen/nächster Schritt: deutliche Referenzscore-Unterschiede zwischen den
  Teilnehmergruppen, aber kein kausaler HTR-Nachweis. Zehn-PDF-R_doc=86 nur m,
  13 lesbare Referenzkonflikte; Docling R_doc=30 unklassifiziert. Dreidokumentlauf
  ohne Originalfeldprüfung; keine g-Beispiele. Docling nicht in vergleichbaren
  h/m-Ranglisten, spätere Labels nicht in alte Snapshots übertragen. Für belastbare
  Gruppenvergleiche feldgenaue unabhängige Originalprüfung und Zweitannotation
  ergänzen. Historische Daten, vorgefundene Änderungen und sieben PDF-Löschungen
  erhalten. Keine personenbezogenen Einzelwerte oder Rohantworten hier gespeichert.

### 2026-11-18 – Lokales VLM von 4B auf 8B erweitern

- Auftrag: eine Modellgröße größeres VLM für neue reguläre Testframework-Läufe
  einbauen. Tatsächliche Konfiguration, vorhandene Ladefunktionen und Hardware
  geprüft: Qwen3-VL-4B, RTX 4090 Laptop mit 16 GiB. Offizielle Modellkarte,
  aktuelle Revision und Quantisierungsdokumentation geprüft.
- Neue Profile: `software/configs/benchmark-vlm8b.yaml`,
  `benchmark-four-vlm8b.yaml`, `benchmark-five-vlm8b.yaml`. Beide Bildverfahren
  verwenden Qwen/Qwen3-VL-8B-Instruct bei fester Revision
  `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` in `models/qwen3-vl-8b`.
  Neue Variante ausdrücklich `main_comparison: false`; festes 4B-Hauptprofil
  und bisherige Vierer-/Fünferprofile bleiben gleich. Textmodell, Prompts,
  Bild-/Tokenbudgets und Matching-/Metrikregeln nicht geändert.
- Geändert: `software/verarbeitung/src/participant_bench/models.py` erweitert
  vorhandenes int8-Laden auf VLM-Sprachschichten. Bildencoder/Merger und
  Ausgabekopf bleiben BF16; keine CPU-Auslagerung, keine stillen Fallbacks.
  11-GiB-Startbudget plus bisherige Reserve. `software/testframework/config.yaml`
  sowie `software/start_testframework_4.cmd` und `_5.cmd` wählen neue Profile;
  Basisstarter übernimmt das geänderte Frameworkprofil. Nutzer kann mit
  `--extraction-config configs/benchmark-five.yaml` weiter explizit 4B wählen.
- Dokumentation: `software/README.md`, `software/testframework/README.md`,
  `software/docs/gpu-inference.md` und diese Übergabe aktualisiert. Parameter-
  und Quantisierungswechsel getrennt dokumentiert: 4B-BF16 gegen 8B-int8 ist
  kein isolierter Parameterzahlversuch. Keine neue Inferenzabhängigkeit oder
  Paketbindungsänderung; hf-xet 1.8.0 nur temporär isoliert im Diagnoseordner.
- Installation: vier Gewichtsdateien mit insgesamt 17.534.339.512 Bytes sowie
  Processor/Tokenizer vollständig aus offizieller Quelle heruntergeladen und
  per SHA-256 verifiziert. Langsamer Netztransport durch offiziellen Hub/Xet
  mit Dateisperren ergänzt; Download-/Monitoring-/GPU-Helfer beendet. Automatisches
  Review erlaubte ausschließlich öffentliche Modell-/Downloadwerkzeugabrufe,
  keine Projektdokumente übertragen. Bestehende Modelle nicht überschrieben.
- Tests: `software/tests/test_gpu_loading.py` ergänzt um beide VLM-Quantisierungs-
  pfade, BF16-Ausnahmen, unveränderten Default und drei neue Profile mit gleichem
  Textmodell und identischen VLM-Einstellungen. 25 gezielte Tests (5,07 s),
  1.091 lokale Tests (150,45 s), 51 API-Tests (12,68 s), Ruff/Diff-Check bestanden.
  API-Aufruf anfangs mit falschem Interpreter/Repo-Basetemp korrigiert; deren
  Schutz verlangt externe temporäre Credential-Fixtures. Keine Änderung dieses
  Schutzes, keine echten API-/Credential-Aufrufe durch die Tests.
- Hardware-Funktionsnachweis: echter 8B-Smoke mit zwei synthetischen Bildern
  erfolgreich, Ladezeit 9,61 s plus 12,79 s Gewichtsprüfung, Warm-up 1,97 s.
  Alle 8.767.123.696 Parameter auf CUDA, 252 int8-Sprachschichten, Bildencoder
  und Ausgabekopf BF16. Gewichte 9,86 GiB; maximale PyTorch-Allokation 10,66 GiB,
  reserviert 11,04 GiB (ohne Treiber/fremde Prozesse). Beide Bildanfragen gültig
  und nicht abgeschnitten, ein exakter Texttreffer von zwei; keine Qualitäts-
  oder Handschrift-Überlegenheit aus diesem Funktionstest ableiten. Modell
  anschließend geschlossen, Speichergrenze wiederhergestellt.
- Nachweise: `software/data/vlm8b-20261118/`, insbesondere `smoke-proof.json`,
  synthetische Bilder/Antworten und Schutzinventar. 7.567 geschützte historische
  Dateien, feste Profile, Paketbindungen und Metrik-/Matchingquellen hashgleich.
  Keine Änderungen an GT, historischen Berichten, Bachelorarbeit oder API-Profilen.
  Vorhandene fremde Änderungen und sieben PDF-Löschungen erhalten.
- Aktiv/offen: normale lokale CMD-Läufe verwenden jetzt 8B. Nächster sinnvoller
  Schritt ist `start_testframework_5.cmd --documents 3` als neuer Referenzlauf;
  für kontrollierte Modellvergleiche identische Dokumentauswahl/Seed verwenden.
  Kein vollständiger Referenzlauf gestartet und kein Qualitätsgewinn behauptet.

### 2026-11-18 – Fertigstellung und Absicherung der dokumentweiten Spaltenzuordnung auf PDF-Folgeseiten (inkl. Audit vorangegangener Teiländerungen)

- Auftrag: Behebung fehlender oder verschobener Spaltenzuordnungen auf der zweiten
  und weiteren PDF-Seiten ohne eigene Spaltenüberschriften in `ocr_llm`, `paddle_llm`,
  `docling`, `vlm` und `ocr_vlm`; kritisches Audit der durch ein Nutzungslimit
  unterbrochenen Vorarbeiten der vorherigen Agentensitzung; Ergänzung seitenweiser
  Diagnosen im HTML-Bericht sowie reproduzierbarer Vorher-Nachher-Vergleich
  getrennt nach ersten Teilnehmerseiten und Folgeseiten.
- Geänderte Dateien:
  - `software/verarbeitung/src/participant_bench/column_context.py`
  - `software/verarbeitung/src/participant_bench/column_headers.py`
  - `software/verarbeitung/src/participant_bench/ocr_layout.py`
  - `software/verarbeitung/src/participant_bench/structure.py`
  - `software/verarbeitung/src/participant_bench/structured_mapping.py`
  - `software/verarbeitung/src/participant_bench/table_mapping.py`
  - `software/verarbeitung/src/participant_bench/structure_assignment.py`
  - `software/verarbeitung/src/participant_bench/unlimited_assignment.py`
  - `software/verarbeitung/src/participant_bench/extraction_prompts.py`
  - `software/verarbeitung/src/participant_bench/vlm_cells.py`
  - `software/verarbeitung/src/participant_bench/models.py`
  - `software/verarbeitung/src/participant_bench/report.py`
  - `software/verarbeitung/src/participant_bench/roster_benchmark/detail_report.py`
  - `software/verarbeitung/src/participant_bench/roster_benchmark/error_report.py`
  - `software/tests/test_column_continuation_audit.py`
  - `software/tests/test_field_pipeline_trace.py`
  - `software/docs/document-columns.md`
- Zweck der Änderungen:
  - Dokumentweiter Spaltenkontext (`document-column-context-v4-ruled-rows`) speichert
    pro PDF-Dokument die zuletzt verlässlich erkannte Tabellenstruktur (Spaltenrollen,
    Spaltenreihenfolge, normalisierte X-Intervalle, Quellseitennummer), unterstützt
    vorgeschaltete Deck-/Leerseiten und isoliert unterschiedliche PDFs strikt.
  - Schutz vor Spaltenverschiebung bei leeren Zellen (`personnel_number`) auf
    handschriftlichen Folgeseiten, Schutz vor Zeilenverschmelzung in Docling Stage 2b
    (`x_conflict`), Beibehaltung der linken Bandtoleranz `-0,012` und proportionaler
    Teilspannenprüfung in `structure_assignment.py` sowie kompakte Übergabe von
    `DOCUMENT_COLUMN_CONTEXT` an `vlm` / `ocr_vlm` ohne Auslösung leerer
    `participants`-Listen.
  - Seitenweise Spaltenzuordnungsdiagnose (`assigned_fields`, `failed_assignments`,
    Quellseite, Geometrievergleich und Ablehnungsgründe) in `report.html`,
    `document_column_mappings.csv`, `details.html` und `extraction_errors.html`.
- Ausgeführte Prüfungen und Ergebnisse:
  - `.\software\.venv\Scripts\python.exe -m pytest -q software/tests` -> **1.100 passed in 141,81 s**.
  - `Set-Location software/api_firmen_pc; $env:NO_PROXY='127.0.0.1,localhost'; .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp C:\Users\TechLAB_NB_2\AppData\Local\Temp\agy_api_pytest` -> **51 passed in 14,49 s**.
  - `.\software\.venv\Scripts\ruff.exe check software/verarbeitung/src/participant_bench/ software/tests/` -> **All checks passed**.
  - Reproduzierbarer Vorher-Nachher-Benchmark auf `140829.pdf` (`software/runs/20261118T121320Z-ed8f9224`
    und `software/runs/20261118T122048Z-a161ca63`; Evaluation in
    `software/testframework/ergebnisse/20261118T121755Z-57a0a3fb` und
    `software/testframework/ergebnisse/20261118T122249Z-09ff6d57`) sowie
    seitengetrennte 10-Dokumente-Auswertung ($R=620$) durchgeführt und nachgewiesen.
- Offene Punkte / nächster sinnvoller Schritt:
  - Einen vollständigen 10-Dokumente-GPU-Neuextraktionslauf über `start_testframework_5.cmd`
    (wahlweise mit 4B- oder 8B-VLM-Profil) starten, damit sämtliche Folgeseiten
    auch in den gespeicherten Rohantworten den neuen VLM-Fortsetzungsprompt nutzen.

### 20.11.2026 · Qwen3-8B für lokale Textverfahren

- Auftrag: Das lokale LLM für einen Vergleich mit dem vorhandenen 8B-VLM in
  derselben Modellfamilie und Größenklasse konfigurieren.
- Geänderte Dateien: `software/configs/benchmark-8b.yaml`,
  `benchmark-four-8b.yaml`, `benchmark-five-8b.yaml`,
  `software/testframework/config.yaml`, `software/start_testframework_4.cmd`,
  `software/start_testframework_5.cmd`, `software/tests/test_gpu_loading.py`,
  `software/README.md`, `software/testframework/README.md` und
  `software/docs/gpu-inference.md`.
- Zweck: Vorhandene, fest versionierte Qwen3-8B-Gewichte für beide lokalen
  Textverfahren aktivieren. Bildcheckpoint und Inferenzparameter der
  Bildverfahren stammen aus dem bestehenden 8B-VLM-Profil. Aufruf,
  Inferenzparameter und Grenzen des Modellvergleichs sind dokumentiert.
- Prüfungen: 77 gezielte Tests, anschließend alle 1.103 lokalen Pytest-Tests
  (152,37 s), Ruff, `git diff --check` sowie die beiden CMD-Aufrufe mit
  `--pruefen` erfolgreich.
  Der GPU-Vergleich mit `--documents 1 --sample-seed 42` und den vier
  Modellverfahren wurde in 1.387,7 s abgeschlossen. Die Laufidentität bestätigt
  beide Modellrevisionen und denselben Textcheckpoint für OCR- und
  Paddle-Zuordnung. Der HTML-Vergleich enthält alle vier Verfahren.
- Nächster Schritt für eine breitere Qualitätsaussage: das 8B-Profil mit
  `start_testframework_5.cmd --all-documents` auf demselben PDF-Bestand wie
  das frühere 4B-Text-/8B-Bildprofil auswerten.

### 20.11.2026 · Flexible Feld- und Namenseinsortierung (Ursachenbehebung systematischer Spaltenversätze)

- Auftrag: Ursachenanalyse des wiederkehrenden Fehlzuordnungsmusters (Vorname fehlt / landet in Organisation, Nachname in Vorname, Organisation in User ID) anhand von Code und lokalen Ergebnisartefakten sowie Umbau von starren Positions-/Nachbearbeitungsregeln auf flexible, inhalts- und kontextbewusste Feld- und Namenszuordnung.
- Geänderte / neue Dateien:
  - `software/verarbeitung/src/participant_bench/field_signals.py` (neu)
  - `software/verarbeitung/src/participant_bench/column_headers.py`
  - `software/verarbeitung/src/participant_bench/unlimited_assignment.py`
  - `software/verarbeitung/src/participant_bench/name_parts.py`
  - `software/verarbeitung/src/participant_bench/schema.py`
  - `software/verarbeitung/src/participant_bench/extraction_prompts.py`
  - `software/verarbeitung/src/participant_bench/models.py`
  - `software/verarbeitung/src/participant_bench/vlm_cells.py`
  - `software/verarbeitung/src/participant_bench/structure_assignment.py`
  - `software/verarbeitung/src/participant_bench/document_names.py`
  - `software/verarbeitung/src/participant_bench/structured_mapping.py`
  - `software/verarbeitung/src/participant_bench/table_mapping.py`
  - `software/tests/test_flexible_field_assignment.py` (neu)
  - `software/tests/test_field_pipeline_trace.py`
- Zweck:
  - Behebung von sechs in `20261118T135848Z-6d63ef6c` / `20261118T161201Z-b25fd46d` nachgewiesenen Ursachen: (1) Links-/Spaltenversatz in `identity_cells` auf geerbten VLM-/OCR-VLM-Folgeseiten bei leerer ID-Spalte inkl. Überschreiben semantischer Felder durch starre Zellenindizes; (2) Schema-Key-Echos in `identity_headers` auf Folgeseiten; (3) verworfene kombinierte Namenszellen bei `first_name=None`/`last_name=None`; (4) diakritika-sensitive Header-Normalisierung und Leerstring/`None`- bzw. getrennte Namensechos in `participant_header_echo`; (5) blindes Tauschen kommaloser Namenspaare auf mehrzeiligen Seiten durch Komma-Evidenz in `DocumentNameOrders`; (6) `check_ocr_evidence`-Abbruch bei über `table_line_groups` zusammengezogenen OCR-Zellen in `ocr_llm` sowie starre `col_b = col_a + 1`-Annahme im headerlosen `docling`-Fallback.
  - Einführung flexibler semantischer Felder in `VisualCellParticipant` (`v28`), geschützter Folgeseiten-Recovery ohne Verfälschung expliziter aktueller Spaltenüberschriften und evidenzbasierter Spaltenbewertung (`infer_headerless_columns_by_evidence`) für `docling` ohne zusätzliches LLM.
- Ausgeführte Prüfungen und Ergebnisse:
  - `.\software\.venv\Scripts\python.exe -m pytest -q software/tests` -> **1.109 passed in 215,11 s**.
  - `.\software\.venv\Scripts\python.exe -m pytest -q software/tests/test_field_pipeline_trace.py software/tests/test_flexible_field_assignment.py` -> **37 passed in 4,46 s**.
  - API-Tests aus `software/api_firmen_pc` (`PYTHONPATH=src`, `$env:NO_PROXY='127.0.0.1,localhost'`, `--basetemp C:\Users\TechLAB_NB_2\AppData\Local\Temp\agy_api_pytest`) -> **51 passed in 16,19 s**.
  - `.\software\.venv\Scripts\ruff.exe check software/verarbeitung/src/participant_bench/ software/tests/` -> **All checks passed!**; `git status --short software/api_firmen_pc/` leer (unberührt).
  - Reproduzierbare Evaluation per Replay eingefrorener Antworten (`20261118T135848Z-6d63ef6c` gegen `20261118T161201Z-b25fd46d`, $R=620$): Verbesserungen bei `vlm` ($R_{\mathrm{exact}}$ $66{,}77\,\% \to 72{,}90\,\%$, `id_is_org_fuzzy` $8 \to 0$, `org_is_name_fuzzy` $7 \to 0$), `ocr_vlm` ($56{,}13\,\% \to 64{,}19\,\%$, `id_is_org_fuzzy` $8 \to 0$), `ocr_llm` ($57{,}58\,\% \to 59{,}68\,\%$, $100\,\%$ Seiten-Erfolg) und null Regressionen bei `paddle_llm` ($65{,}16\,\%$) sowie `docling` (`20261118T122048Z-a161ca63`: $18/18$).
  - Live-GPU-Check auf `140829.pdf` (`20261120T110139Z-6c04f932`, `vlm` und `ocr_vlm` mit Qwen3-VL-8B-Instruct und `v28`): $4/4$ Seiten `valid`, `vlm` $36/72$ exakt, `ocr_vlm` $41/72$ exakt, `id_is_org=0`, `org_is_name=0` (Ausgabeverzeichnisse isoliert in Scratch).
- Offene Punkte / nächster sinnvoller Schritt:
  - Vollständiger Benchmark-Lauf (`software/start_testframework_5.cmd --all-documents`) über alle Referenz-PDFs, um die End-to-End-Auswirkung des `v28`-Prompts/Schemas auch auf allen übrigen PDFs zu messen.

### 23.11.2026 · Teilnehmerzeilen, formatplausible Felder und Duplikatprüfung

- Auftrag: Ursachen ausgelassener und unplausibler Teilnehmer untersuchen,
  Namensaufteilung und ID-Vergleich verbessern, mögliche Doppeleinträge und
  Beleglage im HTML zeigen. Lokale Ressourcen und historische Referenzen schützen.
- Betroffene Extraktionsdateien unter `software/verarbeitung/src/participant_bench/`:
  `row_recovery.py`, `field_signals.py`, `identifiers.py`, `document_names.py`,
  `unlimited_assignment.py`, `hybrid.py`, `extraction_prompts.py` und `models.py`.
  Ursprüngliche Werte, Modellantworten, OCR- und Positionsbelege bleiben lesbar.
  Fehlende Namensbestandteile werden aus eindeutigen Zellen derselben Zeile
  zugeordnet. Ergänzte Zeilen brauchen eigene Namens- und ID-Evidenz im
  Tabellenkörper. Unklare Beobachtungen und Formatabweichungen bleiben prüfbar.
- Auswertung unter `roster_benchmark/`: `duplicate_review.py`, `metrics.py`,
  `field_assessment.py`, `matching.py`, `config.py`, `evaluation.py`, `error_report.py`,
  `assignment_report.py`, `detail_report.py`, `report.py`, `scientific.py`.
  Die physische Zeilentrennung und ein möglicher gemeinsamer Referenzanker werden
  getrennt von der tatsächlichen Eins-zu-eins-Zuordnung gezeigt.
- Aktiv: `participant-json-v30-budgeted-row-evidence` und
  `matching.strip_numeric_q_prefix` in `software/testframework/config.yaml` und
  `software/api_firmen_pc/testframework/config.yaml`. Der eine API-Konfigurationseintrag
  erhält die getestete Vergleichsparität. Alte Vergleichssnapshots ohne Schalter
  behalten ihre bisherige ID-Regel. Dokumentiert in `software/testframework/README.md`
  und `software/docs/teilnehmerpruefung.md`.
- Tests unter `software/tests/`: `test_participant_row_review.py` neu,
  `test_handwriting_retention.py` und `test_field_pipeline_trace.py` aktualisiert.
  Final 1.122 lokale Pytests (130,16 s), 51 API-Pytests (12,25 s), Ruff und
  Diff-Check erfolgreich. Der erste lange Windows-Basetemp erzeugte Pfadfehler,
  der Volltest mit kurzem Basetemp bestand. Keine externen Modellaufrufe.
- Referenznachweis: Basisbericht `20261120T185016Z-1a759bc9`, neue Ergebnisse
  unter `software/data/row-review-20261123/`. `replay-final` verarbeitet gespeicherte
  Antworten. `budget-final/comparison` enthält den rekonstruierten Vergleich mit
  zwei zusätzlichen erfolgreichen GPU-Antworten. `verify_budget.py` prüft alle
  20 OCR-VLM-Eingaben gegen die verwendeten Bild-, Systemprompt-, Textprompt- und
  Schemahashes sowie die finalen Textwerte. `budget-verification.json` und
  `replay-final/integrity.json` enthalten die Nachweise. 2.718 Dateien aus
  Quelllauf, Basisbericht und Referenz hashgleich. Links in Bericht, Fehleranalyse
  und Detailansicht geprüft.
- Gemessen: Paddle 86 → 96 strenge Identitätstreffer von 155, 370/126/124 →
  400/113/107 exakte/falsche/fehlende Felder. OCR-VLM 135 → 151 Best-Fit-Paarungen,
  weiterhin 96 strenge Identitätstreffer, 404/110/106 → 424/122/74 Felder.
  Bei OCR-LLM und VLM bleiben die Feldsummen gleich. Formatabweichungen im
  Zustand `read` über alle Verfahren 73 → 0. Ein VLM-Duplikatverdacht mit
  Konflikt zwischen Merkmalen und Best-Fit-Paarung; physische Doppelung ungeprüft.
- GPU: Zwei frühere OOM-Seiten in `20261123T080131Z-58ebea20` mit zwei
  Extraktionsaufrufen und 11,31 GiB PyTorch-Spitze verarbeitet. Allgemeine
  Kompaktierung in `20261123T081139Z-91c0f3b9` auf einer anderen PDF lieferte
  47 statt 54 exakte Felder. Deshalb nur große native Paddle-Hinweise kürzen.
  Die 18 übrigen Seiten verwenden wieder identische vollständige Prompts.
- Grenze und nächster Schritt: Es gibt keine neu gemessene Gesamtlaufzeit über
  alle zehn PDFs. Die Bytegrenze auf unabhängigen Listen und abweichenden
  Layouts prüfen. Die vier noch ungepaarten OCR-VLM-Referenzpersonen und den
  Duplikatverdacht anhand der Originalzeilen lokalisieren, bevor daraus eine
  tatsächliche Auslassung oder doppelte Eintragung abgeleitet wird.

### 2026-11-23 – Dokumentweite User-ID-Prüfung, Folgeseiten-Fix, OOM-Fallback, OCR-Rules & API-Schema

- Auftrag: Umsetzung der empfohlenen Qualitäts-, Stabilitäts- und Baseline-Verbesserungen inkl. expliziter Regel, dass doppelte `user_id`-Werte innerhalb eines Dokuments bei übereinstimmender Person (z. B. maschinenschriftlicher + handschriftlicher Eintrag) zulässig bleiben, bei verschiedenen Personen jedoch als Konflikt markiert werden.
- Geänderte / neue Dateien:
  - Extraktion/Konfiguration: `software/verarbeitung/src/participant_bench/field_signals.py` (`same_person_names`, `flag_document_user_id_duplicates`), `document_names.py` (Integration in `finalize`), `vlm_cells.py` (`_matches_row_name`, `_inherited_row_shifted`, `parse_visual_response`), `column_headers.py` & `structure_assignment.py` (Geburtsdatum-Header als `date`), `rules.py` (`find_headers`, `_fuzzy_or_role_headers`, `_layout_with_context`, `extract_rules_with_context`), `hybrid.py` (`force_compact`), `models.py` (`_is_cuda_oom`, `_release_cuda_cache`, Retry in `LocalModel.extract`), `config.py` (`ModelConfig.reread_uncertain_crops: bool = False`), `crop_reread.py` (neu), `runner.py` (`rules_layouts`, `flag_field_formats`/`flag_document_user_id_duplicates` für `docling`/`ocr_rules`, optionales `reread_page_crops`), `software/configs/benchmark.yaml` & `software/configs/local.yaml` (`rules.header_aliases`).
  - Evaluation/Bericht: `software/verarbeitung/src/participant_bench/roster_benchmark/duplicate_review.py`, `metrics.py`, `error_report.py`.
  - API: `software/api_firmen_pc/src/participant_api/models.py` (`self.method in VISION_METHODS`) und `software/api_firmen_pc/tests/test_api_models.py`.
  - Tests: `software/tests/test_improvements_20261123.py` (neu, 6 Tests).
- Prüfungen:
  - `software\.venv\Scripts\python.exe -m pytest -q`: **1.128 bestanden in 139,90 s** (0 fehlgeschlagen).
  - `software\api_firmen_pc\.venv\Scripts\python.exe -m pytest --basetemp C:\Users\TechLAB_NB_2\AppData\Local\Temp\pytest-api-check -q` (`BypassSandbox: true`, da der Sandbox-Netzwerkfilter lokale Loopback-HTTP-Aufrufe mit HTTP 400 abweist): **52 bestanden in 18,33 s** (0 fehlgeschlagen).
  - `software\.venv\Scripts\python.exe -m ruff check software\verarbeitung software\tests software\api_firmen_pc`: `All checks passed!`.
  - `git diff --check`: ohne Befund.
- Offline-Replay ohne neue GPU-Inferenz auf `software/runs/20261123T082851Z-489c2a75` ($5$ PDFs, $R=296$ Felder, Basis `20261123T095145Z-bb627a0f`):
  - `vlm`: $180 \to 183$ exakte Felder, $73 \to 70$ falsche, $43 \to 43$ fehlende; $7\times$ `conflicting_duplicate_user_id`, $2\times$ `same_person_double_entry`.
  - `ocr_vlm`: $177 \to 178$ exakte Felder, $77 \to 68$ falsche, $42 \to 50$ fehlende.
  - `ocr_rules`: $0 \to 84$ exakte Felder ($68/74$ zugeordnete Personen, $105$ falsche, $107$ fehlende, $184$ zusätzliche Felder).
- Aktiv vs. optional vs. offen: Alle Sicherheits-, ID-Prüfungs-, Folgeseiten-, `date`-Header-, OOM-Fallback-, `ocr_rules`- und API-Fixes sind aktiv konfiguriert; `reread_uncertain_crops` bleibt standardmäßig `false` (getestet mit Fake-Modell, realer GPU-Wirkungsnachweis auf Handschrift steht aus). Offen bleiben vollständiger 10-PDF-GPU-Lauf, ungesehener Pilot-/Testlauf, fehlende Dokument-/Seiten-/Zweitannotationen, Prozesskosten-Erhebung für `bachelorarbeit/chapters/05_ergebnisse.tex`, visuelle Browserabnahme und Git-Commit.

### 2026-11-24 – 10-PDF-GPU-Benchmark (`640275a`), OOM-/Crop-Reread-Korrekturen und visuelle HTML-Prüfung

- Auftrag: Ausführung des offenen 10-PDF-5-Verfahren-GPU-Benchmarks, Evaluation von `reread_uncertain_crops: true`, visuelle Prüfung der HTML-Berichte und Git-Sicherung ohne Erfinden externer Referenz- oder Kostendaten.
- Code-Commits und Nachbesserungen:
  - Commit `640275a` auf `main` (52 Code-, Test-, Konfigurations- und Doku-Dateien; keine PDFs/Läufe/Zugangsdaten).
  - Nachbesserungen nach der ersten Probe: [`models.py`](software/verarbeitung/src/participant_bench/models.py) (`traceback.clear_frames` vor `_release_cuda_cache()` und kaskadierender OOM-Fallback `compact_hybrid_hints` $\to$ `compact_hybrid_hints+downscale_image_0.75`), [`crop_reread.py`](software/verarbeitung/src/participant_bench/crop_reread.py) (Zeilenlokalisierung über `row_evidence` oder `prepare_rows(structure, "paddle_structure")`, eindeutiges `ruled_row_boxes`, `>= 32 px`-Padding), [`runner.py`](software/verarbeitung/src/participant_bench/runner.py) (unbedingtes Schreiben von `crop_rereads`), [`software/tests/test_improvements_20261123.py`](software/tests/test_improvements_20261123.py) (erweitert auf 7 Tests).
- Prüfungen:
  - `software\.venv\Scripts\python.exe -m pytest -q`: **1.129 bestanden in 152,35 s** (`0` fehlgeschlagen).
  - `software\.venv\Scripts\python.exe -m ruff check software\verarbeitung software\tests software\api_firmen_pc`: `All checks passed!`; `git diff --check`: ohne Befund.
  - Statische HTML-/Link-Prüfung auf `software/testframework/ergebnisse/20261123T154734Z-772c8bd3`: `0` defekte lokale Links über $22.181$ Verweise; `"Doppeleintrag"` und `"Widersprüchliche ID-Dopplung"` in `extraction_errors.html` vorhanden.
  - Visuelle Browserprüfung über temporären lokalen Nur-Lese-Server (`127.0.0.1:18765`, anschließend beendet) per `browser`-Subagent (`BROWSER_HOST_FACTS`: `visited_origins: http://127.0.0.1:18765`, `blocked_origins: none`), da `msedge.exe --headless` zweimal scheiterte/hing: `report.html`, `handschrift_maschinenschrift.html`, `missing_fields.html` und `validity.html` vollständig geladen ($0$ Konsolen-/Netzwerkfehler, $0$ defekte sichtbare `<img>`, $3$ SVGs auf `handschrift_maschinenschrift.html`); auf `extraction_errors.html` (`25,6 MB`) `domcontentloaded`, $0$ Konsolenfehler sowie Überschrift/Erklärung/Tabelle `"Mögliche doppelte Eintragungen · manuelle Prüfung"` im Viewport bestätigt (Voll-DOM-Scan unterhalb des Viewports lief in den 30-s-Tool-Timeout).
- Reale GPU-Benchmarks auf RTX 4090 Laptop GPU:
  - **10-PDF-5-Verfahren-Lauf (`20261123T124145Z-38c9bbc0` $\to$ `20261123T154734Z-772c8bd3`, Commit `640275a`, `configs/benchmark-five-8b.yaml`, $R = 620$, Basis `20261120T185016Z-1a759bc9`):** `ocr_rules` $0 \to 271$ exakt ($43{,}71\,\%$, $5{,}1\,\mathrm{s}$), `ocr_llm` $351 \to 351$ ($56{,}61\,\%$, $1\,898{,}1\,\mathrm{s}$), `paddle_llm` $370 \to 401$ ($64{,}68\,\%$, $2\,139{,}9\,\mathrm{s}$), `vlm` $423 \to 450$ ($72{,}58\,\%$, $3\,339{,}7\,\mathrm{s}$, $154/155$ Personen), `ocr_vlm` $404 \to 425$ ($68{,}55\,\%$, `tech` $0{,}9 \to 1{,}0$, $20/20$ gültige Seiten, $0$ OOMs, $3\,674{,}4\,\mathrm{s}$).
  - **Crop-Reread-Proben (`reread_uncertain_crops: true`):** Vor-Fix-Läufe `20261123T155126Z-1e168790` (`20261123T161034Z-80bec86d`, `146074`/`146079`, $0$ Crops, $1\times$ OOM unter $12{,}63$-GiB-Restriktion bei parallelem Edge-Aufruf) und `20261124T075405Z-2896e073` (`20261124T080642Z-4bae54d6`, `140829`, $0$ Crops). Nach-Fix-Lauf `20261124T081258Z-54b09cd3` (`20261124T082129Z-92612c7c`, `140829`, `ocr_vlm`): $13$ Crops ($7$ angewendet inkl. $3$ Wertänderungen, $5$ verworfen/unleserlich, $1$ JSON-Fehler; $+40{,}62\,\mathrm{s}$; $500{,}5\,\mathrm{s}$ gesamt), $42/72$ exakt und $S_{\mathrm{det.}} = 89{,}56\,\%$ (vs. $89{,}40\,\%$). Option bleibt standardmäßig `false`.
- Offen: Unabhängige Zweit-/Dokument-/Seitenannotationen, ungesehener Pilot-/Testlauf ($30\text{--}50$ Listen), reale BMW-Prozesskostenmessung (`t_manuell`, `t_Prüfung`, `w_Personal`, `e_Seite`) sowie optional Übernahme der neuen 10-PDF-8B-Werte in `bachelorarbeit/chapters/05_ergebnisse.tex` inkl. Neubau von `thesis.pdf`.

### 2026-11-24 – Integration der 10-PDF-8B-Ergebnisse mit fiktiven Analogbeispielen in die Bachelorarbeit (`d13d1e1` + Tex-Build)

- Auftrag: Einarbeitung der 10-PDF-8B-Ergebnisse, der Crop-Reread-Gegenprobe und der aktuellen Schutzmechanismen in die Bachelorarbeit ausschließlich ohne personenbezogene Echtdaten (nur explizit gekennzeichnete fiktive Analogbeispiele).
- Geänderte Dateien: `bachelorarbeit/frontmatter/{kurzfassung,abstract}.tex`, `bachelorarbeit/chapters/{01_einleitung,04_umsetzung,05_ergebnisse,06_diskussion,07_fazit}.tex`, `bachelorarbeit/appendices/anhang.tex`, `bachelorarbeit/BUILDSTATUS.md` und diese Übergabe. `bachelorarbeit/thesis.pdf` lokal aktualisiert (`.gitignore`).
- Datenschutzprüfung: Automatischer Diff-Abgleich über `107` hinzugefügte LaTeX-Zeilen gegen `588` normalisierte Referenz-Tokens aus `143754Completions.xlsx` ohne Befund (`0` Treffer); verwendet werden ausschließlich fiktive Analogbeispiele (`Testperson A/B/C`, `00123456`/`Q123456`/`Q987654`, `AB-12`, `XY-123`).
- Build & Visuelle Prüfung: `bachelorarbeit/build.ps1` (Standard-Sandbox) beendet mit Exitcode `0` (**85 Seiten**, `0 Overfull \hbox`, `0 Underfull \hbox`, `0` unaufgelöste Referenzen/Zitate, `0` BibTeX-Warnungen); geänderte Seiten (`3`, `5`, `50`, `59`--`61`, `64`, `66`, `68`, `73`, `84`) gerendert und visuell geprüft.
- Verbleibende `\TODO`-Platzhalter in `05_ergebnisse.tex`: ungesehener Pilot-/Finaltest ($30$--$50$ Listen), unabhängige Dokument-/Seiten-/Zweitannotationen sowie reale BMW-Prozesskostenmessungen.

### 07.12.2026 · Qwen3.5-9B als lokales Vergleichsprofil

- Auftrag: Separaten lokalen Modelltest mit eigener Start-CMD erstellen.
- Geändert: `software/start_testframework_qwen35.cmd`,
  `software/configs/benchmark-qwen35-9b.yaml`, `software/testframework/README.md`,
  `software/tests/test_gpu_loading.py` sowie `models.py`, `doctor.py` und
  `runner.py` unter `software/verarbeitung/src/participant_bench/`.
- Zweck: Dieselbe Revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a` für
  Textzuordnung und Bildextraktion im Fünf-Verfahren-Benchmark, einschließlich
  Regelbaseline. Der lokale Bildlader wählt die Modellklasse anhand des
  Checkpoints und deaktiviert Thinking im Bildprompt. Der Umgebungsbericht und
  die Laufidentität erfassen die tatsächlich importierte Paketversion auch bei
  einer `uv`-Überlagerung. Der 8B-Vergleich ist per gleicher Dokumentzahl und
  gleichem Seed reproduzierbar.
- Geprüft: `--pruefen` und `--help` der neuen CMD, 58 gezielte Pytest-Tests,
  Ruff und `git diff --check` erfolgreich. Im lokalen Volltest 1.134 bestanden,
  ein Fehler in der vorhandenen Signatur-Nachprüfung (`KeyError: document_id`
  beim PDF-Export). GPU-Probe mit verkleinertem Testcheckpoint und originalem
  Tokenizer/Bildprozessor erfolgreich für `Qwen3_5ForCausalLM` (auch mit
  abschnittsweiser Vorverarbeitung) und `Qwen3_5ForConditionalGeneration`, beide
  unter Transformers 5.12 und LLM.int8 auf `cuda:0`.
- Offen: Der Download der rund 19,3 GB Originalgewichte stockte bei Hugging
  Face trotz Wiederaufnahme über HTTP und Xet. Teilstücke liegen im lokalen
  Modellordner. Transformers 5.12 ist lokal verfügbar. Als Nächstes
  `start_testframework_qwen35.cmd --setup` fortsetzen. Nach verifiziertem
  Download den Qwen3.5-Starter und `start_testframework_5.cmd` auf derselben
  PDF-Stichprobe für einen realen Qualitäts- und Laufzeitvergleich auswerten.

### 07.12.2026 · API-Anbindung und historische GATE-Ergebnisse in der Bachelorarbeit

- Auftrag: Die gelieferte API-Audit-Zusammenfassung in die Bachelorarbeit
  einarbeiten. Geändert in `bachelorarbeit/` sind die Kapitel 01 und 03 bis 07,
  `frontmatter/kurzfassung.tex`, `frontmatter/abstract.tex`,
  `verified_sources.bib` und `BUILDSTATUS.md`. `thesis.pdf` wurde lokal
  neu gebaut. Die Änderungen betreffen die Arbeit und ihre Dokumentation.
- Der Text unterscheidet implementierte Schnittstelle, archivierte
  Laufkonfiguration, technischen Erfolg und Extraktionsqualität. Berichtet
  werden Originalrollen und Namensswap-Sensitivität, Feld- und
  Teilnehmerkennzahlen, Folgeseitenfehler und die Reichweite des
  Entwicklungsversuchs. Der Lauf `20261112T083033Z-ef379ba3` und der
  Vergleich `20261112T083621Z-ba57e8ba` sind über das interne Audit belegt.
- Geprüft: Feldbilanzen und exakte Metriken nachgerechnet, keine
  Referenznamen/-IDs im hinzugefügten LaTeX-Text, `git diff --check`
  erfolgreich. TinyTeX-Build mit erweitertem Pfadzugriff erfolgreich.
  87 Seiten, keine über- oder untervollen Boxen oder aufzulösenden
  Zitate/Verweise. Neu gesetzte Seiten und Übergänge gerendert und
  visuell geprüft. Projekt-PDF und geprüfte Build-PDF sind hashgleich.
- Offen: Historische Rohartefakte für eine unabhängige Reproduktion ins
  interne Arbeitsumfeld übernehmen, sofern verfügbar. Für einen belastbaren
  Vergleich mit lokalen Verfahren Eingabebilder, Prompt-/Codestand und
  Bewertungsansicht kontrollieren. Experimentelle Freigabe und Kosten bleiben
  außerhalb des vorliegenden Entwicklungsnachweises.

### 07.12.2026 · Markierte PDF-Fassung der Bachelorarbeit

- Auftrag: Die API-Überarbeitung als separate PDF mit Änderungsmarkierungen
  liefern und dieses Vorgehen dauerhaft festlegen. Geändert wurden
  `AGENTS.md`, `.gitignore`, `bachelorarbeit/README.md`,
  `bachelorarbeit/BUILDSTATUS.md` und der neue lokale PDF-Vergleich
  `bachelorarbeit/mark_thesis_changes.py`.
- Die Ausgangsfassung aus Git-Stand `8ec6dd1` wurde separat gebaut. Die
  erzeugte `bachelorarbeit/thesis_aenderungen.pdf` umfasst 106 Seiten.
  Sie enthält die Legende, 87 aktuelle Seiten (23 mit gelber Markierung)
  und 18 Auszüge der vorherigen Fassung mit roten Durchstreichungen.
- Geprüft wurden Seitenzählung, Übereinstimmung der Lesefassung mit dem
  aktuellen Teil der Vergleichs-PDF, Verweisziele und gerenderte Seiten.
  Ruff und `git diff --check` erfolgreich.
- Die Dokumentationsregel ist für künftige Überarbeitungen aktiv. Vor Beginn
  jeweils die aktuelle Lesefassung als Vergleichsstand sichern und nach
  dem Neubau Textmarkierungen sowie bei Bedarf sichtbare Änderungen an
  Layout und Abbildungen prüfen.

### 2026-12-07 – API-Zusammenfassung und vorhandenen Referenzvergleich geprüft

- **Auftrag:** API-Anbindung und ihre Ergebnisse möglichst genau für eine
  spätere Übernahme durch ChatGPT in die Bachelorarbeit zusammenfassen.
- **Geänderte Datei / Zweck:** ausschließlich `AGENTEN_UEBERGABE.md`; aktuellen
  API-Nachweis und wissenschaftlich unterschiedliche Bewertungsansichten
  dauerhaft festhalten. Zusammenfassung im Chat; keine Änderung an Quellcode,
  Konfiguration, historischen Ergebnissen oder Bachelorarbeitstexten.
- **Grundlage / Ergebnis:** API-Lauf `20261112T083033Z-ef379ba3` und Vergleich
  `20261112T083621Z-ba57e8ba`, zehn Entwicklungs-PDFs/zwanzig Seiten.
  Formal zwanzig gültige Antworten. Originalrollen 425 exakte Felder und
  81,82 % weicher F1, Standard mit Namens-Swap 427 und 82,17 %; jeweils
  53/155 vollständig korrekte Datensätze. Referenzgestütztes Matching und
  normalisierte IDs ausdrücklich von unabhängiger Identität/Zeichentreue trennen.
- **Prüfungen:** API-Suite 48 bestanden (32,03 s); vier gespeicherte
  Provenienzprüfsummen korrekt, CSV-/JSON-Kernzähler und Metrikbilanzen konsistent.
  Keine externe Inferenz oder Übertragung realer Dokumente. Nur aggregierte
  Befunde dokumentiert; keine Zugangsdaten, Umgebungswerte oder Personeninhalte.
- **Offen / nächster sinnvoller Schritt:** Ergebnisse deskriptiv mit
  Originalrollen als Hauptsicht in die Arbeit übernehmen. Abweichende aktuelle
  Signaturkonfiguration, fehlende Signaturreferenzen, Spaltenprobleme und
  ungeprüfte Studienmetadaten beachten; Kosten und allgemeine Modellüberlegenheit
  sind durch diesen Bestand nicht nachgewiesen.

### 2026-12-07 – API-Zusammenfassung als Markdown bereitgestellt

- **Auftrag:** die zuvor im Chat erarbeitete ausführliche Zusammenfassung als
  Markdown-Datei bereitstellen.
- **Geänderte Dateien / Zweck:** neu
  `software/docs/api-anbindung-und-ergebnisse-bachelorarbeit.md`; diese Übergabe
  ergänzt. Eigenständig verständliche Dokumentation der Anbindung, des
  gespeicherten Versuchs und der Ergebnisse für die spätere wissenschaftliche
  Ausarbeitung, mit relativen Verweisen auf Quellen und lokale Artefakte.
- **Prüfungen / Ergebnis:** alle lokalen Dateiverweise auf vorhandene Ziele
  geprüft; Kernkennzahlen mit archivierten JSON-Daten abgeglichen;
  `git diff --check` ohne Befund. Keine neue Modellinferenz oder Firmenverbindung;
  die zuvor bestandenen 48 API-Tests gelten als dokumentierter Auditstand und
  wurden für diesen reinen Dokumentationsschritt nicht wiederholt.
- **Offen / nächster sinnvoller Schritt:** Markdown als Grundlage in ChatGPT
  beziehungsweise die Bachelorarbeit übernehmen; Originalrollen als Hauptsicht,
  normalisierte IDs und Entwicklungsdatenstatus ausdrücklich beibehalten.

### 2026-12-07 – Elf ausstehende Commits per Fast-forward integriert

- **Auftrag / Ausgangslage:** ausstehende Pulls mergen. GitHub-Suche und direkte
  Pull-Request-Liste zeigen keine offenen PRs. Lokaler `main` elf Commits hinter
  `origin/main`; Remote-Branchspitze über GitHub direkt bestätigt.
- **Übernommen / Dateien:** vorhandene elf Remote-Commits `f98fe56..c3f897e`
  per `git merge --ff-only origin/main` integriert, insgesamt 155 betroffene
  Dateien entsprechend dem vorhandenen Remote-Verlauf. Zusätzlich nur diese
  Übergabe lokal ergänzt; kein neuer Code oder neuer Commit erstellt.
- **Datenerhalt:** lokale API-Dokumentation vorab unter
  `software/.cache/merge-20261207-c3f897e/` gesichert und Übergabe vorübergehend
  gestasht. Zwei ausschließlich dokumentarische Konfliktblöcke so aufgelöst,
  dass beide Fassungen vollständig enthalten sind. API-Markdown bytegleich;
  keine unaufgelösten Konflikte. Sicherungsdateien bleiben lokal ignoriert.
- **Prüfungen / Ergebnis:** `HEAD == origin/main == c3f897e`, Ahead/Behind 0/0;
  52 API-Tests bestanden (40,00 s), `git diff --check` ohne Befund. Keine neue
  externe Inferenz oder eigenständige Änderung an Bachelorarbeitstexten;
  vorhandene Remote-Änderungen übernommen, PDFs hier nicht neu gebaut.
- **Offen / nächster sinnvoller Schritt:** Git-Integration abgeschlossen;
  API-Markdown und zusammengeführte Übergabe bleiben als lokale uncommittete
  Dokumentation erhalten. Vor weiteren fachlichen Änderungen den neuen Stand
  und die aktualisierten Regeln in `AGENTS.md` zugrunde legen.

### 07.12.2026 · Auswertung der beiden lokalen Qwen-Piloten

- Auftrag: Die abgeschlossenen Läufe Qwen3-8B/Qwen3-VL-8B und Qwen3.5-9B
  vergleichen. Geändert wurden diese Übergabe und die ignorierten,
  separaten Diagnoseartefakte unter `software/.cache/qwen35-fence-replay-3m3odwxe/`.
  Originalberichte und Extraktionen wurden geprüft und blieben hashgleich.
- 8B live: Extraktion `20261207T094024Z-453bcfab`, Bericht
  `20261207T095820Z-3fbacae5`. 9B live: Extraktion
  `20261207T090003Z-3ed4de6e`, Bericht `20261207T093442Z-09e6dcf1`.
  Eingaben, beide vorbereiteten Seitenbilder, Referenzsnapshot und
  Zuordnungsregeln stimmen überein. 1 Entwicklungs-PDF, 18 Referenzpersonen,
  72 Felder. Beide Feldbilanzen sind konsistent. Die Laufzeiten enthalten
  unterschiedlich genutzte Caches (Paddle-Feldzuordnung im 8B-Lauf 2/2
  Cache-Treffer, im 9B-Lauf 0/2). Die Transformers-Versionen sind
  4.57.6 bzw. 5.12.0. Der Systempromptstand stimmt überein. Bei einigen
  Seiten weicht der dynamisch erzeugte Kontext ab.
- Originalrollen, live, exakte Felder 8B zu 9B: `ocr_rules` 34 zu 34,
  `ocr_llm` 37 zu 39, `paddle_llm` 44 zu 47, `vlm` 49 zu 27, `ocr_vlm` 51 zu 0.
  8B hat 10/10 gültige Verfahrensseiten, 9B 7/10. Alle drei Ausfälle sind
  vollständig eingefasste Markdown-JSON-Blöcke. Kein CUDA-OOM, kein
  Ausgabetokenlimit bei den betroffenen Antworten.
- Offline-Replay: Die Kontrolle mit unveränderten Rohantworten reproduziert
  27/72 und 0/72. Entfernen ausschließlich der drei Codeblock-Hüllen und
  Wiederverarbeitung mit denselben Rasterbildern, Paddle-Belegen und
  Referenzwerten ergibt `vlm` 55 exakt / 14 falsch / 3 fehlend,
  exakter F1 78,01 Prozent und 8/18 vollständige Datensätze. Für `ocr_vlm`
  50 exakt / 9 falsch / 13 fehlend, F1 76,34 Prozent und 7/18 vollständig.
  Der direkte VLM-Replay erreicht 17/28 exakte Handschriftfelder gegenüber
  11/28 im 8B-VLM-Live-Lauf. Die Ergebnisse sind eine einzelfallbezogene
  Diagnose ohne neue Modellinferenz.
- Offen: JSON-Codeblock-Format im produktiven Pfad separat absichern und
  anschließend mit frischen Modellantworten auf identischen, breiteren
  PDF-Stichproben nachprüfen. Laufzeitvergleich mit gleich warmen oder
  gleich kalten Caches ausführen.

### 07.12.2026 · Lokale Prüf-PDF mit den Modelleingaben

- Auftrag: Gebündelt zeigen, welche Bilder und Texte das Modell erhält.
  Erstellt wurden die Prüf-PDF unter `software/data/modelleingaben-8b-20261207/`
  und das lokale Erzeugungsskript
  `software/.cache/build_8b_model_input_pdf.py`.
- Quelle: der jüngste 8B-Stichprobenlauf `20261207T094024Z-453bcfab`. Für
  direktes VLM und OCR+VLM wurden die zwei Bildraster der laufgleichen
  Prozessorkonfiguration rekonstruiert. Die Textprompts enthalten den
  OCR-Beleg einschließlich der Namensreihenfolge-Abfrage. Die zwei
  gespeicherten Paddle-Textzuordnungen sind als Cache-Replay gekennzeichnet.
- Geprüft: Originalhashes erhalten, Promptprüfsummen und alle neun
  gespeicherten Eingabetokenzahlen abgeglichen, pixelgleiche Darstellung der
  beiden Raster von je 1.216 × 832 Pixeln, fünf eindeutige Systemprompts,
  Seitenbegrenzungen und PDF-Verweise. Die 17 Seiten sind lokal verfügbar.
  Repräsentative gerenderte Seiten wurden visuell geprüft. Keine neue
  Modellinferenz und kein automatischer Eingabe-PDF-Export eingebaut.

### 07.12.2026 · Gebündelte strukturierte Teilnehmendenausgaben

- Auftrag: Die fertigen Teilnehmerlisten als eine PDF bereitstellen.
  Ausgabe: `software/data/teilnehmerausgaben-8b-20261207/teilnehmerausgaben_8b.pdf`.
  Die Datei bündelt die fünf vorhandenen Ergebnis-PDFs aus den jeweiligen
  `ergebnis_pdf/`-Ordnern des Laufs `20261207T094024Z-453bcfab`.
- Geprüft: Zehn PDF-Seiten einschließlich Übersicht, fünf funktionierende
  Abschnittslinks und pixelgleiche Darstellung aller Ergebnislisten.
  PDF- und JSON-Quelldateien sind hashgleich. Kein neuer Modelllauf und
  keine Änderung an der Bachelorarbeit oder am Exportcode.

### 07.12.2026 · API-VLM-Parität mit den lokalen VLM-Änderungen

- **Auftrag:** Sicherstellen, dass alle Änderungen am lokalen VLM auch im
  API-Modellpfad wirksam und vergleichbar abgebildet sind.
- **Geänderte Dateien:**
  - `software/api_firmen_pc/src/participant_api/models.py`: `prompt_metadata(...)`
    in `APIModel.generate`-Metadaten ergänzt; verlustfreies Durchreichen ohne
    Resampling bei `scale == 1.0`.
  - `software/verarbeitung/src/participant_bench/runner.py`, `signatures.py`,
    `rules.py`: `_model_label(...)` für `models_required`/`models_used` bei
    API-Backends ohne `repo`, `"API-VLM page evidence"` in
    `signature_components`, `api_vlm` als `location_source` in der
    Zeilenlokalisierung und Signaturzell-Auswertung.
  - `software/api_firmen_pc/configs/api.yaml`,
    `software/api_firmen_pc/scripts/export_company_bundle.py`,
    `software/api_firmen_pc/README.md`: Vererbung von `vlm-comparison.yaml`
    inkl. `rules.header_aliases` (`geburtstag`/`geburtsdatum`), `8192`
    Ausgabetoken und `1048576` `max_pixels` in `api.yaml`; Export-Bundle um
    `benchmark.yaml`, `benchmark-vlm8b.yaml` und `benchmark-8b.yaml` ergänzt;
    README aktualisiert.
  - `software/api_firmen_pc/tests/test_api_startup.py`,
    `software/api_firmen_pc/tests/test_api_models.py`: Paritätsprüfungen für
    Konfiguration/Bundle, `prompt_metadata`, mehrseitige VLM-Fortsetzung mit
    Spaltenversatzschutz, Namenszellen-Widerspruch, User-ID-Duplikatprüfung,
    `ergebnis_pdf/`-Export sowie optionales `reread_uncertain_crops: true`.
- **Ausgeführte Prüfungen (Stand nach letzter Codeänderung):**
  - `ruff check` auf `software/verarbeitung/src/participant_bench`,
    `software/tests`, `software/api_firmen_pc/{src,tests,scripts}`: fehlerfrei
    (`All checks passed!`).
  - API-Testsuite (`software/api_firmen_pc/tests` mit Loopback-Server,
    synthetischen Daten und externem `--basetemp`): **55 bestanden (14,50 s)**.
  - Lokale Testsuite (`software/tests`): **1.134 bestanden, 1 vorbestehender
    Fehlschlag (147,51 s)** in `tests/test_signature_details.py`
    (`KeyError: 'document_id'` in `document_export.py:239` über
    `signature_review.py:116` aus Commit `c3f897e`, außerhalb des Auftrags).
- **Status / Abgrenzung:** Implementiert und durch synthetische Loopback- sowie
  Konfigurationstests nachgewiesen; kein echter GATE-API-Lauf und kein
  Referenzvergleich mit Live-API-Antworten ausgeführt.
- **Offen / nächster Schritt:** Aktualisiertes Firmen-PC-Bundle über
  `software/api_firmen_pc/scripts/export_company_bundle.py` exportieren und auf
  dem Firmen-PC einen kontrollierten Vergleichslauf auf identischen PDF-Seiten
  durchführen (dabei `pdf.auto_orient: false` in `api-bmw.yaml` beachten).

### 07.12.2026 · Mehrseiten- und Folgeseitenführung für API- und lokales VLM verstärkt

- **Auftrag:** Sicherstellen, dass das VLM (insbesondere über die Firmen-API)
  mehrseitige Teilnehmerlisten erkennt und auf Folgeseiten ohne Titel oder
  gedruckte Spaltenüberschriften das Spaltenschema der vorherigen Seite
  übernimmt, statt `participants: []` zurückzugeben.
- **Geänderte Dateien:**
  - `software/verarbeitung/src/participant_bench/extraction_prompts.py`:
    Promptversion auf `participant-json-v32-multipage-continuation-schema`
    erhöht; `UNKNOWN`, `MULTIPAGE` und `VISION` explizit um Mehrseiten-Verhalten,
    Übernahme des vorherigen Spaltenschemas auf überschriftslosen Folgeseiten,
    Verbot leerer `participants: []`-Antworten bei sichtbaren Personen sowie
    explizites Auslesen von Zeilen auch bei fehlender/leerer User-ID erweitert.
  - `software/verarbeitung/src/participant_bench/runner.py`: `page_count` pro
    Dokument in `model.document_page_context` übergeben.
  - `software/verarbeitung/src/participant_bench/models.py`: `_previous_column_headings`
    ergänzt; `LocalModel.extract` (von `APIModel` geerbt) sendet nun
    `DOCUMENT_PAGE_CONTEXT` auf Seite 1 mehrseitiger PDFs, erweitert
    `DOCUMENT_COLUMN_CONTEXT` um `page_number`/`page_count`/`previous_headings`
    sowie klare Schema-Übernahmeanweisungen bei verifiziertem Gitter und sendet
    `CONTINUATION_PAGE_CONTEXT` (`geometry_verified: false`, `previous_page_schema`
    aus bereinigten Überschriften ohne Personenwerte) auf Folgeseiten ohne
    erkannte Gitterlinien; alle drei Kontextblöcke betonen nun zusätzlich das
    Auslesen von Zeilen trotz fehlender/leerer User-ID.
  - `software/tests/test_field_pipeline_trace.py`,
    `software/tests/test_headerless_visual_context.py`,
    `software/api_firmen_pc/tests/test_api_models.py`: Promptversions-Check
    aktualisiert sowie lokale und API-Loopback-Tests für gitterlose
    Folgeseiten (inkl. leerer User-ID und ohne Personenwert-Leak) ergänzt.
- **Ausgeführte Prüfungen (Stand nach letzter Codeänderung):**
  - `ruff check` auf `software/verarbeitung/src/participant_bench`,
    `software/tests`, `software/api_firmen_pc/{src,tests,scripts}`: fehlerfrei
    (`All checks passed!`).
  - Gezielte lokale VLM-/Prompt-/Folgeseitentests (`test_extraction_prompts.py`,
    `test_field_pipeline_trace.py`, `test_flexible_field_assignment.py`,
    `test_headerless_visual_context.py`, `test_column_continuation_audit.py`):
    **106 bestanden (3,43 s)**.
  - API-Testsuite (`software/api_firmen_pc/tests` mit Loopback-Server,
    synthetischen Daten und externem `--basetemp`): **56 bestanden (14,84 s)**.
- **Status / Abgrenzung:** Implementiert und über gezielte lokale sowie
  synthetische API-Loopback-Tests nachgewiesen; vollständige lokale Suite nicht
  erneut gelaufen, und kein Live-Lauf am Firmen-GATE-Endpunkt ausgeführt.
- **Offen / nächster Schritt:** Firmen-PC-Bundle mit
  `export_company_bundle.py` neu exportieren und mehrseitigen Referenzlauf auf
  dem Firmen-PC gegen GATE prüfen.

### 07.12.2026 · Vergleichs-PDF Handschrift vs. Maschinenschrift (10-PDF-8B-Lauf)

- **Auftrag:** Bereitstellen einer PDF-Auswertung, wie gut die Verfahren
  Handschrift im Vergleich zu Maschinenschrift erkennen.
- **Erzeugt (lokal ignoriert):**
  - `software/data/handschrift-maschinenschrift-8b-20261207/handschrift_maschinenschrift_8b.pdf`
    (5 Seiten Querformat-A4, Lesezeichen, eingebettete `schriftart_analysis.json`).
  - `software/.cache/build_handschrift_maschinenschrift_pdf.py` (Generator-Skript)
    sowie Vorschaubilder unter `software/.cache/handschrift_pdf_preview/`.
- **Datenbasis & Prüfungen:** Quelle ist unverändert
  `software/testframework/ergebnisse/20261123T154734Z-772c8bd3/scientific/schriftart_analysis.json`
  (Originalrollen-Ansicht, $R = 620$: $176$ Handschrift- / $444$
  Maschinenschrift-Felder). SHA-256 der Quelldatei vor und nach Erzeugung
  identisch (`8f5d00ccd0f49a41bccdb560acb86bb317bd93ade6a913ee5b7f5f8603d7e105`);
  Summenkonsistenz je Verfahren und Feldtyp geprüft; alle 5 Seiten als
  150-DPI-PNG gerendert und visuell abgenommen. Keine Code-, Test-, Metrik-
  oder LaTeX-Änderungen.

### 08.12.2026 · API-Ausgabebudget (`max_new_tokens: 24576`) gegen Thinking-Token-Abbruch erhöht

- **Auftrag:** Ursache der abgebrochenen zweiten Seiten im API-Lauf
  `20261208T082750Z-2847812c` (beispielhaft `140830.pdf` S. 2) klären und
  `max_new_tokens` erhöhen.
- **Ursachenbefund (`20261208T082750Z-2847812c` / `20261208T083807Z-d23c3a9d`):**
  4 von 20 Seiten (`140829` S. 2, `140830` S. 2, `146079` S. 2, `162575` S. 1)
  brachen mit `output_budget_reached: true` (`output_tokens: 8192`) ab und
  lieferten 0 bzw. 243 Zeichen JSON, weil bei `google/gemini-4-hydrogen`
  interne Reasoning-/Thinking-Tokens das `max_tokens`-Budget vor Ausgabe des
  JSON ausschöpften (verantwortlich für alle 40 fehlenden Personen im Lauf).
- **Geänderte Dateien:**
  - `software/api_firmen_pc/configs/api-bmw.yaml`,
    `software/api_firmen_pc/configs/api-ocr.yaml`,
    `software/api_firmen_pc/configs/api.yaml`: `max_new_tokens` für die
    API-Profile (`vlm`, `ocr_llm`) von `8192` auf `24576` erhöht; in
    `api-bmw.yaml` und `api-ocr.yaml` zusätzlich `timeout_seconds: 300` ergänzt
    (`signature.max_new_tokens: 192` und lokale GPU-Konfigs unverändert).
  - `software/api_firmen_pc/tests/test_api_startup.py`: Paritäts- und
    Konfigurationstests auf `24576` und `timeout_seconds == 300` angepasst.
- **Ausgeführte Prüfungen:**
  - `ruff check` auf `software/api_firmen_pc/src` und `software/api_firmen_pc/tests`:
    fehlerfrei (`All checks passed!`).
  - API-Testsuite (`software/api_firmen_pc/tests`, Loopback/synthetische Daten):
    **56 bestanden (33,81 s)**.
- **Status / Abgrenzung:** Konfiguriert und über lokale Loopback-/Konfigtests
  verifiziert; erneuter Live-Lauf gegen den Firmen-GATE-Endpunkt und ggf.
  Bundle-Re-Export stehen aus.

### 08.12.2026 · `reasoning_effort: low`, `32768` Tokens und gezielte PDF-Dateiauswahl (`--file` / `-Files`)

- **Auftrag:** Im GATE-Lauf `20261208T121947Z-9899fac9` /
  `20261208T123311Z-9f9b397f` brachen `140829` S. 2 (`20.720` Tokens),
  `146079` S. 2 (`8.991` Tokens) und `162575` S. 1 (`6.133` Tokens) zwar nicht
  mehr ab (Gesamtergebnis `471/620` exakt, `87,90 %` Score), `140830` S. 2
  erreichte jedoch auch `24.576` Output-Tokens bei `0` Zeichen JSON (162,0 s).
  Zusätzlich sollte eine gezielte Dateiauswahl (z. B. `140830`) für API-Läufe
  ermöglicht werden.
- **Implementiert und aktiv konfiguriert:**
  - `software/api_firmen_pc/src/participant_api/config.py` &
    `software/api_firmen_pc/src/participant_api/models.py`: Optionales
    `APIConfig.reasoning_effort` (`none`/`minimal`/`low`/`medium`/`high`),
    automatischer einmaliger Fallback ohne `reasoning_effort` bei HTTP 400/422
    sowie Erfassung von `reasoning_effort` und
    `usage.completion_tokens_details.reasoning_tokens` in den Antwortmetadaten.
  - `software/api_firmen_pc/configs/api-bmw.yaml`, `api-ocr.yaml`, `api.yaml`:
    `max_new_tokens` auf `32768` erhöht; `reasoning_effort: low` in
    `api-bmw.yaml` und `api-ocr.yaml` gesetzt (`signature.max_new_tokens: 192`
    und lokale GPU-Konfigs unverändert).
  - `software/verarbeitung/src/participant_bench/document_sampling.py`,
    `pdf.py`, `cli.py`, `roster_benchmark/cli.py`,
    `roster_benchmark/runner.py` &
    `software/api_firmen_pc/scripts/run-private-api.ps1`: Gezielte
    PDF-Dateiauswahl über `make_file_sample` (Dateiname, Stamm oder Pfadende,
    kommagetrennt oder mehrfach über `--file` bzw. PowerShell `-Files`) sowie
    interaktive Abfrage `ask_selection` mit Anzeige der verfügbaren PDFs
    (akzeptiert Dateinamen/IDs, Zufallsanzahl oder Enter für alle) und
    Berichtshinweis ohne `Seed None`.
- **Geänderte Tests:** `software/api_firmen_pc/tests/test_api_startup.py`,
  `software/api_firmen_pc/tests/test_api_models.py`,
  `software/tests/test_document_sampling.py`.
- **Ausgeführte Prüfungen:**
  - `ruff check` auf `software/api_firmen_pc/{src,tests}` und allen
    geänderten Modulen/Tests unter `software/verarbeitung` und
    `software/tests`: fehlerfrei (`All checks passed!`).
  - API-Testsuite (`software/api_firmen_pc/tests`, Loopback/synthetisch):
    **59 bestanden (30,26 s)**.
  - `software/tests/test_document_sampling.py`: **23 bestanden (6,68 s)**.
- **Offen / nicht nachgewiesen:** Kontrollierter Live-Lauf auf `140830`
  gegen den echten GATE-Endpunkt mit `reasoning_effort: low` / `32768` Tokens
  (und ggf. erneuter Bundle-Export) steht aus.

### 09.12.2026 · GATE-Live-Nachweis (10 PDFs) und LLM-Auswertungsbericht (`md`/`json`)

- **Auftrag:** Zusammenfassung der neuen Analyseergebnisse vom 09.12.2026
  (`20261209T080957Z-bcb7ded5` und `20261209T082011Z-dbec464e`) als
  LLM-geeignete Markdown- und JSON-Datei erzeugen und ins Git-Repository hochladen.
- **Erzeugte Dateien (anonymisiert, ohne PII/Zugangsdaten):**
  - `software/docs/api-ergebnisse-20261209.json`: Programmatisch aus den
    Berichts- und Laufartefakten erzeugte Strukturzusammenfassung (`best_fit`,
    `original_roles`, `conservative`, Feld-/Kurs-/Seiten-/Tokenwerte,
    Fehleranalyse sowie Verlaufsvergleich vom 12.11. bis 09.12. inkl. lokalem
    GPU-8B-VLM).
  - `software/docs/api-ergebnisse-20261209.md`: Kompakte Markdown-Fassung mit
    Vergleichs- und Detailtabellen sowie methodischen Grenzen.
- **Anhand von Referenzdaten nachgewiesen (GATE-Live-Läufe `google/gemini-4-hydrogen`, `reasoning_effort: low`, `max_new_tokens: 32768`):**
  - Einzeltest `140830` (`20261209T080818Z-586b7c2a` $\to$ `20261209T080957Z-bcb7ded5`):
    `2/2` Seiten gültig, `67/80` exakt (`83,75 %`), `89,59 %` Soft-$F_1$, `93,4 s`.
  - Gesamtlauf 10 PDFs (`20261209T081429Z-b61d5468` $\to$ `20261209T082011Z-dbec464e`):
    `20/20` Seiten gültig (`0` Abbrüche), `498/620` exakt (`80,32 %`),
    `81,91 %` Exact-$F_1$, `90,40 %` Soft-$F_1$, `155/155` Teilnehmende
    zugeordnet (`74` voll exakt), `42.750` Output-Tokens (`26.432`
    `reasoning_tokens`), `331,0 s` Laufzeit. Strenge Originalrollen-Ansicht:
    `496/620` (`80,00 %`), `81,58 %` Exact-$F_1$, `90,11 %` Soft-$F_1$.
- **Ausgeführte Prüfungen:**
  - `json.loads` auf `software/docs/api-ergebnisse-20261209.json`: gültig.
  - Datenschutzprüfung über alle 423 alphabetischen Referenz-Tokens aus
    `reference_snapshot.json` sowie Pfad-/Schlüsselmuster auf beiden neuen
    Dokumentationsdateien: **0 Treffer**.
- **Offen:** Bundle-Re-Export über `export_company_bundle.py`, unabhängiger
  Auswahlpilot/Testlauf und reale Euro-Kostenabrechnung.
