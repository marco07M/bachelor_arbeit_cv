"""Operational document exports built only from the current method's extraction evidence."""

import html
import os
import re
import time
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

import pymupdf

from .field_signals import field_format_issues, plausible_name
from .io import digest, read_json, write_json
from .ocr_layout import line_groups, readable_text
from .schema import TEXT_FIELDS

UNKNOWN = "Nicht erkannt"
TITLE = r"Schulungstitel|Schulungsthema|Seminartitel|Schulungsbezeichnung|Kursbezeichnung|Kursname|Thema der Schulung|Thema|Titel|Course title|Training title"
DATE = r"Schulungsdatum|Seminardatum|Kursdatum|Veranstaltungsdatum|Training date|Course date|Dauer|Datum"
LIST_HEADING = r"Anwesenheitsliste|Teilnehmerliste|Attendance list"
DATE_VALUE = re.compile(r"(?:\d{1,2}[./]\d{1,2}[./]\d{4}|\d{4}-\d{2}-\d{2})")
TABLE = re.compile(r"^(?:Nr\.?|Benutzer(?:name)?|Vorname|Nachname|User ID|Personalnummer|Unterschrift)\b", re.I)
OTHER_LABEL = re.compile(r"^(?:Standort|Kontaktname|Kurseinheit-ID|Kursleiter|Element|Teilnehmer|Ort|Datum|Dauer)\b", re.I)


def _candidates(text):
    lines = [" ".join(line.split()).strip(" |") for line in text.splitlines() if line.strip()]
    for index, line in enumerate(lines):
        if TABLE.match(line):
            break  # Dates in the participant table can be birthdays or signature dates.
        following = lines[index + 1] if index + 1 < len(lines) else ""
        match = re.fullmatch(rf"({TITLE}|{DATE})(?:(?:\s*:\s*|\s+)(.*))?", line, re.I)
        if match:
            label, value = match[1], match[2] or following
            if re.fullmatch(DATE, label, re.I):
                dates = DATE_VALUE.findall(value)
                if len(dates) == 1 and value.startswith(dates[0]) and re.fullmatch(
                    r"(?:\s*\(?\d{1,2}:\d{2}(?:\s*[-–]\s*\d{1,2}:\d{2})?\s*(?:Uhr)?\)?)?", value[len(dates[0]):]
                ):
                    parts = [int(x) for x in re.split(r"[./-]", dates[0])]
                    try:
                        parsed = date(*parts) if "-" in dates[0] else date(*reversed(parts))
                    except ValueError:
                        continue
                    yield "date", parsed.strftime("%d.%m.%Y")
                continue
        elif heading := re.fullmatch(rf"(?:{LIST_HEADING})(?:(?:\s*[:–-]\s*|\s+)(.*))?", line, re.I):
            value = heading[1] or following
        else:
            continue
        if (3 <= len(value) <= 200 and sum(c.isalpha() for c in value) >= 3
                and not (TABLE.match(value) or OTHER_LABEL.match(value) or re.match(rf"(?:{TITLE}|{DATE})\b", value, re.I))):
            yield "title", value


def _ocr_header_text(ocr):
    """Keep distinct horizontal blocks on separate lines, including a label beside its value."""
    groups = line_groups(ocr)
    if not groups:
        return readable_text(ocr)
    width, height = ocr.get("size") or (1, 1)
    lines = []
    for indices in groups:
        block, previous = [], None
        for i in indices:
            word = ocr["words"][i]
            box = word["bbox"]
            if previous and (box["x0"] - previous["x1"]) * width > 2.5 * (box["y1"] - box["y0"]) * height:
                lines.append(" ".join(block))
                block = []
            block.append(word["text"])
            previous = box
        lines.append(" ".join(block))
    return "\n".join(lines)


def training_metadata(pages, raw_by_page):
    candidates = {"title": {}, "date": {}}
    for page in pages:
        raw = raw_by_page.get(page.page_id, {})
        structure = raw.get("structure") or {}
        native = structure.get("native", {}).get("overall_ocr_res", {})
        sources = [("VLM-Kopf", r.get("training_header")) for r in raw.get("responses", [])]
        sources.extend([("OCR", _ocr_header_text(raw["ocr"]) if raw.get("ocr") else None),
                        ("Tabellen-OCR", "\n".join(native.get("rec_texts", [])) or structure.get("plain_text"))])
        if page.page_text and (not raw.get("ocr") or page.method_id in ("vlm", "ocr_vlm")):
            sources.append(("Seitentext", page.page_text))
        for source, text in sources:
            for key, value in _candidates(text or ""):
                group = candidates[key].setdefault(value.casefold(), dict(value=value, evidence=[]))
                evidence = dict(page=page.page_number, source=source)
                if evidence not in group["evidence"]:
                    group["evidence"].append(evidence)
    return {key: dict(value=next(iter(groups.values()))["value"] if len(groups) == 1 else None,
                      status="read" if len(groups) == 1 else "conflict" if groups else "missing",
                      candidates=list(groups.values())) for key, groups in candidates.items()}


def document_data(method, name, pages, raw_by_page):
    rows = []
    same_names = defaultdict(list)
    for page in pages:
        for index, person in enumerate(page.participants, 1):
            fields = {f: getattr(person, f).model_dump(include={"value", "state"}) for f in TEXT_FIELDS}
            number = fields["personnel_number"]
            original = number["value"]
            if original and re.fullmatch(r"Q[0-9]+", original.strip()):
                number.update(value=original.strip()[1:], original_value=original)
            notes = person.review_notes
            duplicate = any("Doppeleintrag" in n or "Identische ID" in n for n in notes)
            review = (duplicate or bool(field_format_issues(person)) or any(
                f["state"] != "read" for f in fields.values()) or person.signature_present is None
                or any("prüf" in n.casefold() and "manuell" in n.casefold() for n in notes))
            row = dict(number=len(rows) + 1, source_page=page.page_number, source_row=index,
                       **fields, signature_present=person.signature_present, duplicate=duplicate,
                       review_required=review, review_notes=list(notes))
            rows.append(row)
            names = tuple((fields[k]["value"] or "").strip().casefold() for k in ("first_name", "last_name"))
            dept = (fields["department"]["value"] or "").strip().casefold()
            if dept and all(plausible_name(n) for n in names):
                same_names[(*names, dept)].append(row)
    for matches in same_names.values():
        if len(matches) > 1:
            for row in matches:
                number = row["personnel_number"]["value"]
                if any(peer is not row and (not number or not peer["personnel_number"]["value"]
                       or number == peer["personnel_number"]["value"]) for peer in matches):
                    row.update(duplicate=True, review_required=True)
    return dict(document_id=pages[0].document_id, document=name, method=method,
                metadata=training_metadata(pages, raw_by_page), participant_count=len(rows), participants=rows,
                incomplete_pages=[p.page_number for p in pages if p.error or p.status in ("failed", "unavailable")
                                  or p.parse_status != "valid"])


def _lines(value, font, width, size):
    lines, line = [], ""
    for word in str(value).split():
        combined = (line + " " + word).strip()
        if font.text_length(combined, fontsize=size) <= width:
            line = combined
            continue
        if line:
            lines.append(line)
        line = ""
        for char in word:
            if line and font.text_length(line + char, fontsize=size) > width:
                lines.append(line)
                line = ""
            line += char
    return [*lines, line]


def write_pdf(path, data):
    regular, bold = pymupdf.Font("helv"), pymupdf.Font("hebo")
    navy, teal = (.10, .20, .27), (.10, .36, .40)
    edges = [36, 67, 179, 291, 371, 463, 559]
    with pymupdf.open() as pdf:
        def line_text(x, y, text, size=10, font=regular, color=navy):
            writer = pymupdf.TextWriter(page.rect)
            writer.append((x, y), text, font=font, fontsize=size)
            writer.write_text(page, color=color)

        def start_page():
            nonlocal page
            page = pdf.new_page(width=595, height=842)
            page.draw_line((36, 40), (559, 40), color=teal, width=2)
            line_text(36, 68, "Teilnehmerübersicht", 19, bold)
            y = 89
            for label, value in [("Dokument", data["document"]), ("Verfahren", data["method"])]:
                for part in _lines(f"{label} · {value}", regular, 523, 10):
                    line_text(36, y, part)
                    y += 14
            if len(pdf) == 1:
                for key, label in [("title", "Schulung"), ("date", "Schulungsdatum")]:
                    info = data["metadata"][key]
                    value = info["value"] or UNKNOWN
                    if info["status"] == "conflict":
                        value += " (widersprüchliche Angaben)"
                    for part in _lines(f"{label} · {value}", bold, 523, 11):
                        line_text(36, y + 4, part, 11, bold)
                        y += 15
                line_text(36, y + 7, f"Erkannte Teilnehmerzeilen · {data['participant_count']}")
                y += 26
                if data["incomplete_pages"]:
                    line_text(36, y, "Extraktion unvollständig. Betroffene Quellseiten siehe Ergebnis-JSON.", color=teal)
                    y += 16
            y += 6
            page.draw_rect((36, y, 559, y + 23), color=None, fill=navy)
            for x, label in zip(edges, ("Nr.", "Vorname", "Nachname", "User ID", "Organisation", "Unterschrift")):
                line_text(x + 4, y + 15, label, 9.5, bold, (1, 1, 1))
            line_text(36, 814, f"Ergebnis der Extraktion  ·  Seite {len(pdf)}", 9, color=teal)
            return y + 23

        page = None
        y = start_page()
        for row in data["participants"]:
            signature = {True: "Vorhanden", False: "Nicht vorhanden", None: "Unklar"}[row["signature_present"]]
            values = [str(row["number"])]
            for field in TEXT_FIELDS:
                item = row[field]
                value = item["value"] or UNKNOWN
                if item["value"] and item["state"] != "read":
                    value += " (?)"
                values.append(value)
            values.append(signature)
            lines = [_lines(v, regular, right - left - 8, 10)
                     for v, left, right in zip(values, edges, edges[1:])]
            count = max(map(len, lines))
            flag = "Mögliches Duplikat · manuell prüfen" if row["duplicate"] else "Manuell prüfen" if row["review_required"] else ""
            if y + 10 + 13 * count + bool(flag) * 13 > 790:
                y = start_page()
            for i in range(count):
                if y + 21 > 790:
                    y = start_page()
                for x, cell in zip(edges, lines):
                    if i < len(cell):
                        line_text(x + 4, y + 15, cell[i])
                y += 13
            if flag:
                if y + 21 > 790:
                    y = start_page()
                line_text(71, y + 15, f"{flag} · Quellseite {row['source_page']}", 8.5, color=teal)
                y += 13
            y += 10
            page.draw_line((36, y), (559, y), color=(.78, .82, .83), width=.55)
        if not data["participants"]:
            line_text(40, y + 20, "Keine Teilnehmerzeilen extrahiert.")
        pdf.subset_fonts()
        path.write_bytes(pdf.tobytes(garbage=4, deflate=True))


def export_documents(output, method, pages, manifest_pages, raw_records):
    started = time.perf_counter()
    folder = output / method / "ergebnis_pdf"
    folder.mkdir(parents=True, exist_ok=True)
    names = {p["document_id"]: Path(p["source_path"]).name for p in manifest_pages}
    raw = {r["page_id"]: r for r in raw_records if r.get("page_id")}
    documents = defaultdict(list)
    for page in pages:
        documents[page.document_id].append(page)
    index = []
    for doc_id, group in documents.items():
        name = names.get(doc_id, doc_id)
        data = document_data(method, name, sorted(group, key=lambda p: p.page_number), raw)
        slug = re.sub(r"[^\w-]+", "-", Path(name).stem).strip("-")[:48] or "Dokument"
        stem = f"{slug}_{digest(doc_id)[:16]}_{method}"
        pdf = folder / (stem + ".pdf")
        # Publish only complete PDFs; a retry uses the same document key.
        temporary = folder / f".write-{uuid4().hex}.tmp"
        try:
            write_pdf(temporary, data)
            temporary.replace(pdf)
        finally:
            temporary.unlink(missing_ok=True)
        write_json(pdf.with_suffix(".json"), data)
        index.append(dict(document=name, document_id=doc_id, pdf=pdf.name, json=stem + ".json",
                          metadata_status={k: v["status"] for k, v in data["metadata"].items()}))
    write_json(folder / "index.json", index)
    return dict(documents=len(index), seconds=time.perf_counter() - started)


def download_section(output, sources, document_ids=None):
    items = []
    for label, (source, method) in sources.items():
        folder = Path(source) / method / "ergebnis_pdf"
        if not (folder / "index.json").is_file():
            continue
        for item in read_json(folder / "index.json"):
            if document_ids is not None and item["document_id"] not in document_ids:
                continue
            links = []
            for kind in ("pdf", "json"):
                target = folder / Path(item[kind]).name
                if not target.is_file():
                    continue
                try:
                    url = quote(Path(os.path.relpath(target, output)).as_posix())
                except ValueError:  # Source and report on different Windows volumes.
                    url = target.resolve().as_uri()
                links.append(f'<a download href="{html.escape(url, quote=True)}">{kind.upper()}</a>')
            status = item["metadata_status"]
            reasons = [f"{label_de} {'widersprüchlich' if status[key] == 'conflict' else 'nicht erkannt'}"
                       for key, label_de in (("title", "Schulungstitel"), ("date", "Schulungsdatum"))
                       if status[key] != "read"]
            items.append(f'<li>{html.escape(item["document"])} · {html.escape(label)} · {" · ".join(links)}'
                         + (" · " + ", ".join(reasons) if reasons else "") + "</li>")
    return ("<details open><summary><strong>Ergebnis-PDFs und Dokumentmetadaten</strong></summary><ul>"
            + "".join(items) + "</ul></details>") if items else ""
