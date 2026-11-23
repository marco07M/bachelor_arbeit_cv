"""Content and column-structure signals for flexible, layout-independent field assignment.

All checks inspect only current-page text values or schema-key echos. No external
roster, generative model or Ground Truth enters this module.
"""

import re
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher

from .identifiers import normalized_user_id
from .name_parts import classify_name_pair, classify_name_token, split_combined_name

SCHEMA_KEY_HEADERS = frozenset({
    "personnel_number",
    "first_name",
    "last_name",
    "department",
    "signature",
    "date",
    "row_ref",
})

_DATE_RE = re.compile(r"^(?:\d{1,2}[./]\d{1,2}[./]\d{2,4}|\d{4}-\d{1,2}-\d{1,2})$")
_ROW_NUM_RE = re.compile(r"^[1-9]\d?\.?$")
_ID_DIGITS_RE = re.compile(r"^[0-9]{4,16}$")
_ID_PREFIX_RE = re.compile(r"^Q[0-9]+$")
_ORG_SEP_RE = re.compile(
    r"^[A-Za-zÄÖÜäöüß]{1,4}(?:\s*[-/_.:]\s*|\s+)[A-Za-zÄÖÜäöüß0-9]{1,8}"
    r"(?:(?:\s*[-/_.:]\s*|\s+)[A-Za-zÄÖÜäöüß0-9]{1,6}){0,4}$"
)
_ORG_COMPACT_RE = re.compile(r"^[A-Za-z]{2,4}\d{2,5}[A-Za-z0-9]{0,3}$")


def _clean_text(text: str | None) -> str:
    return " ".join(unicodedata.normalize("NFC", str(text or "")).split()).strip()


def plausible_name(text):
    text = unicodedata.normalize("NFC", text).strip()
    return bool(text and text[0].isalpha() and
                all(c.isalpha() or unicodedata.category(c).startswith("M") or c in " -‐‑’'" for c in text))


def field_format_issues(person):
    issues = {}
    for field in ("first_name", "last_name"):
        value = getattr(person, field).value
        if value and not plausible_name(value):
            issues[field] = "Namensbestandteile oder Trennung prüfen" if "," in value else "Zeichen außerhalb des Namensformats"
        elif value and not getattr(person, "last_name" if field == "first_name" else "first_name").value and is_combined_name_value(value):
            issues[field] = "Mögliche kombinierte Namenszelle bei fehlendem Gegenfeld"
    value = person.personnel_number.value
    if value and not re.fullmatch(r"[0-9]+", normalized_user_id(value)):
        issues["personnel_number"] = "Keine Ziffernfolge mit optionalem Q-Präfix"
    value = person.department.value
    if value and not all(c.isalnum() or c in "-‐‑" for c in value.strip()):
        issues["department"] = "Zeichen außerhalb des Organisationsformats"
    return issues


IDENTITY_REVIEW = "Keine formatplausible Namensangabe oder numerische ID. Identität manuell prüfen."
USER_ID_DOUBLE_ENTRY_NOTE = (
    "Möglicher Doppeleintrag derselben Person im Dokument "
    "(identische ID und übereinstimmende Angaben, z. B. maschinenschriftlich und handschriftlich); "
    "manuell prüfen."
)
USER_ID_DEPT_MISMATCH_NOTE = (
    "Möglicher Doppeleintrag derselben Person im Dokument mit abweichender Organisation; "
    "Organisation manuell prüfen."
)
USER_ID_CONFLICT_NOTE = (
    "personnel_number: Identische ID bei unterschiedlichen Personen im Dokument erkannt "
    "(möglicher Wiederholungs- oder Zuordnungsfehler); Originalwert erhalten, manuell prüfen."
)


def _norm_name_token(text: str | None) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text or ""))
    folded = "".join(ch for ch in nfkd if not unicodedata.combining(ch)).casefold()
    return " ".join(folded.split()).strip(" \t\r\n.,;:\"'()[]{}")


def _norm_dept_token(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", _norm_name_token(text))


def _name_sim(left: str, right: str) -> float:
    return SequenceMatcher(None, left, right).ratio()


def same_person_names(person_a, person_b) -> bool:
    """Return True only when plausible name fields indicate the same person."""
    fa_raw = (person_a.first_name.value or "").strip()
    la_raw = (person_a.last_name.value or "").strip()
    fb_raw = (person_b.first_name.value or "").strip()
    lb_raw = (person_b.last_name.value or "").strip()
    fa = _norm_name_token(fa_raw) if fa_raw and plausible_name(fa_raw) else ""
    la = _norm_name_token(la_raw) if la_raw and plausible_name(la_raw) else ""
    fb = _norm_name_token(fb_raw) if fb_raw and plausible_name(fb_raw) else ""
    lb = _norm_name_token(lb_raw) if lb_raw and plausible_name(lb_raw) else ""
    parts_a = [p for p in (fa, la) if p]
    parts_b = [p for p in (fb, lb) if p]
    if not parts_a or not parts_b:
        return False
    if fa and la and fb and lb:
        direct = _name_sim(fa, fb) >= 0.80 and _name_sim(la, lb) >= 0.80
        swapped = _name_sim(fa, lb) >= 0.80 and _name_sim(la, fb) >= 0.80
        return direct or swapped
    if len(parts_a) == 1 and len(parts_b) == 1:
        return _name_sim(parts_a[0], parts_b[0]) >= 0.85
    single = parts_a[0] if len(parts_a) == 1 else parts_b[0]
    other_parts = parts_b if len(parts_a) == 1 else parts_a
    return any(_name_sim(single, part) >= 0.85 for part in other_parts)


def _same_or_missing_dept(person_a, person_b) -> bool:
    da = _norm_dept_token(person_a.department.value)
    db = _norm_dept_token(person_b.department.value)
    return not da or not db or da == db


def flag_document_user_id_duplicates(pages, *, raw_by_page_id: dict[str, dict] | None = None) -> dict[str, list[dict]]:
    """Review repeated numeric user IDs within each document without mutating raw values.

    - Same ID + matching person names (+ compatible/missing dept): plausible double entry
      (e.g. printed + handwritten row of the same attendee); keeps personnel_number.state intact.
    - Same ID + matching person names + differing non-empty depts: keeps personnel_number.state,
      marks differing non-empty department fields as uncertain.
    - Same ID + differing person names: marks personnel_number as uncertain and keeps literal value.
    """
    groups: dict[tuple[str, str], list[tuple[object, int, object]]] = defaultdict(list)
    for page in pages:
        for index, person in enumerate(getattr(page, "participants", ()) or ()):
            norm_id = normalized_user_id(person.personnel_number.value)
            if norm_id.isascii() and norm_id.isdigit() and len(norm_id) >= 4:
                groups[page.document_id, norm_id].append((page, index, person))

    reviews_by_page: dict[str, list[dict]] = defaultdict(list)
    for (_doc_id, norm_id), entries in sorted(groups.items()):
        if len(entries) < 2:
            continue
        has_name_conflict = any(
            not same_person_names(entries[i][2], entries[j][2])
            for i in range(len(entries))
            for j in range(i + 1, len(entries))
        )
        has_dept_mismatch = (not has_name_conflict) and any(
            not _same_or_missing_dept(entries[i][2], entries[j][2])
            for i in range(len(entries))
            for j in range(i + 1, len(entries))
        )
        for idx_a, (page, output_index, person) in enumerate(entries):
            peers = [
                dict(page_number=other_page.page_number, output_index=other_idx)
                for idx_b, (other_page, other_idx, _) in enumerate(entries)
                if idx_b != idx_a
            ]
            if has_name_conflict:
                kind = "conflicting_duplicate_user_id"
                person.personnel_number.state = "uncertain"
                if USER_ID_CONFLICT_NOTE not in person.review_notes:
                    person.review_notes.append(USER_ID_CONFLICT_NOTE)
                if page.status == "success":
                    page.status = "partial"
            elif has_dept_mismatch:
                kind = "same_person_department_mismatch"
                if USER_ID_DEPT_MISMATCH_NOTE not in person.review_notes:
                    person.review_notes.append(USER_ID_DEPT_MISMATCH_NOTE)
                if person.department.value:
                    person.department.state = "uncertain"
                    if page.status == "success":
                        page.status = "partial"
            else:
                kind = "same_person_double_entry"
                if USER_ID_DOUBLE_ENTRY_NOTE not in person.review_notes:
                    person.review_notes.append(USER_ID_DOUBLE_ENTRY_NOTE)
            reviews_by_page[page.page_id].append(
                dict(
                    kind=kind,
                    normalized_user_id=norm_id,
                    output_index=output_index,
                    peers=peers,
                )
            )

    if raw_by_page_id is not None:
        for page in pages:
            raw = raw_by_page_id.get(page.page_id)
            if isinstance(raw, dict):
                page_reviews = reviews_by_page.get(page.page_id, [])
                if page_reviews:
                    raw["document_user_id_review"] = page_reviews
                else:
                    raw.pop("document_user_id_review", None)
    return dict(reviews_by_page)


def flag_field_formats(page):
    """Preserve every literal value and its box, including noisy supported rows."""
    for person in page.participants:
        issues = field_format_issues(person)
        identity = ("first_name", "last_name", "personnel_number")
        if issues and not any(getattr(person, f).value and f not in issues for f in identity):
            if IDENTITY_REVIEW not in person.review_notes:
                person.review_notes.append(IDENTITY_REVIEW)
        for field, reason in issues.items():
            getattr(person, field).state = "uncertain"
            note = f"{field}: {reason}. Manuelle Prüfung erforderlich."
            if note not in person.review_notes:
                person.review_notes.append(note)
            if page.status == "success":
                page.status = "partial"


def is_date_token(text: str | None) -> bool:
    s = _clean_text(text).strip(".,;:|_")
    if not _DATE_RE.fullmatch(s):
        return False
    parts = [int(p) for p in re.split(r"[./-]", s)]
    if "-" in s and len(s.split("-")[0]) == 4:
        return 1 <= parts[1] <= 12 and 1 <= parts[2] <= 31
    return 1 <= parts[0] <= 31 and 1 <= parts[1] <= 12


def is_row_number_token(text: str | None) -> bool:
    s = _clean_text(text)
    return bool(s and _ROW_NUM_RE.fullmatch(s))


def is_personnel_number_token(text: str | None) -> bool:
    s = _clean_text(text)
    if not s or is_date_token(s):
        return False
    return bool(_ID_DIGITS_RE.fullmatch(s) or _ID_PREFIX_RE.fullmatch(s))


def is_department_code_token(text: str | None) -> bool:
    raw = _clean_text(text)
    if not raw:
        return False
    s = raw.strip(" \t\r\n.,;:_—–-°")
    if not s or len(s) > 18 or is_date_token(s) or is_personnel_number_token(s):
        return False
    if _ORG_COMPACT_RE.fullmatch(s):
        return True
    if _ORG_SEP_RE.fullmatch(s):
        if any(c.isdigit() for c in s):
            return True
        parts = [p for p in re.split(r"[-/]", s) if p]
        if len(parts) >= 3 and all(len(p) <= 3 and p.isupper() and p.isalpha() for p in parts):
            return True
    return False


def looks_like_org_not_id(text: str | None) -> bool:
    return is_department_code_token(text) and not is_personnel_number_token(text) and not is_date_token(text)


def looks_like_name_not_org(text: str | None) -> bool:
    from .column_headers import field_roles

    s = _clean_text(text)
    if not s or not any(c.isalpha() for c in s) or any(c.isdigit() for c in s):
        return False
    if is_date_token(s) or is_department_code_token(s) or field_roles(s):
        return False
    alpha_only = re.sub(r"[^A-Za-zÄÖÜäöüß]", "", s)
    if not alpha_only:
        return False
    token_cls = classify_name_token(s.rstrip(","))
    if token_cls in ("given", "family"):
        return True
    if len(alpha_only) <= 3 and s.isupper():
        return False
    if len(alpha_only) >= 3 and any(c.islower() for c in s):
        return True
    return False


def looks_like_schema_echo_headers(headers: list[str | None] | tuple[str | None, ...]) -> bool:
    """Detect when a VLM echoed internal JSON schema field keys as printed column headers."""
    values = [h.strip() for h in (headers or ()) if isinstance(h, str) and h.strip()]
    if len(values) < 2:
        return False
    key_matches = sum(1 for v in values if v in SCHEMA_KEY_HEADERS)
    return key_matches >= 2 and any("_" in v and v in SCHEMA_KEY_HEADERS for v in values)


def is_combined_name_value(text: str | None) -> bool:
    s = _clean_text(text)
    if not s or any(c.isdigit() for c in s) or is_department_code_token(s) or is_date_token(s):
        return False
    if "," in s:
        return bool(split_combined_name(s, default_order="family_given"))
    words = s.split()
    if len(words) == 2 and all(any(c.isalpha() for c in w) for w in words):
        return classify_name_pair(words[0], words[1]) is not None
    return False


def is_single_name_value(text: str | None) -> bool:
    s = _clean_text(text).rstrip(",").strip()
    if not s or any(c.isdigit() for c in s) or is_department_code_token(s) or is_date_token(s):
        return False
    if "," in s or len(s.split()) > 2:
        return False
    alpha_only = re.sub(r"[^A-Za-zÄÖÜäöüß]", "", s)
    if len(alpha_only) < 2:
        return False
    if classify_name_token(s) in ("given", "family"):
        return True
    if len(alpha_only) <= 4 and s.isupper():
        return False
    return any(c.islower() for c in s) and len(alpha_only) >= 3


def score_column_cells(values: list[str]) -> dict[str, float]:
    """Compute transparent cell-signal counts and ratios for one physical table column."""
    cleaned = [_clean_text(v) for v in values]
    non_empty = [v for v in cleaned if v]
    n = len(non_empty)
    counts = {
        "total": float(len(cleaned)),
        "non_empty": float(n),
        "row_ref": float(sum(1 for v in non_empty if is_row_number_token(v))),
        "date": float(sum(1 for v in non_empty if is_date_token(v))),
        "personnel_number": float(sum(1 for v in non_empty if is_personnel_number_token(v))),
        "department": float(sum(1 for v in non_empty if is_department_code_token(v))),
        "combined_name": float(sum(1 for v in non_empty if is_combined_name_value(v))),
        "single_name": float(sum(1 for v in non_empty if is_single_name_value(v))),
        "given_token": float(sum(1 for v in non_empty if classify_name_token(v.rstrip(",")) == "given")),
        "family_token": float(sum(1 for v in non_empty if classify_name_token(v.rstrip(",")) == "family")),
        "comma_suffix": float(sum(1 for v in non_empty if v.endswith(",") and any(c.isalpha() for c in v))),
    }
    if n > 0:
        for key in list(counts):
            if key not in ("total", "non_empty"):
                counts[key + "_ratio"] = counts[key] / n
    else:
        for key in list(counts):
            if key not in ("total", "non_empty"):
                counts[key + "_ratio"] = 0.0
    return counts
