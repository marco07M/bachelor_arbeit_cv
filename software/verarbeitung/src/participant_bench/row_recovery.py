"""Recover only literal, same-row values in independently mapped identity columns."""

import re
from collections import Counter

from .field_signals import plausible_name
from .name_parts import classify_name_pair, split_combined_name
from .schema import TEXT_FIELDS

RESTORED = "Fehlende Modellzeile aus Name und ID in geprüften Spalten ergänzt"
SPLIT = "Namensbestandteile aus eindeutigen Zellen derselben Zeile getrennt"


def mapped_cells(row, trace):
    roles = trace.get("column_mapping", {})
    result = {}
    for field in TEXT_FIELDS:
        columns = roles.get(field, [])
        if len(columns) != 1:
            continue
        shared = {other for other, cols in roles.items() if columns[0] in cols}
        if shared != {field} and shared != {"first_name", "last_name"}:
            continue
        if "native_cells" in row:
            band = trace.get("column_intervals", {}).get(field)
            if not band:
                continue
            choices = [c for c in row["native_cells"] if band[0] <= c["bbox"]["x0"]
                       and c["bbox"]["x1"] <= band[1] and c["text"].strip()]
        else:
            choices = [c for c in row["cells"] if c["column_start"] == columns[0] and c["text"].strip()]
        if len(choices) == 1:
            result[field] = choices[0]["text"].strip()
    return result


def restore_mapped_rows(response, rows, trace):
    """Repair partial name pairs. Omitted rows need both a mapped ID and a full name."""
    from .unlimited_assignment import AssignedRow

    if trace.get("status") not in {"detected_on_current_page", "updated_on_current_page", "inherited_from_previous_page"}:
        return {}
    by_id = {p.source_row: p for p in response.participants}
    counts = Counter(p.source_row for p in response.participants)
    mapping = trace.get("column_mapping", {})
    combined = mapping.get("first_name") == mapping.get("last_name")
    # Only add a person in the body of an observed list. An unrelated name and
    # number in a page title or footer may have the same x coordinates.
    anchors = [i for i, row in enumerate(rows) if row["id"] in by_id and by_id[row["id"]].is_participant]
    lower, upper = (min(anchors), max(anchors)) if anchors else (0, -1)
    changes = {}
    for i, row in enumerate(rows):
        key = row["id"]
        proposed = by_id.get(key)
        if counts[key] > 1 or (proposed and not proposed.is_participant) or (not proposed and not lower < i < upper):
            continue
        cells = mapped_cells(row, trace)
        first, last = cells.get("first_name"), cells.get("last_name")
        if not first or not last:
            continue
        if combined:
            # No default-order guess for an omitted name part. A complete comma
            # cell or an already-supported lexical orientation supplies both parts.
            order = classify_name_pair(*first.split()) if len(first.split()) == 2 and "," not in first else None
            parts = split_combined_name(first, default_order=order[0] if order else "unknown")
            if not parts:
                continue
            first, last = parts[:2]
        if not plausible_name(first) or not plausible_name(last):
            continue
        if proposed is None:
            if not re.fullmatch(r"Q?[0-9]+", cells.get("personnel_number", "")):
                continue
            proposed = AssignedRow(source_row=key, personnel_number=(None, cells["personnel_number"]),
                                   department=(None, cells.get("department")))
            response.participants.append(proposed)
            changes[key] = RESTORED
        else:
            old = proposed.first_name[1], proposed.last_name[1]
            if old == (first, last) or (all(old) and not combined):
                continue
            if any(v and v not in (first, last, cells["first_name"], cells["last_name"]) for v in old):
                continue
            changes[key] = SPLIT
        proposed.first_name, proposed.last_name = (None, first), (None, last)
    return changes


def mark_recovered(people, proofs, changes, rows):
    if not changes:
        return
    # Preserve physical reading order when a restored row falls between two outputs.
    positions = {r["id"]: i for i, r in enumerate(rows)}
    ordered = sorted(zip(people, proofs, strict=True), key=lambda pair: positions[pair[1]["source_row"]])
    for i, (person, proof) in enumerate(ordered):
        people[i], proofs[i], proof["output_index"] = person, proof, i
    for person, proof in zip(people, proofs, strict=True):
        if reason := changes.get(proof["source_row"]):
            proof["row_recovery"] = reason
            person.review_notes.append(reason + ". Manuell prüfen.")
            for field in TEXT_FIELDS:
                if getattr(person, field).state == "read" and (field.endswith("_name") or reason == RESTORED):
                    getattr(person, field).state = "uncertain"
