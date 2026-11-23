"""Optional second-stage crop re-reading for uncertain or conflicting localized cells."""

import time

from PIL import Image
from pydantic import Field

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


def select_crop_candidates(page_result, raw: dict | None = None) -> list[tuple[int, str, Box]]:
    """Select uncertain localized fields, prioritizing ID conflicts and format/handwriting issues."""
    intervals = _column_intervals(raw or {})
    candidates: list[tuple[int, int, str, Box]] = []
    for index, person in enumerate(getattr(page_result, "participants", ()) or ()):
        has_conflict = any("Identische ID bei unterschiedlichen Personen" in note for note in person.review_notes)
        for field in TEXT_FIELDS:
            target = getattr(person, field)
            if target.state != "uncertain":
                continue
            box = target.bbox
            if box is None and person.bbox is not None and field in intervals:
                band = intervals[field]
                if isinstance(band, (list, tuple)) and len(band) == 2 and band[0] < band[1]:
                    box = Box(x0=float(band[0]), y0=person.bbox.y0, x1=float(band[1]), y1=person.bbox.y1)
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
    candidates = select_crop_candidates(page_result, raw)[:max_crops]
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
        try:
            scale = min(upscale, 1024 / max(1, crop_w, crop_h)) if upscale > 1.0 else 1.0
            if scale > 1.05:
                scaled = crop.resize(
                    (max(1, round(crop_w * scale)), max(1, round(crop_h * scale))),
                    Image.Resampling.LANCZOS,
                )
            model.calls += 1
            answer, metadata = model.generate(
                FIELD_PROMPTS[field],
                scaled or crop,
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
            if scaled is not None:
                scaled.close()
            crop.close()
            entry["elapsed_seconds"] = time.perf_counter() - started
        records.append(entry)

    raw["crop_rereads"] = records
    return records
