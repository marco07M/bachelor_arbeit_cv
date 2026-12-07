"""Recover only literal, same-row values in independently mapped identity columns."""

import re
from collections import Counter, defaultdict
from statistics import median

from .field_signals import plausible_name
from .name_parts import classify_name_pair, split_combined_name
from .schema import TEXT_FIELDS

RESTORED = "Fehlende Modellzeile aus Name und ID in geprüften Spalten ergänzt"
RESTORED_NAMES = "Fehlende Modellzeile aus zwei getrennten Namensspalten ergänzt"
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
            choices = [c for c in row["cells"] if c["column_start"] == columns[0]
                       and c.get("colspan", 1) == c.get("rowspan", 1) == 1 and c["text"].strip()]
        if len(choices) == 1:
            result[field] = choices[0]["text"].strip()
    return result


def restore_mapped_rows(response, rows, trace):
    """Use only literals in verified columns and a locally supported table body."""
    from .unlimited_assignment import AssignedRow

    if trace.get("status") not in {"detected_on_current_page", "updated_on_current_page", "inherited_from_previous_page"}:
        return {}
    by_id = {p.source_row: p for p in response.participants}
    counts = Counter(p.source_row for p in response.participants)
    mapping = trace.get("column_mapping", {})
    combined = mapping.get("first_name") == mapping.get("last_name")
    # Only add a person in the body of an observed list. An unrelated name and
    # number in a page title or footer may have the same x coordinates.
    anchors = defaultdict(list)
    for i, row in enumerate(rows):
        if row["id"] in by_id and by_id[row["id"]].is_participant:
            anchors[row["table_index"]].append(i)
    changes = {}
    for i, row in enumerate(rows):
        key = row["id"]
        proposed = by_id.get(key)
        if counts[key] > 1 or (proposed and not proposed.is_participant):
            continue
        inside = False
        if proposed is None:
            group = anchors[row["table_index"]]
            if not group:
                continue
            inside = group[0] < i < group[-1]
            if not inside and not _adjacent_body_row(i, rows, group):
                continue
        cells = mapped_cells(row, trace)
        first, last = cells.get("first_name"), cells.get("last_name")
        if combined:
            if not first:
                continue
            # No default-order guess for an omitted name part. A complete comma
            # cell or an already-supported lexical orientation supplies both parts.
            order = classify_name_pair(*first.split()) if len(first.split()) == 2 and "," not in first else None
            parts = split_combined_name(first, default_order=order[0] if order else "unknown")
            if not parts:
                continue
            first, last = parts[:2]
        names = [name for name in (first, last) if name]
        if not names or not all(plausible_name(name) for name in names):
            continue
        if proposed is None:
            has_id = bool(re.fullmatch(r"Q?[0-9]+", cells.get("personnel_number", "")))
            if not has_id and not (inside and not combined and len(names) == 2):
                continue
            proposed = AssignedRow(source_row=key, personnel_number=(None, cells["personnel_number"]),
                                   department=(None, cells.get("department")))
            response.participants.append(proposed)
            changes[key] = RESTORED if has_id else RESTORED_NAMES
        else:
            old = proposed.first_name[1], proposed.last_name[1]
            if len(names) != 2 or old == (first, last):
                continue
            if any(v and v not in (first, last, cells["first_name"], cells["last_name"]) for v in old):
                continue
            changes[key] = SPLIT
        proposed.first_name, proposed.last_name = (None, first), (None, last)
    return changes


def _adjacent_body_row(index, rows, anchors):
    """Extend one physical row at a table edge only at the observed local line spacing."""
    if len(anchors) < 2:
        return False
    edge = anchors[:3] if index < anchors[0] else anchors[-3:]
    nearest = min(edge, key=lambda anchor: abs(index - anchor))
    if abs(index - nearest) != 1 or not all(rows[i].get("bbox") for i in [*edge, index]):
        return False
    def center(i):
        box = rows[i]["bbox"]
        return (box["y0"] + box["y1"]) / 2
    spacing = median((center(b) - center(a)) / (b - a) for a, b in zip(edge, edge[1:]))
    return 0 < 0.65 * spacing <= abs(center(nearest) - center(index)) <= 1.4 * spacing


def mark_recovered(people, proofs, changes, rows):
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
                if getattr(person, field).state == "read" and (field.endswith("_name") or reason != SPLIT):
                    getattr(person, field).state = "uncertain"
