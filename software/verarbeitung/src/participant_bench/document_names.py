"""One model-decided name convention per document, applied to observed name positions only."""

import json
import re
import time
import unicodedata

from .extraction_prompts import NAME_ORDER_SYSTEM, NAME_RULES, NAME_VERSION
from .io import read_json, write_json
from .name_parts import (
    DEFAULT_ORDER,
    classify_name_pair,
    matching_comma_cells,
    matching_name_cells,
    split_combined_name,
)
from .ocr_evidence import observed_spans
from .schema import NameOrderDecision, PageResult, Participant

VERSION = NAME_VERSION
REVIEW = "Namensreihenfolge im Dokument nicht eindeutig belegt; Vor-/Nachname manuell pr?fen"
INSTRUCTIONS = NAME_RULES + "\n"


def current_name_order(value):
    """A new answer may not silently promote an omitted basis to document evidence.

    The historical NameOrderDecision parser remains backwards compatible.
    Missing basis weakens only the order decision; supported participant fields survive.
    """
    if isinstance(value, dict) and value.get("basis") in ("document", "default", "unknown"):
        return NameOrderDecision.model_validate(value)
    return NameOrderDecision(order="unknown", basis="unknown",
                             evidence="Neue Modellantwort ohne explizite Entscheidungsbasis; manuell prüfen")



def infer_text_order(model, rows, hint=None):
    """A short decision by the already-loaded text LLM; never image-based recognition."""
    from .models import prompt_metadata

    system = NAME_ORDER_SYSTEM
    text = json.dumps(dict(name_column_hint=hint, examples=[dict(source_row=row["id"], cells=row.get("column_texts", []))
                                                          for row in rows[:4]]), ensure_ascii=False)
    record = dict(**prompt_metadata("ocr_llm", text, NameOrderDecision, system),
                  system_instructions=system, prompt_version=VERSION, model_call=True)
    model.calls += 1
    try:
        answer, metadata = model.generate(text, max_new_tokens=192, response_type=NameOrderDecision, system_prompt=system)
        record.update(raw_response=answer, metadata=metadata)
        if metadata.get("output_budget_reached"):
            raise ValueError("Name-order decision reached output budget")
        decision = current_name_order(json.loads(answer))
        record["parse_status"] = "valid"
    except Exception as exc:
        record.update(parse_status="invalid", error_type=type(exc).__name__)
        decision = NameOrderDecision(order="unknown", basis="unknown", evidence="Textuelle Namensreihenfolge nicht eindeutig; manuell prüfen")
    return decision, record


def normalized(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def spans(text: str, value: str):
    return list(re.finditer(r"(?<![\w’'-])" + re.escape(normalized(value)) + r"(?![\w’'-])", normalized(text)))


def cell_positions(cells, first: str, last: str):
    positions = []
    for value in (first, last):
        matches = [(index, match.start()) for index, cell in enumerate(cells) if isinstance(cell, str)
                   for match in spans(cell, value)]
        if len(matches) != 1:
            return None
        positions.append(matches[0])
    return tuple(positions) if positions[0] != positions[1] else None


def visual_name_cells(person, raw, output_index):
    """Use the pre-role-filter output ordinal within successful visual responses."""
    for response in raw.get("responses", []):
        if response.get("parse_status") in ("invalid", "not_attempted"):
            continue
        try:
            payload = json.loads(response.get("raw_response", "{}"))
        except (ValueError, TypeError):
            continue
        rows = payload.get("participants", []) if isinstance(payload, dict) else []
        if not isinstance(rows, list):
            continue
        if output_index < len(rows):
            row = rows[output_index]
            if isinstance(row, dict) and (not person.row_ref or row.get("row_ref") == person.row_ref):
                return [c for c in row.get("identity_cells", []) if isinstance(c, str)]
            return []
        output_index -= len(rows)
    return []


def name_positions(person: Participant, raw: dict, output_index: int):
    first, last = person.first_name.value, person.last_name.value
    if not first or not last or normalized(first) == normalized(last):
        return None
    a, b = person.first_name.bbox, person.last_name.bbox
    if a and b and abs(a.x0 - b.x0) > 0.002:
        return ((a.x0, 0), (b.x0, 0))
    words = raw.get("ocr", {}).get("words", [])
    if words:
        found = []
        for value in (first, last):
            options = observed_spans(words, value)
            if person.bbox:
                options = [indices for indices in options if all(
                    words[i]["bbox"]["y0"] < person.bbox.y1 and words[i]["bbox"]["y1"] > person.bbox.y0
                    for i in indices)]
            if len(options) != 1:
                break
            found.append((min(words[i]["bbox"]["x0"] for i in options[0]), 0))
        if len(found) == 2 and found[0] != found[1]:
            return tuple(found)
    candidates = []
    position = cell_positions(visual_name_cells(person, raw, output_index), first, last)
    if position:
        candidates.append(position)
    for key in ("structure", "unlimited_ocr"):
        for proof in raw.get(key, {}).get("row_evidence", []):
            if proof["output_index"] == output_index:
                position = cell_positions([cell["text"] for cell in proof.get("source_cells", [])], first, last)
                if position:
                    candidates.append(position)
    return candidates[0] if candidates and len(set(candidates)) == 1 else None


def observed_name_cells(person, raw, source_index):
    cells = []
    for key in ("structure", "unlimited_ocr"):
        for proof in raw.get(key, {}).get("row_evidence", []):
            if proof["output_index"] == source_index:
                cells.extend(proof.get("source_cells", []))
                for change in raw.get("assignment", {}).get("name_changes_before_validation", []):
                    if change.get("source_row") == proof.get("source_row") and change.get("name_cell_text"):
                        cells.append(dict(text=change["name_cell_text"]))
    cells.extend(dict(text=c) for c in visual_name_cells(person, raw, source_index))
    for response in raw.get("responses", []):
        for proof in response.get("ocr_field_evidence", []):
            if proof.get("output_index") == source_index:
                cells.extend(proof.get("source_cells", []))
    return cells


def verified_separate_name_columns(raw, output_index):
    """A recorded physical mapping outranks the document's fallback name order."""
    from .field_signals import is_department_code_token, looks_like_schema_echo_headers

    valid = {"detected_on_current_page", "updated_on_current_page", "inherited_from_previous_page"}

    def separate(mapping):
        first, last = mapping.get("first_name", []), mapping.get("last_name", [])
        return len(first) == len(last) == 1 and first[0] != last[0]

    offset = 0
    for response in raw.get("responses", []):
        audit = response.get("identity_column_assignment", {})
        count = audit.get("participant_rows", 0)
        if offset <= output_index < offset + count:
            if looks_like_schema_echo_headers(audit.get("identity_headers") or ()):
                return False
            rows = response.get("participants", [])
            local_index = output_index - offset
            if 0 <= local_index < len(rows) and isinstance(rows[local_index], dict):
                row_data = rows[local_index]
                fn_val = str(row_data.get("first_name") or "").strip()
                ln_val = str(row_data.get("last_name") or "").strip()
                if "," in fn_val and ln_val and is_department_code_token(ln_val):
                    return False
            return local_index in audit.get("name_mapping_applied_rows", [])
        offset += count

    traces = [raw.get("ocr_layout_analysis", {}).get("mapping_provenance", {}),
              raw.get("assignment", {}).get("document_column_mapping", {})]
    traces.extend(p.get("mapping_provenance", {}) for p in raw.get("structure", {}).get("row_evidence", [])
                  if p.get("output_index") == output_index)
    if any(t.get("status") in valid and separate(t.get("column_mapping", {})) for t in traces):
        return True
    return False


class DocumentNameOrders:
    def __init__(self, default_order=DEFAULT_ORDER):
        self.decisions: dict[str, NameOrderDecision] = {}
        self.origins: dict[str, int] = {}
        self.conflicts: set[str] = set()
        self.default_order = default_order
        self.sources: dict[str, str] = {}

    def context(self, document_id: str):
        decision = self.decisions.get(document_id)
        return dict(order=decision.order, basis=decision.basis, evidence=f"Dokumentreihenfolge auf Seite {self.origins.get(document_id, 1)} festgelegt; keine früheren Personenwerte übernehmen") if decision else None

    def restore(self, page: PageResult, raw: dict):
        audit = raw.get("document_name_order", {})
        if audit.get("version") == VERSION and audit.get("decision"):
            decision = NameOrderDecision.model_validate(audit["decision"])
            if decision.order != "unknown":
                self.decisions[page.document_id] = decision
                self.origins[page.document_id] = audit.get("origin_page", page.page_number)
                self.sources[page.document_id] = audit.get("decision_source", "model")
        if audit.get("conflicting_page_decision"):
            self.conflicts.add(page.document_id)

    def choose(self, document_id, page_number, decisions):
        explicit = [item for item in decisions if item.order != "unknown" and item.evidence.strip()
                    and item.basis == "document"]
        proposed = next(iter(explicit), None)
        previous = self.decisions.get(document_id)
        if proposed and self.sources.get(document_id) == "user_default":
            previous = None  # Later explicit headings can replace an assumption without a false conflict.
        if (previous and proposed and proposed.order != previous.order) or len(
                {item.order for item in explicit}) > 1:
            self.conflicts.add(document_id)
        selected = previous or proposed
        source = self.sources.get(document_id, "model") if previous else "model"
        if not selected and decisions and self.default_order != "unknown":
            selected = NameOrderDecision(order=self.default_order, basis="default",
                evidence="Vorgegebene Standardreihenfolge: Nachname zuerst, danach sämtliche Vornamen")
            source = "user_default"
        if selected and document_id not in self.conflicts:
            self.decisions[document_id] = selected
            if self.sources.get(document_id) == "user_default" and source == "model":
                self.origins[document_id] = page_number
            self.origins.setdefault(document_id, page_number)
            self.sources[document_id] = source
        return selected, document_id in self.conflicts

    @staticmethod
    def _is_comma_evidence_only(decision: NameOrderDecision | None) -> bool:
        if not decision or not decision.evidence:
            return False
        ev = decision.evidence.casefold()
        return (
            ("," in ev or "comma" in ev or "komma" in ev)
            and not any(tok in ev for tok in ("vorname", "nachname", "first name", "last name"))
        )

    def _assignment_tiebreaker(self, response, by_id, bands, fallback_order: str,
                               *, decision: NameOrderDecision | None = None) -> tuple[str, dict[str, int]]:
        lex_counts = {"given_family": 0, "family_given": 0}
        comma_count = 0
        for person in response.participants:
            row = by_id.get(person.source_row)
            first, last = person.first_name[1], person.last_name[1]
            if not row or not first or not last:
                continue
            cells = list(row.get("native_cells") or row["cells"])
            band = bands.get("first_name")
            if band and band == bands.get("last_name") and row.get("native_cells"):
                text = " ".join(c["text"] for c in row["native_cells"] if band[0] <= c["bbox"]["x0"] < band[1])
                cells.append(dict(text=text))
            if matching_comma_cells(cells, first, last):
                comma_count += 1
                continue
            position = cell_positions([cell["text"] for cell in row["cells"]], first, last)
            if position:
                left_part, right_part = (first, last) if position[0] < position[1] else (last, first)
                classified = classify_name_pair(left_part, right_part)
                if classified is not None:
                    lex_counts[classified[0]] += 1
        stats = dict(lex_counts, comma=comma_count,
                     comma_only_decision=1 if self._is_comma_evidence_only(decision) else 0)
        if lex_counts["given_family"] > lex_counts["family_given"]:
            return "given_family", stats
        if lex_counts["family_given"] > lex_counts["given_family"]:
            return "family_given", stats
        return fallback_order, stats

    def _page_tiebreaker(self, page: PageResult, raw: dict, source_indices: dict, fallback_order: str,
                         *, decision: NameOrderDecision | None = None) -> tuple[str, dict[str, int]]:
        lex_counts = {"given_family": 0, "family_given": 0}
        comma_count = 0
        for index, person in enumerate(page.participants):
            source_index = source_indices.get(index, index)
            cells = observed_name_cells(person, raw, source_index)
            if matching_comma_cells(cells, person.first_name.value, person.last_name.value):
                comma_count += 1
                continue
            position = name_positions(person, raw, source_index)
            if position:
                first, last = person.first_name.value, person.last_name.value
                left_part, right_part = (first, last) if position[0] < position[1] else (last, first)
                classified = classify_name_pair(left_part, right_part)
                if classified is not None:
                    lex_counts[classified[0]] += 1
        stats = dict(lex_counts, comma=comma_count,
                     comma_only_decision=1 if self._is_comma_evidence_only(decision) else 0)
        if lex_counts["given_family"] > lex_counts["family_given"]:
            return "given_family", stats
        if lex_counts["family_given"] > lex_counts["given_family"]:
            return "family_given", stats
        return fallback_order, stats

    def prepare_assignment(self, response, rows, document_id, page_number):
        selected, conflict = self.choose(document_id, page_number, [response.name_order] if response.name_order else [])
        if not selected or conflict:
            return []
        from .structure_assignment import header_bands

        bands = header_bands(rows)
        by_id, changes = {row["id"]: row for row in rows}, []
        tiebreaker_order, tb_stats = self._assignment_tiebreaker(
            response, by_id, bands, selected.order, decision=selected)
        comma_contaminated = (
            tb_stats["given_family"] == tb_stats["family_given"]
            and (tb_stats["comma"] > 0 or tb_stats["comma_only_decision"] > 0)
        )
        for index, person in enumerate(response.participants):
            row = by_id.get(person.source_row)
            first, last = person.first_name[1], person.last_name[1]
            if not row or not first or not last:
                continue
            cells = list(row.get("native_cells") or row["cells"])
            band = bands.get("first_name")
            if band and band == bands.get("last_name") and row.get("native_cells"):
                text = " ".join(c["text"] for c in row["native_cells"] if band[0] <= c["bbox"]["x0"] < band[1])
                cells.append(dict(text=text))
            candidates = matching_comma_cells(cells, first, last)
            candidates = list({cell["text"]: cell for cell in candidates}.values())
            if len(candidates) == 1:
                cell = candidates[0]
                parents = [c for c in row["cells"] if cell["text"] in c["text"]]
                if len(parents) != 1:
                    continue
                given, family, _ = split_combined_name(cell["text"])
                if (first, last) != (given, family):
                    person.first_name, person.last_name = (parents[0]["index"], given), (parents[0]["index"], family)
                    changes.append(dict(source_output_index=index, source_row=person.source_row,
                                        action="split_combined_name_before_validation", name_cell_text=cell["text"]))
                continue
            position = cell_positions([cell["text"] for cell in row["cells"]], first, last)
            if position:
                observed = "given_family" if position[0] < position[1] else "family_given"
                left_part, right_part = (first, last) if position[0] < position[1] else (last, first)
                classified = classify_name_pair(left_part, right_part)
                if classified is not None:
                    target_order = classified[0]
                elif comma_contaminated and len(response.participants) > 1:
                    target_order = observed
                else:
                    target_order = tiebreaker_order
                if observed != target_order:
                    person.first_name, person.last_name = person.last_name, person.first_name
                    changes.append(dict(source_output_index=index, source_row=person.source_row, action="swap_before_cell_validation"))
        return changes

    def apply(self, page: PageResult, raw: dict, decision: NameOrderDecision | None = None):
        decisions = [decision] if decision else [NameOrderDecision.model_validate(response["name_order"])
            for response in raw.get("responses", []) if response.get("name_order") is not None]
        if not decisions and page.document_id not in self.decisions:
            return  # Historical responses without this contract keep their original semantics.
        selected, conflict = self.choose(page.document_id, page.page_number, decisions)
        previous_actions = {row["source_output_index"]: row for row in raw.get("document_name_order", {}).get("actions", [])}
        source_indices = {row["output_index"]: row["source_output_index"]
                          for row in raw.get("person_role_filter", {}).get("output_index_mapping", [])}
        if selected:
            tiebreaker_order, tb_stats = self._page_tiebreaker(
                page, raw, source_indices, selected.order, decision=selected)
        else:
            tiebreaker_order = self.default_order
            tb_stats = {"given_family": 0, "family_given": 0, "comma": 0, "comma_only_decision": 0}
        comma_contaminated = (
            tb_stats["given_family"] == tb_stats["family_given"]
            and (tb_stats["comma"] > 0 or tb_stats["comma_only_decision"] > 0)
        )
        actions = []
        for index, person in enumerate(page.participants):
            source_index = source_indices.get(index, index)
            previous = previous_actions.get(source_index, {})
            proof_rows = [proof for key in ("structure", "unlimited_ocr") for proof in raw.get(key, {}).get("row_evidence", [])
                          if proof["output_index"] == source_index]
            prevalidation_swap = any(change.get("source_row") == proof.get("source_row")
                and change.get("action") == "swap_before_cell_validation"
                for change in raw.get("assignment", {}).get("name_changes_before_validation", []) for proof in proof_rows)
            prevalidation_split = any(change.get("source_row") == proof.get("source_row")
                and change.get("action") == "split_combined_name_before_validation"
                for change in raw.get("assignment", {}).get("name_changes_before_validation", []) for proof in proof_rows)
            states = previous.get("original_states", dict(first_name=person.first_name.state, last_name=person.last_name.state))
            if previous.get("action") == "review":
                for field, state in states.items():
                    getattr(person, field).state = state
            if verified_separate_name_columns(raw, source_index):
                actions.append(dict(source_output_index=source_index, action="keep", original_states=states,
                                    assignment_rule="verified_separate_name_columns"))
                if REVIEW in person.review_notes:
                    person.review_notes.remove(REVIEW)
                continue
            position = name_positions(person, raw, source_index)
            cells = observed_name_cells(person, raw, source_index)
            comma_cells = matching_comma_cells(cells, person.first_name.value, person.last_name.value)
            comma_values = {c["text"] for c in comma_cells}
            if not conflict and len(comma_values) == 1:
                given, family, _ = split_combined_name(next(iter(comma_values)))
                original = person.first_name.value, person.last_name.value
                action = "keep" if original == (given, family) else "swap" if original == (family, given) else "split"
                if action == "swap":
                    person.first_name, person.last_name = person.last_name, person.first_name
                elif action == "split" and any(f.state == "uncertain" for f in (person.first_name, person.last_name)):
                    person.first_name.state = person.last_name.state = "uncertain"
                # The full combined source cell supports both parts; do not retain boxes of wrongly cut fragments.
                a, b = person.first_name.bbox, person.last_name.bbox
                box = type(a)(x0=min(a.x0,b.x0), y0=min(a.y0,b.y0), x1=max(a.x1,b.x1), y1=max(a.y1,b.y1)) if a and b else None
                person.first_name.value, person.last_name.value = given, family
                person.first_name.bbox = person.last_name.bbox = box
                actions.append(dict(source_output_index=source_index, action=action, original_states=states,
                                    assignment_rule="explicit_surname_comma_given_name",
                                    prevalidation_swap=prevalidation_swap,
                                    prevalidation_split=prevalidation_split,
                                    previously_swapped=previous.get("action") == "swap" or previous.get("previously_swapped", False),
                                    previously_split=previous.get("action") == "split" or previous.get("previously_split", False)))
                if REVIEW in person.review_notes:
                    person.review_notes.remove(REVIEW)
            elif not conflict and selected and position:
                observed = "given_family" if position[0] < position[1] else "family_given"
                first_val, last_val = person.first_name.value, person.last_name.value
                left_part, right_part = (first_val, last_val) if position[0] < position[1] else (last_val, first_val)
                classified = classify_name_pair(left_part, right_part)
                single_row_visual_default = (
                    len(page.participants) == 1
                    and page.method_id == "vlm"
                    and self.sources.get(page.document_id) == "user_default"
                    and observed == selected.order
                    and not prevalidation_swap
                )
                if classified is not None and not single_row_visual_default:
                    target_order = classified[0]
                    assignment_rule = classified[3]
                elif len(page.participants) > 1 and comma_contaminated:
                    target_order = observed
                    assignment_rule = "preserve_commaless_order_against_comma_default"
                else:
                    target_order = tiebreaker_order if len(page.participants) > 1 else selected.order
                    assignment_rule = (
                        "column_majority_tiebreaker"
                        if len(page.participants) > 1 and target_order != selected.order
                        else "document_name_order"
                    )
                swap = observed != target_order
                if swap:
                    person.first_name, person.last_name = person.last_name, person.first_name
                    person.review_notes.append("Vor-/Nachnamenfelder nach dokumentweiter Modellentscheidung vertauscht; Originalwerte in Rohantwort")
                ambiguous_groups = self.sources.get(page.document_id) == "user_default" and any(
                    "," not in c["text"] and len(c["text"].split()) > 2
                    for c in matching_name_cells(cells, person.first_name.value, person.last_name.value))
                if ambiguous_groups:
                    if REVIEW not in person.review_notes:
                        person.review_notes.append(REVIEW)
                    person.first_name.state = person.last_name.state = "uncertain"
                actions.append(dict(source_output_index=source_index, action="review" if ambiguous_groups else "swap" if swap else "keep",
                                    assignment_rule=assignment_rule,
                                    group_split_uncertain=ambiguous_groups,
                                    original_states=states, prevalidation_swap=prevalidation_swap,
                                    prevalidation_split=prevalidation_split,
                                    previously_swapped=previous.get("action") == "swap" or previous.get("previously_swapped", False)))
                if not ambiguous_groups and REVIEW in person.review_notes:
                    person.review_notes.remove(REVIEW)
            else:
                # Preserve the actual text for manual review; never borrow values from Excel or another row.
                if REVIEW not in person.review_notes:
                    person.review_notes.append(REVIEW)
                for field in (person.first_name, person.last_name):
                    if field.value:
                        field.state = "uncertain"
                actions.append(dict(source_output_index=source_index, action="review", original_states=states))
        if any(item["action"] == "review" for item in actions):
            if REVIEW not in page.review_notes:
                page.review_notes.append(REVIEW)
            if page.status == "success":
                page.status = "partial"
        elif REVIEW in page.review_notes:
            page.review_notes.remove(REVIEW)
        raw["document_name_order"] = dict(version=VERSION, decision=selected.model_dump() if selected else None,
            decision_source=self.sources.get(page.document_id), default_order=self.default_order,
            reported_decisions=[item.model_dump() for item in decisions],
            origin_page=self.origins.get(page.document_id), scope="document", conflicting_page_decision=conflict,
            actions=actions)

    def finalize(self, pages, method_dir):
        """Revisit earlier pages when a later heading established the convention; no new inference."""
        from .field_signals import flag_document_user_id_duplicates, flag_field_formats

        loaded = []
        raw_by_page_id = {}
        for page in pages:
            path = method_dir / f"raw-{page.page_id}.json"
            if not path.is_file():
                continue
            started = time.perf_counter()
            raw = read_json(path)
            assignment_decision = raw.get("assignment", {}).get("name_order")
            if page.document_id in self.decisions:
                self.apply(page, raw, NameOrderDecision.model_validate(assignment_decision) if assignment_decision else None)
            if page.method_id in ("ocr_llm", "paddle_llm", "vlm", "ocr_vlm"):
                flag_field_formats(page)
            loaded.append((page, path, raw, started))
            raw_by_page_id[page.page_id] = raw

        if loaded and any(page.method_id in ("ocr_llm", "paddle_llm", "vlm", "ocr_vlm") for page, _, _, _ in loaded):
            flag_document_user_id_duplicates(
                [page for page, _, _, _ in loaded if page.method_id in ("ocr_llm", "paddle_llm", "vlm", "ocr_vlm")],
                raw_by_page_id=raw_by_page_id,
            )

        for page, path, raw, started in loaded:
            elapsed = time.perf_counter() - started
            page.timings["name_order_reconciliation_seconds"] = elapsed
            page.timings["page_wall_seconds"] = page.timings.get("page_wall_seconds", 0) + elapsed
            page.timings["page_overhead_seconds"] = page.timings.get("page_overhead_seconds", 0) + elapsed
            raw["status"] = page.status
            write_json(path, raw)
