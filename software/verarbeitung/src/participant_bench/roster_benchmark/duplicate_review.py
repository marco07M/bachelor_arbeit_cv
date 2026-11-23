"""Document-local duplicate candidates. The comparison never creates or changes a match."""

import re
from collections import defaultdict
from itertools import combinations

from ..field_signals import plausible_name, same_person_names
from .matching import expected_values, normalize

_NUMERIC_OR_Q_ID_RE = re.compile(r"[Qq]?[0-9]+")


def duplicate_review(predictions, references, config, reference_config):
    from .matching import FIELDS

    rows, groups = [], defaultdict(list)
    for i, prediction in enumerate(predictions):
        row = {f: normalize(getattr(prediction.person, key).value, f, config) for f, key in FIELDS.items()}
        rows.append(row)
        for field in ("first_name", "last_name"):
            if plausible_name(row[field]):
                groups[prediction.document_id, field, row[field]].append(i)
        if _NUMERIC_OR_Q_ID_RE.fullmatch(row["user_id"]) and sum(ch.isdigit() for ch in row["user_id"]) >= 4:
            groups[prediction.document_id, "user_id", row["user_id"]].append(i)
    pairs = {pair for indices in groups.values() for pair in combinations(indices, 2)}
    expected = [(ref.row_number, expected_values(ref, config, reference_config)) for ref in references]
    result = defaultdict(list)
    for left, right in sorted(pairs):
        a, b = rows[left], rows[right]
        ids = a["user_id"], b["user_id"]
        if all(ids) and ids[0] != ids[1]:
            continue
        same_id = bool(_NUMERIC_OR_Q_ID_RE.fullmatch(ids[0]) and ids[0] == ids[1])
        same_names = all(plausible_name(a[f]) and a[f] == b[f] for f in ("first_name", "last_name"))
        if not same_id and not (same_names and a["short_code"] and a["short_code"] == b["short_code"]):
            continue
        first, second = predictions[left], predictions[right]
        shared_names = [f for f in ("first_name", "last_name") if a[f] and a[f] == b[f]]
        similar_person = same_names or bool(shared_names) or same_person_names(first.person, second.person)
        if same_id and not similar_person:
            if len(ids[0]) < 4:
                continue
            kind = "conflicting_user_id"
            basis = "Widersprüchliche ID-Dopplung (identische ID bei verschiedenen Personen)"
        else:
            kind = "possible_duplicate"
            basis = "ID und Namensbeleg" if same_id else "Vollständiger Name und Organisation"
            if any(a[f] and b[f] and a[f] != b[f] for f in ("first_name", "last_name")):
                basis += ", weiterer Namensbestandteil widersprüchlich"
            if a["short_code"] and b["short_code"] and a["short_code"] != b["short_code"]:
                basis += ", Organisation abweichend"
        box_a, box_b = first.person.bbox, second.person.bbox
        if first.page_number != second.page_number:
            location = "Ausgaben auf verschiedenen Seiten"
        elif box_a and box_b and (box_a.y1 <= box_b.y0 or box_b.y1 <= box_a.y0):
            location = "Getrennt lokalisierte Dokumentzeilen"
        elif box_a and box_b:
            location = "Überlappende Zeilenpositionen, mögliche Mehrfachausgabe"
        else:
            location = "Physische Zeilentrennung unbelegt"
        if kind == "conflicting_user_id":
            candidates = [number for number, ref in expected if ids[0] == ref["user_id"]]
        else:
            candidates = [number for number, ref in expected
                          if (not same_id or ids[0] == ref["user_id"])
                          and all(a[f] == ref[f] for f in shared_names)
                          and (same_id or a["short_code"] == ref["short_code"])]
        for i, peer in ((left, right), (right, left)):
            other = predictions[peer]
            result[i].append(dict(kind=kind, page=other.page_number, output_index=other.index,
                                  basis=basis, location=location, reference_rows=candidates))
    return result
