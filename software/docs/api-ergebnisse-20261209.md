# API-VLM-Ergebniszusammenfassung (09.12.2026)

Dokumentationsstand: **9. Dezember 2026**.  
Maschinenlesbare Begleitdatei: [api-ergebnisse-20261209.json](api-ergebnisse-20261209.json).

Diese Zusammenfassung dokumentiert den kontrollierten API-Benchmarklauf nach Einführung von `reasoning_effort: low`, `max_new_tokens: 32768`, `timeout_seconds: 300` sowie gezielter PDF-Einzelauswahl (`--file` / `-Files`). Sie enthält ausschließlich aggregierte Kennzahlen sowie Kurs-/Seitenmetadaten ohne personenbezogene Referenzdaten, Rohantworten oder Zugangsdaten.

---

## 1. Kurzfazit & Kernkennzahlen (10-PDF-Gesamtlauf)

- **Bewertungsbericht:** `20261209T082011Z-dbec464e` (Quelllauf: `20261209T081429Z-b61d5468`)
- **Modell & Endpunkt:** `google/gemini-4-hydrogen` über BMW GATE (OAuth2 Client Credentials + `x-apikey`, 1 Tokenanfrage für 20 Modellanfragen)
- **Konfiguration:** [api-bmw.yaml](../api_firmen_pc/configs/api-bmw.yaml) — `dpi: 220`, `max_pixels: 1048576`, `max_new_tokens: 32768`, `reasoning_effort: low`, `timeout_seconds: 300`, `auto_orient: false`, `reread_uncertain_crops: false`, `strip_numeric_q_prefix: true`, Promptversion `participant-json-v32-multipage-continuation-schema`
- **Integritätsprüfungen (`metric_checks.json`):** `reference_denominator_equal: true`, `field_counts_reconcile: true`, `reference_fields: 620`

| Perspektive / Metrik | Wert | Details |
|---|---:|---|
| **Technische Seitenquote** | **100,00 %** (`20/20`) | `0` fehlgeschlagene Seiten, `10/10` Dokumente erfolgreich |
| **Gesamtlaufzeit (Extraktion)** | **331,0 s** | Median pro Seite `16,6 s` (Spanne `7,9 s` – `20,9 s`), Wall-Time `342,3 s` |
| **Token-Verbrauch gesamt** | **92.865 In / 42.750 Out** | davon **26.432 `reasoning_tokens`** (`61,8 %` des Outputs), `48.929` JSON-Zeichen |
| **`best_fit` — Exakte Felder** | **498 / 620** (`80,32 %`) | `raw_exact: 390/620` (`62,90 %`), `70` falsch, `52` fehlend, `28` extra |
| **`best_fit` — Exact-F1 / Soft-F1** | **81,91 %** / **90,40 %** | `detected_similarity: 96,77 %` (`568` erkannte Felder), `field_coverage: 91,61 %` |
| **`best_fit` — Teilnehmende** | **155 / 155** zugeordnet | `0` fehlend, `7` extra (`162` vorhergesagt), `74/155` voll exakt (`47,74 %`), `1` Namensdreher |
| **`original_roles` (streng, ohne Dreher-Bonus)** | **496 / 620** (`80,00 %`) | Exact-F1 **81,58 %**, Soft-F1 **90,11 %**, `detected_similarity: 96,45 %`, `73/155` voll exakt (`47,10 %`), `110/155` identitätsexakt (`70,97 %`) |
| **`conservative` (ohne unsichere Zuordnungen)** | **89,75 %** Soft-F1 | `153/155` zugeordnet (`2` fehlend, `9` extra), `74/155` voll exakt |

---

## 2. Verlauf über die API-Läufe und Vergleich zum lokalen 8B-VLM

Durch `reasoning_effort: low` wurden die bisherigen Reasoning-Endlosschleifen auf Folgeseiten vollständig behoben: Gegenüber dem 24k-Lauf vom 08.12. ohne `reasoning_effort` sinken die Output-Tokens um **62,7 %** (`114.707 → 42.750`), die Laufzeit um **58,3 %** (`794,6 s → 331,0 s`) und die maximale Seitenzeit von **162,0 s auf 20,9 s**.

| Lauf / Stand | Bericht-ID | Seiten OK | Exact (`best_fit`) | Exact-F1 | Soft-F1 | Det. Sim. | Voll exakt | Output-Tokens (Reasoning) | Laufzeit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **API `gemini-4-argon` (12.11.)** | *(nur Run `20261112T083033Z-ef379ba3`)* | 20/20 | *(Orig.: 81,82 % F1)* | — | — | — | 53/155 *(Orig.)* | 19.670 | 332,0 s *(API)* |
| **Lokal `Qwen3-VL-8B` (23.11., RTX 4090)** | `20261123T154734Z-772c8bd3` | 20/20 | 450/620 (72,58 %) | 74,07 % | 86,85 % | 92,40 % | 66/155 | — | 3.339,7 s |
| **API `gemini-4-hydrogen` (07.12., 8k)** | `20261207T112658Z-4612b4f2` | 17/20 | 433/620 (69,84 %) | 77,11 % | 83,54 % | 97,12 % | 73/155 | 88.463 | 598,6 s |
| **API `gemini-4-hydrogen` (08.12., 8k, v32)** | `20261208T083807Z-d23c3a9d` | 16/20 | 404/620 (65,16 %) | 74,40 % | 79,95 % | 97,34 % | 71/155 | 87.893 | 604,4 s |
| **API `gemini-4-hydrogen` (08.12., 24k, v32)** | `20261208T123311Z-9f9b397f` | 19/20 | 471/620 (75,97 %) | 80,51 % | 87,90 % | 97,02 % | 73/155 | 114.707 | 794,6 s |
| **API `gemini-4-hydrogen` (09.12., 32k, `low`)** | **`20261209T082011Z-dbec464e`** | **20/20** | **498/620 (80,32 %)** | **81,91 %** | **90,40 %** | **96,77 %** | **74/155** | **42.750 (26.432)** | **331,0 s** |

*Hinweis:* Gegenüber dem lokalen GPU-8B-VLM (`Qwen3-VL-8B-Instruct`) erreicht das aktuelle API-VLM **+48 exakte Felder**, **+7,84 Prozentpunkte Exact-F1** und **+3,55 Prozentpunkte Soft-F1** bei rund zehnfach kürzerer Laufzeit.

---

## 3. Ergebnisse nach Feldtyp (`20261209T082011Z-dbec464e`, `best_fit`)

| Feld | Referenz | Vorhergesagt | Exakt (`raw_exact`) | Falsch | Fehlend | Extra | Exact-Recall | Exact-F1 | Det. Sim. | Soft-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`first_name`** | 155 | 162 | **154** (153) | 1 | 0 | 7 | 99,35 % | 97,16 % | 99,72 % | 97,52 % |
| **`last_name`** | 155 | 162 | **143** (142) | 12 | 0 | 7 | 92,26 % | 90,22 % | 98,05 % | 95,88 % |
| **`user_id`** | 155 | 126 | **113** (7) | 6 | **36** | 7 | 72,90 % | 80,43 % | 98,67 % | 83,57 % |
| **`short_code` (Org)** | 155 | 146 | **88** (88) | **51** | 16 | 7 | 56,77 % | 58,47 % | 90,41 % | 83,50 % |

- Bei `user_id` erklärt sich der Unterschied zwischen `exact = 113` und `raw_exact = 7` durch die konfigurierte Normalisierung (führende Nullen und numerisches `Q`-Präfix, `ignore_leading_user_id_zeros: true`, `strip_numeric_q_prefix: true`).
- `first_name` (`99,35 %` Recall) und `last_name` (`92,26 %` Recall, `98,05 %` Ähnlichkeit) werden fast lückenlos erfasst; die Qualitätsverluste konzentrieren sich auf fehlende `user_id`s und unscharfe `short_code`-Kürzel.

---

## 4. Ergebnisse nach Schulungsliste & Seitenmetriken

### 4.1 Kursübersicht (`courses.csv`, `best_fit`)

| `class_id` | Ref. Pers. | Pred. Pers. | Fehlend | Extra | Voll exakt | Exakte Felder | Falsch | Fehlend | Exact % | Exact-F1 | Soft-F1 | Det. Sim. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`140829`** | 18 | 18 | 0 | 0 | 4 | 52 / 72 | 11 | 9 | 72,22 % | 77,04 % | 90,35 % | 96,81 % |
| **`140830`** | 20 | 22 | 0 | 2 | 12 | 65 / 80 | 9 | 6 | 81,25 % | 80,25 % | 88,43 % | 97,94 % |
| **`143746`** | 9 | 11 | 0 | 2 | 6 | 32 / 36 | 4 | 0 | 88,89 % | 84,21 % | 89,70 % | 99,54 % |
| **`143754`** | 19 | 20 | 0 | 1 | 15 | 72 / 76 | 4 | 0 | 94,74 % | 93,51 % | 96,47 % | 99,35 % |
| **`143890`** | 16 | 16 | 0 | 0 | 11 | 59 / 64 | 5 | 0 | 92,19 % | 92,19 % | 97,29 % | 97,29 % |
| **`144217`** | 11 | 12 | 0 | 1 | 5 | 37 / 44 | 5 | 2 | 84,09 % | 82,22 % | 91,06 % | 97,46 % |
| **`145794`** | 16 | 16 | 0 | 0 | 8 | 56 / 64 | 8 | 0 | 87,50 % | 87,50 % | 96,09 % | 96,09 % |
| **`146074`** | 12 | 13 | 0 | 1 | 5 | 41 / 48 | 7 | 0 | 85,42 % | 83,67 % | 92,69 % | 96,55 % |
| **`146079`** | 18 | 18 | 0 | 0 | 8 | 57 / 72 | 12 | 3 | 79,17 % | 79,17 % | 93,76 % | 95,88 % |
| **`162575`** | 16 | 16 | 0 | 0 | **0** | **27 / 64** | 5 | **32** | **42,19 %** | **56,25 %** | **64,90 %** | 95,97 % |

### 4.2 Einzeldatei-Verifikation `140830` (`20261209T080957Z-bcb7ded5`)

Vor dem Gesamtlauf wurde `140830.pdf` gezielt über `--file 140830` geprüft (`document_sample.mode: explicit`, `count: 1`, `available_documents: 10`):
- **Seiten:** `2/2` gültig (Seite 1: `9` Zeilen, `3.178` Out / `2.050` Reasoning, `73,0 s`; Seite 2: `13` Zeilen, `2.669` Out / `1.574` Reasoning, `18,5 s`)
- **Qualität (`best_fit`):** `67/80` exakte Felder (`83,75 %`), `82,72 %` Exact-F1, `89,59 %` Soft-F1, `98,07 %` Detected Similarity, `20/20` zugeordnet (`2` extra), `12/20` voll exakt (`1` Namensdreher).
- Im anschließenden 10-PDF-Gesamtlauf schnitt `140830` ähnlich ab (`65/80` exakt, `88,43 %` Soft-F1, Seite 2 in `20,6 s` mit `2.714` Out / `1.400` Reasoning-Tokens).

### 4.3 Alle 20 Seiten im Gesamtlauf (`20261209T081429Z-b61d5468`)

| PDF | S. 1 Status (Zeilen / Out / Reason. / Zeit) | S. 2 Status (Zeilen / Out / Reason. / Zeit) |
|---|---|---|
| `140829.pdf` | `success` (9 / 2.553 / 1.566 / 20,7 s) | `partial` (9 / 1.991 / 1.256 / 14,9 s) |
| `140830.pdf` | `success` (9 / 2.475 / 1.520 / 18,7 s) | `partial` (13 / 2.714 / 1.400 / 20,6 s) |
| `143746.pdf` | `success` (9 / 2.374 / 1.409 / 17,5 s) | `partial` (2 / 900 / 684 / 7,9 s) |
| `143754.pdf` | `success` (9 / 2.434 / 1.483 / 17,7 s) | `partial` (11 / 2.171 / 1.174 / 15,9 s) |
| `143890.pdf` | `success` (9 / 2.335 / 1.379 / 16,0 s) | `success` (7 / 1.809 / 1.123 / 14,1 s) |
| `144217.pdf` | `success` (8 / 2.185 / 1.323 / 15,9 s) | `partial` (4 / 1.515 / 1.135 / 11,3 s) |
| `145794.pdf` | `success` (9 / 2.111 / 1.107 / 16,4 s) | `success` (7 / 2.265 / 1.519 / 16,6 s) |
| `146074.pdf` | `success` (8 / 2.303 / 1.433 / 16,7 s) | `partial` (5 / 1.437 / 956 / 11,3 s) |
| `146079.pdf` | `partial` (8 / 2.466 / 1.448 / 20,9 s) | `partial` (10 / 2.393 / 1.550 / 17,7 s) |
| `162575.pdf` | `partial` (10 / 2.579 / 1.830 / 18,9 s) | `partial` (6 / 1.740 / 1.137 / 13,1 s) |

---

## 5. Fehleranalyse & Hauptfehlerquellen (`error_analysis`)

Über `648` bewertete Feldzeilen (`620` Referenzfelder + `28` Extra-Felder) ergeben sich im strengen Audit (`original_roles`): **`496` korrekt**, **`72` falsch**, **`52` fehlend**, **`28` extra**.

1. **Spaltenzuordnung auf `162575` (`32` von `52` fehlenden Feldern):**  
   In `162575` fehlen nachweislich (`cause: field_assignment / column_mapping`) **16× `user_id`** und **16× `short_code`** (`0/16` vollständig korrekte Teilnehmende, obwohl `first_name` und `last_name` größtenteils getroffen werden). Damit erklärt eine einzige PDF **61,5 % aller fehlenden Felder** des gesamten Laufs.
2. **`short_code` / Organisation (`51` falsche Felder):**  
   Trotz hoher Zeichenähnlichkeit (`detected_similarity = 90,41 %`) verfehlen `51` erkannte Organisationskürzel die exakte Gleichheit (z. B. Trennzeichen-, Kürzel- oder Handschriftlesefehler).
3. **Weitere fehlende `user_id`s (`20` fehlende Felder außerhalb `162575`):**  
   Insbesondere `140829` (`9` fehlend), `140830` (`6` fehlend), `146079` (`3` fehlend) und `144217` (`2` fehlend).
4. **Zusätzliche Teilnehmende (`7` Extra-Personen = `28` Extra-Felder):**  
   Verteilt auf `140830` (`2`), `143746` (`2`), `143754` (`1`), `144217` (`1`), `146074` (`1`).
5. **Namensvertauschung (`1` Fall):**  
   Genau eine belegte Vor-/Nachnamensvertauschung (`name_role_assignment`, `2` Felder in `original_roles`) auf `140830`.

---

## 6. Methodische Grenzen (für LLM- und Textübernahme beachten)

- **Entwicklungsstichprobe:** Alle Messwerte stammen von den 10 bekannten Entwicklungslisten (`155` Personen, `620` Felder); ein ungesehener Auswahlpilot bzw. finales Testset steht aus.
- **Keine Handschrift-/Maschinenschrift-Stratifizierung im API-Snapshot:** In `scientific/schriftart.csv` fallen alle 10 Listen unter `unclassified`.
- **Keine echten Euro-Kosten:** Es liegen Tokenzahlen (`92.865` Input, `42.750` Output inkl. `26.432` Reasoning) vor, jedoch keine abgerechneten Euro-Beträge.
- **Abhängigkeit vom Remote-Modellstand:** Alle Werte gelten für `google/gemini-4-hydrogen` über GATE am `09.12.2026`.
