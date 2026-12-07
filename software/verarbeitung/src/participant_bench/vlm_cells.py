"""Assign VLM identity cells by literal headings, never by their appearance or compacted order."""

import json
import re

from .column_headers import field_roles
from .field_signals import (
    is_date_token,
    is_department_code_token,
    is_personnel_number_token,
    looks_like_name_not_org,
    looks_like_org_not_id,
    looks_like_schema_echo_headers,
    plausible_name,
)
from .name_parts import classify_name_pair, classify_name_token, infer_column_tiebreaker, split_combined_name
from .schema import TEXT_FIELDS, TextField, VisualCellPageResponse, VisualPageResponse, VisualParticipant
from .structure_assignment import roles as approximate_header_roles


def header_fields(text):
    return field_roles(text) | approximate_header_roles(text)


def text_column_geometry(profile, mapping, headers=()):
    """Compare measured target columns, excluding page margins and trailing nontext columns.

    The VLM can count repeated signature columns differently. Their count must
    not invalidate unchanged ID/name/organization boundaries. Missing boundaries
    inside that prefix still change its geometry and block inheritance.
    """
    from .column_context import geometry

    width = max((c for field in TEXT_FIELDS for c in mapping.get(field, ())), default=-1) + 1
    if not profile or width < 2 or profile["width"] < width:
        return None
    if headers and profile["width"] != len(headers):
        # Only a suffix explicitly described as nontext may have a different
        # count. Unknown columns inside/beyond the mapped prefix stay ambiguous.
        if any(not header_fields(title or "") for title in headers[:width]):
            return None
        if not headers[width:]:
            return None  # An invented all-text schema is not a counted nontext suffix.
        if any(title and (not header_fields(title) or header_fields(title) - {"signature", "date"})
               for title in headers[width:]):
            return None
    prefix = geometry(width, boundaries=profile["edges"][:width + 1])
    if prefix:
        prefix.update(basis=profile["basis"] + "_text_prefix", full_table_width=profile["width"])
    return prefix


def continuation_context(previous, profile, *, document_id, page_number):
    """Data-free, geometrically verified hint for the next model call."""
    from .column_context import resolve

    previous = previous or {}
    prefix = text_column_geometry(profile, previous.get("mapping", {}))
    mapping, _, trace = resolve({}, {}, prefix, previous,
        document_id=document_id, page_number=page_number)
    if trace["status"] != "inherited_from_previous_page":
        return None
    from .column_context import compatible

    if compatible(previous.get("full_geometry"), profile)[0]:
        mapping.update(previous.get("nontext_columns", {}))
    columns = [dict(column=i, fields=sorted(k for k, cols in mapping.items() if i in cols),
                    x_interval=profile["edges"][i:i+2])
               for i in sorted({c for cols in mapping.values() for c in cols})]
    return dict(source_page=trace["source_page"], physical_columns=columns,
                physical_column_count=profile["width"],
                headerless_identity_headers=[None] * profile["width"],
                geometry_check=trace["geometry_check"],
                instruction="Use these roles only if this page has no visible headings. "
                "Current printed headings take precedence. Return null headings when absent; "
                "never use the first attendee as headings. Fields grouped in one column belong "
                "to ONE physical cell: never split a combined name into two columns. "
                "Keep every empty cell and trailing signature-column position.")


def participant_header_echo(response):
    """Recognize an exact echo of this page's first named person, never infer roles from values."""
    headers = response.identity_headers
    if not response.participants or any(header_fields(title) for title in headers if title):
        return False
    row = response.participants[0]
    if len(row.identity_cells) != len(headers) or not row.first_name or not row.last_name:
        return False
    visible = [(i, title.strip()) for i, title in enumerate(headers) if isinstance(title, str) and title.strip()]
    if len(visible) < 2:
        return False
    if any(((row.identity_cells[i] or "").strip()) != title for i, title in visible):
        return False
    first_cf = row.first_name.strip().casefold()
    last_cf = row.last_name.strip().casefold()
    joined_visible = " ".join(title for _, title in visible).casefold()
    return (
        any(first_cf in title.casefold() and last_cf in title.casefold() for _, title in visible)
        or (first_cf in joined_visible and last_cf in joined_visible)
    )


def echoed_row_observation(row, mapping, profile, hints):
    """Anchor one CURRENT native OCR row by literal full name or ID; never by organization."""
    from .column_context import column_intervals

    scale = (hints or {}).get("coordinate_scale", 0)
    if not profile or not isinstance(scale, (int, float)) or scale <= 0:
        return None
    bands = column_intervals(mapping, profile)
    def normalize(value):
        return re.sub(r"\W", "", value.casefold())
    names = {normalize((row.first_name or "") + (row.last_name or "")),
             normalize((row.last_name or "") + (row.first_name or ""))} - {""}
    id_columns = mapping.get("personnel_number", set())
    identifier = (row.identity_cells[next(iter(id_columns))] if len(id_columns) == 1 else None)
    candidates = []
    for source in (hints or {}).get("rows", []):
        native = [dict(text=c[0], bbox=dict(zip(("x0", "y0", "x1", "y1"),
                      [v/scale for v in c[1:5]], strict=True)), native_ref=f"{source['source_row']}/{i}",
                      ocr_confidence=c[5] if len(c) > 5 else None)
                  for i, c in enumerate(source.get("cells", [])) if len(c) >= 5 and isinstance(c[0], str)]
        def text(field):
            left, right = bands.get(field, [0, 0])
            return " ".join(c["text"] for c in sorted(native, key=lambda c: c["bbox"]["x0"])
                            if left - .006 <= c["bbox"]["x0"] < c["bbox"]["x1"] <= right + .006
                            and left <= (c["bbox"]["x0"] + c["bbox"]["x1"]) / 2 < right)
        name = normalize(text("first_name") + (" " + text("last_name")
                         if bands.get("first_name") != bands.get("last_name") else ""))
        if name in names or identifier and normalize(identifier) == normalize(text("personnel_number")):
            candidates.append(dict(id=source["source_row"], native_cells=native))
    return candidates[0] if len(candidates) == 1 else None

def _clean_optional_text(value):
    if value is None:
        return None
    if isinstance(value, str):
        stripped = " ".join(value.split()).strip()
        return "" if not stripped else stripped
    return value


def _matches_row_name(value: str | None, row) -> bool:
    if not isinstance(value, str):
        return False
    norm = " ".join(value.split()).strip().casefold()
    if not norm:
        return False
    fn = " ".join((row.first_name or "").split()).strip().casefold()
    ln = " ".join((row.last_name or "").split()).strip().casefold()
    candidates = {fn, ln} - {""}
    if fn and ln:
        candidates.update({f"{fn} {ln}", f"{ln} {fn}", f"{ln}, {fn}", f"{fn}, {ln}"})
    return norm in candidates


def _inherited_row_shifted(row, columns, name_columns, separate_names, combined_name_cols=()):
    """Detect column misalignment on a headerless continuation page without trusting formats on printed headers."""
    id_cols = columns.get("personnel_number", [])
    dept_cols = columns.get("department", [])
    mapped_id = row.identity_cells[id_cols[0]] if len(id_cols) == 1 else None
    mapped_dept = row.identity_cells[dept_cols[0]] if len(dept_cols) == 1 else None
    if isinstance(mapped_id, str) and (
        looks_like_org_not_id(mapped_id)
        or is_date_token(mapped_id)
        or _matches_row_name(mapped_id, row)
        or (looks_like_name_not_org(mapped_id) and not is_personnel_number_token(mapped_id))
    ):
        return True
    if separate_names:
        fn_cell = row.identity_cells[name_columns["first_name"][0]]
        ln_cell = row.identity_cells[name_columns["last_name"][0]]
        for name_cell in (fn_cell, ln_cell):
            if isinstance(name_cell, str) and name_cell.strip() and (
                looks_like_org_not_id(name_cell)
                or is_department_code_token(name_cell)
                or is_personnel_number_token(name_cell)
                or is_date_token(name_cell)
            ):
                return True
        if row.first_name and row.last_name:
            fn_empty = fn_cell is None or (isinstance(fn_cell, str) and not fn_cell.strip())
            ln_empty = ln_cell is None or (isinstance(ln_cell, str) and not ln_cell.strip())
            if (fn_empty or ln_empty) and isinstance(mapped_dept, str) and _matches_row_name(mapped_dept, row):
                return True
    elif len(combined_name_cols) == 1:
        comb_cell = row.identity_cells[combined_name_cols[0]]
        if isinstance(comb_cell, str) and comb_cell.strip() and (
            looks_like_org_not_id(comb_cell)
            or is_department_code_token(comb_cell)
            or is_personnel_number_token(comb_cell)
            or is_date_token(comb_cell)
        ):
            return True
    return False


FIELDS = ("personnel_number", "department")


def parse_visual_response(raw: str, *, document_context=None, document_id=None,
                          page_number=None, column_geometry=None, cell_observations=None):
    payload = json.loads(raw)
    if not isinstance(payload, dict) or "identity_headers" not in payload:
        response = VisualPageResponse.model_validate_json(raw)
        participants = [row.participant() for row in response.participants]
        warnings = []
        for index, person in enumerate(participants):
            candidate = person.personnel_number.value
            if (candidate and not person.department.value and
                    re.fullmatch(r"[A-Za-zÄÖÜäöü]{1,10}[\s/-]+\d{2,}(?:[\s/-]\w+)*", candidate.strip())):
                reason = "Benutzer/Organization ohne Spaltenbeleg möglicherweise verschoben; Originalwert in Rohantwort"
                person.personnel_number = TextField(value=None, state="uncertain")
                person.review_notes.append(reason)
                warnings.append(dict(output_index=index, field="personnel_number", reason=reason))
        return participants, response.page_text, warnings, dict(kind="legacy_semantic_fields")

    response = VisualCellPageResponse.model_validate_json(raw)
    # Match only generic printed headings. No ID or department format is used to assign a value.
    roles = [header_fields(title) if title is not None else set() for title in response.identity_headers]
    from .column_context import resolve

    current = {field: {i for i, found in enumerate(roles) if field in found}
               for field in ("first_name", "last_name", *FIELDS)}
    current = {field: cols for field, cols in current.items() if cols}
    # A full physical grid is required for continuation. Never trust the number
    # or apparent format of returned values as geometry, nor treat fake headings
    # copied from participants as a headerless page.
    echoed = bool(document_context and participant_header_echo(response))
    schema_echo = bool(looks_like_schema_echo_headers(response.identity_headers))
    if echoed or schema_echo:
        current = {}
    profile = text_column_geometry(column_geometry,
        current or (document_context or {}).get("mapping", {}),
        () if echoed or schema_echo or not any(response.identity_headers) else response.identity_headers)
    if profile and len(response.identity_headers) < profile["width"]:
        profile = None  # Even the text prefix is truncated. Slot indices are unsafe.
    grid_conflict = bool(column_geometry and column_geometry["width"] != len(response.identity_headers)
                         and profile is None)
    headings = {field: [dict(text=response.identity_headers[i], column=i) for i in sorted(cols)]
                for field, cols in current.items()}
    has_header = (
        not echoed
        and not schema_echo
        and any(title is not None and title.strip() for title in response.identity_headers)
    )
    mapping, snapshot, trace = resolve(current, headings, profile,
        document_context, document_id=document_id, page_number=page_number,
        has_header=has_header,
        column_count=len(response.identity_headers))
    if (trace["status"] in ("detected_on_current_page", "updated_on_current_page")
            and profile and column_geometry["width"] == len(roles)):
        snapshot["full_geometry"] = column_geometry
        snapshot["nontext_columns"] = {field: [i for i, found in enumerate(roles) if found == {field}]
                                       for field in ("signature", "date")}
    if snapshot.get("nontext_columns") and column_geometry:
        from .column_context import compatible

        if compatible(snapshot.get("full_geometry"), column_geometry)[0] and trace["column_mapping"]:
            trace["column_mapping"].update({k: v for k, v in snapshot["nontext_columns"].items() if v})
    interpretation = ("current_participant_row_echo" if echoed else
                      "schema_key_echo" if schema_echo else
                      "reported_headings" if any(response.identity_headers) else "absent")
    trace["header_interpretation"] = interpretation
    if trace["status"] == "inherited_from_previous_page":
        roles = [{field for field, cols in mapping.items() if i in cols}
                 for i in range(len(response.identity_headers))]
    columns = {field: [index for index, found in enumerate(roles) if field in found] for field in FIELDS}
    name_columns = {field: [i for i, found in enumerate(roles) if found == {field}]
                    for field in ("first_name", "last_name")}
    separate_names = all(len(cols) == 1 for cols in name_columns.values())
    combined_name_cols = [i for i, found in enumerate(roles) if {"first_name", "last_name"} <= found]
    comb_tiebreaker = "family_given"
    if not separate_names and len(combined_name_cols) == 1 and not grid_conflict:
        cc = combined_name_cols[0]
        comb_texts = [
            row.identity_cells[cc]
            for row in response.participants
            if len(row.identity_cells) == len(response.identity_headers)
            and isinstance(row.identity_cells[cc], str)
            and row.identity_cells[cc].strip()
        ]
        if comb_texts:
            comb_tiebreaker = infer_column_tiebreaker(comb_texts)
    participants, warnings, corroboration, name_applied_rows = [], [], [], []
    inherited = trace["status"] == "inherited_from_previous_page"
    for index, row in enumerate(response.participants):
        person = VisualParticipant(row_ref=row.row_ref, first_name=row.first_name, last_name=row.last_name,
                                   person_role=row.person_role, role_evidence=row.role_evidence,
                                   personnel_number=None, department=None,
                                   signature_present=row.signature_present).participant()
        aligned = len(row.identity_cells) == len(response.identity_headers) and not grid_conflict
        row_shifted = bool(
            inherited
            and aligned
            and _inherited_row_shifted(row, columns, name_columns, separate_names, combined_name_cols)
        )
        mapped_id = (
            row.identity_cells[columns["personnel_number"][0]]
            if aligned and len(columns["personnel_number"]) == 1 and roles[columns["personnel_number"][0]] == {"personnel_number"}
            else None
        )
        shifted_name_in_id = bool(
            inherited
            and isinstance(mapped_id, str)
            and mapped_id.strip()
            and (
                _matches_row_name(mapped_id, row)
                or (looks_like_name_not_org(mapped_id) and not is_personnel_number_token(mapped_id))
            )
        )
        # Separate, explicit or unshifted inherited name columns outrank semantic
        # model fields too. Only this row's literal cells may supply these values.
        preserve_semantic_names = bool(
            row_shifted and row.first_name and row.first_name.strip() and row.last_name and row.last_name.strip()
        )
        if aligned and separate_names and not preserve_semantic_names:
            for field, choices in name_columns.items():
                value = row.identity_cells[choices[0]]
                value = "" if isinstance(value, str) and not value.strip() else value
                semantic = getattr(row, field)
                if value and not plausible_name(value) and semantic and plausible_name(semantic):
                    setattr(person, field, TextField(value=semantic, state="uncertain"))
                    reason = "Namenszelle und semantische Bildlesung widersprechen sich; Originalzelle prüfen"
                    person.review_notes.append(f"{field}: {reason}")
                    warnings.append(dict(output_index=index, field=field, reason=reason))
                    continue
                setattr(person, field, TextField(value=value, state=(
                    "uncertain" if value is None else "empty" if value == "" else "read")))
            name_applied_rows.append(index)
        elif (aligned and not separate_names and len(combined_name_cols) == 1
                and (person.first_name.value is None or person.last_name.value is None)):
            raw_name = mapped_id if shifted_name_in_id else row.identity_cells[combined_name_cols[0]]
            if isinstance(raw_name, str) and raw_name.strip():
                split = split_combined_name(raw_name.strip(), default_order=comb_tiebreaker)
                if split is not None:
                    fn, ln, _ = split
                    if person.first_name.value is None:
                        person.first_name = TextField(value=fn, state="uncertain" if shifted_name_in_id else "read")
                    if person.last_name.value is None:
                        person.last_name = TextField(value=ln, state="uncertain" if shifted_name_in_id else "read")
        if row_shifted:
            person.review_notes.append("Spaltenversatz auf Folgeseite erkannt; semantische Zuordnung bevorzugt")
        shifted_org_from_id = (
            mapped_id.strip()
            if inherited and isinstance(mapped_id, str) and looks_like_org_not_id(mapped_id)
            else None
        )
        shifted_org_from_name_col = None
        if inherited and aligned and not separate_names and len(combined_name_cols) == 1:
            comb_cell = row.identity_cells[combined_name_cols[0]]
            if isinstance(comb_cell, str) and looks_like_org_not_id(comb_cell):
                shifted_org_from_name_col = comb_cell.strip()
        sem_id_raw = _clean_optional_text(getattr(row, "personnel_number", None))
        shifted_org_from_sem_id = (
            sem_id_raw
            if inherited and row_shifted and isinstance(sem_id_raw, str) and looks_like_org_not_id(sem_id_raw)
            else None
        )
        shifted_org = shifted_org_from_id or shifted_org_from_name_col or shifted_org_from_sem_id
        dept_consumed_as_name = False
        if shifted_org_from_id and aligned and len(columns["department"]) == 1 and roles[columns["department"][0]] == {"department"}:
            raw_dept = row.identity_cells[columns["department"][0]]
            if (
                (person.first_name.value is None or person.last_name.value is None)
                and isinstance(raw_dept, str)
                and raw_dept.strip()
                and not is_department_code_token(raw_dept)
                and not is_personnel_number_token(raw_dept)
                and not is_date_token(raw_dept)
                and any(c.isalpha() for c in raw_dept)
            ):
                existing = (person.first_name.value or person.last_name.value or "").strip()
                dept_text = raw_dept.strip()
                if existing and dept_text.casefold() != existing.casefold():
                    cls = classify_name_pair(existing, dept_text)
                    fn_val, ln_val = (cls[1], cls[2]) if cls is not None else (existing, dept_text)
                    person.first_name = TextField(value=fn_val, state="uncertain")
                    person.last_name = TextField(value=ln_val, state="uncertain")
                    dept_consumed_as_name = True
                    person.review_notes.append(
                        "Spaltenversatz auf Folgeseite erkannt; fehlender Namensbestandteil aus verschobener Spalte ergänzt; manuell prüfen"
                    )
        for field in FIELDS:
            choices = columns[field]
            reason = None
            sem_value = _clean_optional_text(getattr(row, field, None))
            if grid_conflict:
                reason = "Gemessene Tabellenspalten widersprechen den ausgegebenen Spalten; keine Feldzuordnung geraten"
            elif not aligned:
                reason = "Anzahl der Identitätszellen passt nicht zu den festen Spalten; keine Verschiebung geraten"
            elif len(choices) != 1 or roles[choices[0]] != {field}:
                reason = "Gedruckte Spaltenüberschrift fehlt oder ist mehrdeutig; Feld nicht automatisch zugeordnet"
            else:
                value = row.identity_cells[choices[0]]
                if isinstance(value, str) and not value.strip():
                    value = ""
                if (field == "personnel_number" and inherited and isinstance(value, str)
                        and (looks_like_org_not_id(value) or shifted_name_in_id or is_date_token(value))):
                    kind_label = (
                        "Organisationskürzel" if looks_like_org_not_id(value)
                        else "Datumsangabe" if is_date_token(value)
                        else "Namensbestandteil"
                    )
                    if (isinstance(sem_value, str) and sem_value and not looks_like_org_not_id(sem_value)
                            and not is_date_token(sem_value) and not _matches_row_name(sem_value, row)
                            and is_personnel_number_token(sem_value)):
                        person.personnel_number = TextField(value=sem_value, state="uncertain")
                        reason = f"Spaltenversatz auf Folgeseite ({kind_label} in ID-Spalte); semantische ID übernommen"
                    else:
                        person.personnel_number = TextField(value=None, state="uncertain")
                        reason = f"Spaltenversatz auf Folgeseite ({kind_label} in ID-Spalte); Wert nicht als Personalnummer übernommen"
                elif (field == "department" and inherited and shifted_org
                        and (dept_consumed_as_name or value is None or value == ""
                             or (isinstance(value, str) and not is_department_code_token(value)))):
                    chosen = (
                        sem_value
                        if isinstance(sem_value, str) and sem_value and (
                            is_department_code_token(sem_value)
                            or sem_value.casefold() == shifted_org.casefold()
                        )
                        else shifted_org
                    )
                    person.department = TextField(value=chosen, state="uncertain")
                    reason = "Spaltenversatz auf Folgeseite; verschobenes Organisationskürzel übernommen; manuell prüfen"
                elif (field == "department" and isinstance(value, str) and value
                        and (
                            (mapping.get("first_name") and mapping.get("first_name") == mapping.get("last_name")
                             and value.strip().casefold() in {
                                 (row.first_name or "").strip().casefold(),
                                 (row.last_name or "").strip().casefold(),
                             } - {""})
                            or (inherited and (
                                value.strip().casefold() in {
                                    (person.first_name.value or "").strip().casefold(),
                                    (person.last_name.value or "").strip().casefold(),
                                } - {""}
                                or (row_shifted and classify_name_token(value.strip().rstrip(",")) in ("given", "family")
                                    and not is_department_code_token(value))
                            ))
                        )):
                    if isinstance(sem_value, str) and sem_value and not looks_like_name_not_org(sem_value):
                        person.department = TextField(value=sem_value, state="uncertain")
                        reason = "Namensbestandteil in Organisationsspalte erkannt; semantische Organisation übernommen"
                    elif shifted_org:
                        person.department = TextField(value=shifted_org, state="uncertain")
                        reason = "Namensbestandteil in Organisationsspalte; verschobenes Organisationskürzel übernommen"
                    else:
                        reason = "Namensbestandteil bei kombinierter Namensspalte in Organisationsspalte verschoben; nicht als Abteilung übernommen"
                        setattr(person, field, TextField(value=None, state="uncertain"))
                elif (field == "department" and inherited and (value is None or value == "")
                        and (shifted_org or (isinstance(sem_value, str) and sem_value and not looks_like_name_not_org(sem_value)))):
                    chosen = sem_value if (isinstance(sem_value, str) and sem_value and not looks_like_name_not_org(sem_value)) else shifted_org
                    person.department = TextField(value=chosen, state="uncertain")
                    reason = "Verschobenes Organisationsfeld auf Folgeseite semantisch ergänzt; manuell prüfen"
                else:
                    setattr(person, field, TextField(value=value, state=(
                        "uncertain" if value is None else "empty" if value == "" else "read")))
            if reason and getattr(person, field).value is None and sem_value is not None and not echoed:
                if field == "personnel_number":
                    if sem_value == "":
                        person.personnel_number = TextField(value="", state="empty")
                    elif (not looks_like_org_not_id(sem_value) and not is_date_token(sem_value)
                          and not _matches_row_name(sem_value, row)
                          and (is_personnel_number_token(sem_value) or not looks_like_name_not_org(sem_value))):
                        person.personnel_number = TextField(value=sem_value, state="uncertain")
                        reason = f"{reason}; semantische Modellzuordnung als unsicher übernommen"
                elif field == "department":
                    name_pair = {
                        (person.first_name.value or "").strip().casefold(),
                        (person.last_name.value or "").strip().casefold(),
                    } - {""}
                    if sem_value == "":
                        person.department = TextField(value="", state="empty")
                    elif sem_value.casefold() not in name_pair and (
                        is_department_code_token(sem_value)
                        or classify_name_token(sem_value.rstrip(",")) not in ("given", "family")
                    ):
                        person.department = TextField(value=sem_value, state="uncertain")
                        reason = f"{reason}; semantische Modellzuordnung als unsicher übernommen"
            if reason:
                person.review_notes.append(f"{field}: {reason}")
                warnings.append(dict(output_index=index, field=field, reason=reason))
        if trace["status"] == "inherited_from_previous_page" and aligned and (
                echoed or (cell_observations and any(getattr(person, f).value is None for f in FIELDS))):
            # A contract-violating header echo does not establish each cell's
            # position. Require independent, already available native positions.
            from .column_context import column_intervals
            from .structure_assignment import complete_observed_cells

            observed = echoed_row_observation(row, mapping, profile, cell_observations)
            if echoed:
                for field in FIELDS:
                    if getattr(person, field).value != "":
                        setattr(person, field, TextField())
            proof = dict(source_row=observed["id"] if observed else "", fields={})
            changes = complete_observed_cells([person], [proof], [observed] if observed else [],
                dict(trace, observed_cell_bands={f: b for f, b in column_intervals(mapping, profile).items() if f in FIELDS}))
            corroboration.append(dict(output_index=index, source_row=proof["source_row"], fields=proof["fields"]))
            if echoed:
                for field in FIELDS:
                    reason = ("Aktuelle native OCR-Zelle in geprüfter Folgeseitenspalte übernommen; manuell prüfen"
                              if any(c["field"] == field for c in changes) else
                              "Fehlerhafte Modellüberschriften ohne eindeutige aktuelle räumliche Feldbestätigung; Wert unbekannt")
                    if getattr(person, field).value != "":
                        person.review_notes.append(f"{field}: {reason}")
                        warnings.append(dict(output_index=index, field=field, reason=reason))
        participants.append(person)
    audit = dict(kind="physical_identity_cells", identity_headers=response.identity_headers,
                 header_interpretation=interpretation,
                 measured_column_conflict=grid_conflict,
                 echo_corroboration=corroboration,
                 field_columns={field: indices[0] if len(indices) == 1 and roles[indices[0]] == {field} else None
                                for field, indices in columns.items()},
                 name_field_columns={field: cols[0] for field, cols in name_columns.items()} if separate_names else {},
                 participant_rows=len(response.participants),
                 name_mapping_applied_rows=name_applied_rows,
                 mapping_provenance=trace, column_context=snapshot)
    if response.training_header:
        audit["training_header"] = response.training_header
    return participants, response.page_text, warnings, audit
