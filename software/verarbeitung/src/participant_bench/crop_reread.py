"""Optional second-stage crop re-reading for uncertain or conflicting localized cells."""

import re
import time
import unicodedata
from difflib import SequenceMatcher

from PIL import Image
from pydantic import Field, ValidationError

from .field_signals import is_date_token, is_personnel_number_token, plausible_name
from .schema import TEXT_FIELDS, Box, StrictModel

CROP_REREAD_VERSION = "crop-reread-v1"
CROP_SYSTEM = (
    "Transcribe ONLY the single field visible inside this cropped table cell image. "
    "Read printed or handwritten text carefully character by character. "
    "Return JSON matching the schema with legible=true and the exact literal value, "
    "or legible=false and value=null if blank, cut off, or unreadable. "
    "Never guess or invent characters."
)
FIELD_PROMPTS = {
    "first_name": "Read the person's first/given name in this cropped cell.",
    "last_name": "Read the person's last/family name in this cropped cell.",
    "personnel_number": "Read the user/personnel ID (digits, optionally starting with Q) in this cropped cell.",
    "department": "Read the organization/department short code in this cropped cell.",
}


class CropRereadResponse(StrictModel):
    value: str | None = None
    legible: bool = False
    note: str | None = Field(default=None, max_length=160)


def _column_intervals(raw: dict) -> dict[str, list[float]]:
    for response in raw.get("responses", []):
        assignment = response.get("identity_column_assignment") or {}
        for key in ("mapping_provenance", "column_context"):
            intervals = (assignment.get(key) or {}).get("column_intervals")
            if isinstance(intervals, dict) and intervals:
                return intervals
    return {}


def _valid_box(raw_box) -> Box | None:
    if raw_box is None:
        return None
    try:
        if isinstance(raw_box, Box):
            return raw_box
        if isinstance(raw_box, (list, tuple)) and len(raw_box) == 4:
            return Box(x0=float(raw_box[0]), y0=float(raw_box[1]), x1=float(raw_box[2]), y1=float(raw_box[3]))
        if isinstance(raw_box, dict):
            return Box.model_validate(raw_box)
    except (TypeError, ValueError, ValidationError):
        return None
    return None


def _norm_tokens(text: str | None) -> set[str]:
    if not text:
        return set()
    nfkd = unicodedata.normalize("NFKD", str(text))
    folded = "".join(ch for ch in nfkd if not unicodedata.combining(ch)).casefold()
    return set(re.findall(r"[a-z0-9]{2,}", folded))


def _band_row_box(row_box: Box | None, intervals: dict[str, list[float]], field: str) -> Box | None:
    if row_box is None or field not in intervals:
        return None
    band = intervals[field]
    if isinstance(band, (list, tuple)) and len(band) == 2 and band[0] < band[1]:
        return _valid_box(dict(x0=float(band[0]), y0=row_box.y0, x1=float(band[1]), y1=row_box.y1))
    return None


def _token_match_score(person_tokens: set[str], row_tokens: set[str]) -> int:
    score = 0
    for pt in person_tokens:
        if pt in row_tokens:
            score += 1
        elif len(pt) >= 3 and any(len(rt) >= 3 and SequenceMatcher(None, pt, rt).ratio() >= 0.85 for rt in row_tokens):
            score += 1
    return score


def _row_boxes_from_structure(page_result, raw: dict | None) -> dict[int, tuple[Box | None, dict[str, Box]]]:
    structure = (raw or {}).get("structure") or {}
    rows = structure.get("row_evidence") or []
    indexed_rows = []
    for entry in rows:
        if not isinstance(entry, dict):
            continue
        boxes: list[Box] = []
        tokens: set[str] = set()
        for cell in entry.get("source_cells") or ():
            if not isinstance(cell, dict):
                continue
            tokens.update(_norm_tokens(cell.get("text")))
            tokens.update(_norm_tokens(cell.get("raw_text")))
            if (box := _valid_box(cell.get("bbox"))) is not None:
                boxes.append(box)
        field_boxes: dict[str, Box] = {}
        for fname, fval in (entry.get("fields") or {}).items():
            if not isinstance(fval, dict):
                continue
            tokens.update(_norm_tokens(fval.get("text")))
            if fname in TEXT_FIELDS and (box := _valid_box(fval.get("bbox"))) is not None:
                field_boxes[fname] = box
                boxes.append(box)
        row_box = (
            _valid_box(dict(
                x0=min(b.x0 for b in boxes),
                y0=min(b.y0 for b in boxes),
                x1=max(b.x1 for b in boxes),
                y1=max(b.y1 for b in boxes),
            ))
            if boxes
            else None
        )
        if (row_box is not None or field_boxes) and tokens:
            indexed_rows.append((row_box, field_boxes, tokens))
    if not indexed_rows and isinstance(structure, dict) and ("native" in structure or "tables" in structure):
        from .structure_assignment import prepare_rows

        prepared_rows, _, _ = prepare_rows(structure, "paddle_structure")
        for row in prepared_rows:
            if not isinstance(row, dict):
                continue
            boxes = []
            tokens = set()
            for cell in row.get("native_cells") or row.get("cells") or ():
                if not isinstance(cell, dict):
                    continue
                tokens.update(_norm_tokens(cell.get("text")))
                tokens.update(_norm_tokens(cell.get("raw_text")))
                if (box := _valid_box(cell.get("bbox"))) is not None:
                    boxes.append(box)
            row_box = _valid_box(row.get("bbox")) or (
                _valid_box(dict(
                    x0=min(b.x0 for b in boxes),
                    y0=min(b.y0 for b in boxes),
                    x1=max(b.x1 for b in boxes),
                    y1=max(b.y1 for b in boxes),
                ))
                if boxes
                else None
            )
            if row_box is not None and tokens:
                indexed_rows.append((row_box, {}, tokens))
    if not indexed_rows:
        return {}

    proposals: list[tuple[int, int, int, int]] = []
    for p_idx, person in enumerate(getattr(page_result, "participants", ()) or ()):
        if person.bbox is not None:
            continue
        p_tokens: set[str] = set()
        for fname in TEXT_FIELDS:
            p_tokens.update(_norm_tokens(getattr(person, fname).value))
        if not p_tokens:
            continue
        scored = sorted(
            ((_token_match_score(p_tokens, r_tokens), r_idx) for r_idx, (_, _, r_tokens) in enumerate(indexed_rows)),
            reverse=True,
        )
        best_score, best_idx = scored[0]
        second_score = scored[1][0] if len(scored) > 1 else 0
        if best_score >= 1 and best_score > second_score:
            proposals.append((best_score, best_score - second_score, p_idx, best_idx))

    proposals.sort(key=lambda item: (-item[0], -item[1], item[2]))
    assigned: dict[int, tuple[Box | None, dict[str, Box]]] = {}
    used_rows: set[int] = set()
    for _, _, p_idx, r_idx in proposals:
        if r_idx in used_rows:
            continue
        used_rows.add(r_idx)
        row_box, field_boxes, _ = indexed_rows[r_idx]
        assigned[p_idx] = (row_box, field_boxes)
    return assigned


def _ruled_row_boxes_for_page(page_result, image: Image.Image | None) -> dict[int, Box]:
    if image is None:
        return {}
    participants = getattr(page_result, "participants", ()) or ()
    if not participants:
        return {}
    from .column_context import ruled_row_boxes

    ruled = ruled_row_boxes(image)
    if len(ruled) == len(participants):
        offset = 0
    elif len(ruled) == len(participants) + 1:
        offset = 1
    else:
        return {}
    result: dict[int, Box] = {}
    for index in range(len(participants)):
        box = _valid_box(ruled[index + offset])
        if box is not None:
            result[index] = box
    return result


def select_crop_candidates(
    page_result,
    raw: dict | None = None,
    *,
    image: Image.Image | None = None,
) -> list[tuple[int, str, Box]]:
    """Select uncertain localized fields, prioritizing ID conflicts and format/handwriting issues."""
    intervals = _column_intervals(raw or {})
    structure_boxes: dict[int, tuple[Box | None, dict[str, Box]]] | None = None
    ruled_boxes: dict[int, Box] | None = None
    candidates: list[tuple[int, int, str, Box]] = []
    for index, person in enumerate(getattr(page_result, "participants", ()) or ()):
        has_conflict = any("Identische ID bei unterschiedlichen Personen" in note for note in person.review_notes)
        for field in TEXT_FIELDS:
            target = getattr(person, field)
            if target.state != "uncertain":
                continue
            box = target.bbox
            if box is None:
                box = _band_row_box(person.bbox, intervals, field)
            if box is None:
                if structure_boxes is None:
                    structure_boxes = _row_boxes_from_structure(page_result, raw)
                if index in structure_boxes:
                    row_box, field_boxes = structure_boxes[index]
                    box = field_boxes.get(field) or _band_row_box(row_box, intervals, field)
            if box is None and image is not None:
                if ruled_boxes is None:
                    ruled_boxes = _ruled_row_boxes_for_page(page_result, image)
                box = _band_row_box(ruled_boxes.get(index), intervals, field)
            if box is None:
                continue
            priority = 0 if (field == "personnel_number" and has_conflict) else 1 if target.value else 2
            candidates.append((priority, index, field, box))
    candidates.sort(key=lambda item: (item[0], item[1], TEXT_FIELDS.index(item[2])))
    return [(index, field, box) for _, index, field, box in candidates]


def _acceptable_reread(field: str, value: str) -> bool:
    if not value:
        return False
    if field == "personnel_number":
        return is_personnel_number_token(value)
    if field in ("first_name", "last_name"):
        return plausible_name(value)
    if field == "department":
        return not is_date_token(value) and len(value) <= 24
    return False


def reread_page_crops(
    page_result,
    image: Image.Image,
    raw: dict,
    model,
    *,
    padding: float = 0.008,
    upscale: float = 2.0,
    max_crops: int = 12,
) -> list[dict]:
    """Re-read localized uncertain cells at higher resolution without discarding raw history."""
    candidates = select_crop_candidates(page_result, raw, image=image)[:max_crops]
    records: list[dict] = []
    if not candidates:
        raw["crop_rereads"] = records
        return records

    width, height = image.size
    for output_index, field, box in candidates:
        person = page_result.participants[output_index]
        target = getattr(person, field)
        left = max(0, int((box.x0 - padding) * width))
        top = max(0, int((box.y0 - padding) * height))
        right = min(width, int((box.x1 + padding) * width))
        bottom = min(height, int((box.y1 + padding) * height))
        crop_w, crop_h = right - left, bottom - top
        entry = {
            "version": CROP_REREAD_VERSION,
            "output_index": output_index,
            "field": field,
            "crop_box": dict(x0=round(left / max(1, width), 4), y0=round(top / max(1, height), 4),
                             x1=round(right / max(1, width), 4), y1=round(bottom / max(1, height), 4)),
            "previous_value": target.value,
            "previous_state": target.state,
            "status": "skipped",
            "applied": False,
        }
        if crop_w < 8 or crop_h < 8:
            entry["reason"] = "crop_too_small"
            records.append(entry)
            continue

        started = time.perf_counter()
        crop = image.crop((left, top, right, bottom))
        scaled = None
        padded = None
        try:
            scale = min(upscale, 1024 / max(1, crop_w, crop_h)) if upscale > 1.0 else 1.0
            if scale > 1.05:
                scaled = crop.resize(
                    (max(1, round(crop_w * scale)), max(1, round(crop_h * scale))),
                    Image.Resampling.LANCZOS,
                )
            working = scaled or crop
            pad_w, pad_h = max(32, working.width), max(32, working.height)
            if (working.width, working.height) != (pad_w, pad_h):
                padded = Image.new("RGB", (pad_w, pad_h), "white")
                padded.paste(working, ((pad_w - working.width) // 2, (pad_h - working.height) // 2))
            model.calls += 1
            answer, metadata = model.generate(
                FIELD_PROMPTS[field],
                padded or working,
                max_new_tokens=64,
                response_type=CropRereadResponse,
                system_prompt=CROP_SYSTEM,
            )
            entry["raw_response"] = answer
            entry["metadata"] = metadata
            parsed = CropRereadResponse.model_validate_json(answer)
            cleaned = " ".join((parsed.value or "").split()).strip()
            entry["parsed_value"] = cleaned or None
            entry["legible"] = parsed.legible
            if parsed.legible and _acceptable_reread(field, cleaned):
                target.value = cleaned
                target.state = "uncertain"
                entry["status"] = "applied"
                entry["applied"] = True
                note = f"{field}: hochauflösenden Zellausschnitt erneut gelesen; manuell prüfen"
                if note not in person.review_notes:
                    person.review_notes.append(note)
            else:
                entry["status"] = "rejected_unacceptable_or_illegible"
        except Exception as exc:
            entry["status"] = "failed"
            entry["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            if padded is not None:
                padded.close()
            if scaled is not None:
                scaled.close()
            crop.close()
            entry["elapsed_seconds"] = time.perf_counter() - started
        records.append(entry)

    raw["crop_rereads"] = records
    return records
