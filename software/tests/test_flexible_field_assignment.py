import json
from types import SimpleNamespace

from PIL import Image

from participant_bench.column_context import geometry
from participant_bench.document_names import DocumentNameOrders, verified_separate_name_columns
from participant_bench.models import LocalModel, check_ocr_evidence, complete_ocr_mapped_columns
from participant_bench.schema import NameOrderDecision, PageResult, Participant, TextField
from participant_bench.structure_assignment import complete_observed_cells
from participant_bench.structured_mapping import extract_structured, infer_headerless_columns_by_evidence
from participant_bench.table_mapping import extract_docling
from participant_bench.vlm_cells import parse_visual_response


def _page1_four_col_context(doc_id: str):
    p1_payload = json.dumps({
        "page_text": None,
        "name_order": {"order": "given_family", "basis": "document", "evidence": "Vorname / Nachname"},
        "identity_headers": ["Benutzer", "Vorname", "Nachname", "Kurzzeichen"],
        "participants": [{
            "row_ref": "1",
            "first_name": "Erika",
            "last_name": "Muster",
            "identity_cells": ["00123456", "Erika", "Muster", "AB-12"],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    p1_geom = geometry(4, boundaries=[0.05, 0.20, 0.40, 0.60, 0.80])
    _, _, _, p1_audit = parse_visual_response(
        p1_payload, document_id=doc_id, page_number=1, column_geometry=p1_geom
    )
    return p1_audit["column_context"], p1_geom


def test_vlm_inherited_shift_recovers_140829_vlm_and_ocr_vlm_patterns():
    doc_id = "doc-140829"
    ctx, p1_geom = _page1_four_col_context(doc_id)

    # Variant A (vlm screenshot shift): ID col blank -> cells shifted left, last_name ended in department
    p2_vlm = json.dumps({
        "page_text": None,
        "name_order": {"order": "unknown", "basis": "unknown", "evidence": ""},
        "identity_headers": [None, None, None, None],
        "participants": [{
            "row_ref": None,
            "first_name": None,
            "last_name": "Dzenis",
            "identity_cells": ["TK-434", "Dzenis", "Dervic", None],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    # Note: p1 mapped col 1=first_name, col 2=last_name, col 3=department OR col 1/2/3/4.
    # Also test 3-column combined-name inherited layout like 140829.pdf where col0=ID, col1=Name, col2=Org.
    c3_p1 = json.dumps({
        "page_text": None,
        "name_order": {"order": "given_family", "basis": "document", "evidence": "Vorname, Nachname"},
        "identity_headers": ["Benutzer", "Benutzername", "Kurzzeichen"],
        "participants": [{
            "first_name": "Erika",
            "last_name": "Muster",
            "identity_cells": ["00123456", "Erika Muster", "AB-12"],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    g3 = geometry(3, boundaries=[0.08, 0.15, 0.28, 0.35])
    _, _, _, a3 = parse_visual_response(c3_p1, document_id=doc_id, page_number=1, column_geometry=g3)
    ctx3 = a3["column_context"]

    vlm_shifted = json.dumps({
        "page_text": None,
        "name_order": {"order": "unknown", "basis": "unknown", "evidence": ""},
        "identity_headers": [None, None, None],
        "participants": [{
            "first_name": None,
            "last_name": "Dzenis",
            "identity_cells": ["TK-434", "Dzenis", "Dervic"],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    parts, _, _, audit = parse_visual_response(
        vlm_shifted, document_context=ctx3, document_id=doc_id, page_number=2, column_geometry=g3
    )
    assert audit["mapping_provenance"]["status"] == "inherited_from_previous_page"
    assert parts[0].first_name.value == "Dzenis"
    assert parts[0].last_name.value == "Dervic"
    assert parts[0].personnel_number.value is None
    assert parts[0].department.value == "TK-434"
    assert parts[0].department.state == "uncertain"

    # Variant B (ocr_vlm): full name in col 1, org shifted into col 0, scribble 'Vab' in col 2
    ocr_vlm_shifted = json.dumps({
        "page_text": None,
        "name_order": {"order": "unknown", "basis": "unknown", "evidence": ""},
        "identity_headers": [None, None, None],
        "participants": [{
            "first_name": "Dzenis",
            "last_name": "Dervic",
            "identity_cells": ["TK-454", "Dzenis Dervic", "Vab"],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    parts_b, _, _, _ = parse_visual_response(
        ocr_vlm_shifted, document_context=ctx3, document_id=doc_id, page_number=2, column_geometry=g3
    )
    assert parts_b[0].first_name.value == "Dzenis"
    assert parts_b[0].last_name.value == "Dervic"
    assert parts_b[0].personnel_number.value is None
    assert parts_b[0].department.value == "TK-454"

    # Variant C (separate 4-col table shifted left so col 0=TK-434, col 1=None, col 2=Dzenis, col 3=Dervic)
    sep_shifted = json.dumps({
        "page_text": None,
        "name_order": {"order": "unknown", "basis": "unknown", "evidence": ""},
        "identity_headers": [None, None, None, None],
        "participants": [{
            "first_name": "Dzenis",
            "last_name": "Dervic",
            "personnel_number": None,
            "department": "TK-434",
            "identity_cells": ["TK-434", None, "Dzenis", "Dervic"],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    parts_c, _, _, audit_c = parse_visual_response(
        sep_shifted, document_context=ctx, document_id=doc_id, page_number=2, column_geometry=p1_geom
    )
    assert audit_c["name_mapping_applied_rows"] == []
    assert parts_c[0].first_name.value == "Dzenis"
    assert parts_c[0].last_name.value == "Dervic"
    assert parts_c[0].personnel_number.value is None
    assert parts_c[0].department.value == "TK-434"
    _ = p2_vlm


def test_vlm_semantic_fallback_with_reordered_or_extra_nr_columns_and_explicit_guard():
    # Missing headings with semantic fields supplied by v28 schema
    unheaded = json.dumps({
        "page_text": None,
        "identity_headers": [None, None, None, None],
        "participants": [{
            "row_ref": "3",
            "first_name": "Dzenis",
            "last_name": "Dervic",
            "personnel_number": "365414",
            "department": "TK-434",
            "identity_cells": ["3", "TK-434", "Dervic, Dzenis", "365414"],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    parts, _, warns, _ = parse_visual_response(unheaded, document_id="doc-nr", page_number=1)
    assert len(warns) == 2
    assert parts[0].first_name.value == "Dzenis"
    assert parts[0].last_name.value == "Dervic"
    assert parts[0].personnel_number.value == "365414"
    assert parts[0].personnel_number.state == "uncertain"
    assert parts[0].department.value == "TK-434"
    assert parts[0].department.state == "uncertain"

    # Org code placed in semantic personnel_number without heading is rejected
    bad_sem_id = json.dumps({
        "page_text": None,
        "identity_headers": [None, None, None],
        "participants": [{
            "first_name": "Dzenis",
            "last_name": "Dervic",
            "personnel_number": "TK-434",
            "department": "TK-434",
            "identity_cells": ["TK-434", "Dzenis", "Dervic"],
            "person_role": "participant",
        }],
    })
    parts_bad, _, _, _ = parse_visual_response(bad_sem_id, document_id="doc-badid", page_number=1)
    assert parts_bad[0].personnel_number.value is None
    assert parts_bad[0].department.value == "TK-434"

    # Explicit printed headings on current page never swap or reject 'AB 123' / '000007'
    explicit = json.dumps({
        "page_text": None,
        "identity_headers": ["Benutzer", "Vorname", "Nachname", "Kurzzeichen"],
        "participants": [{
            "first_name": "Mia",
            "last_name": "Weber",
            "identity_cells": ["AB 123", "Mia", "Weber", "000007"],
            "person_role": "participant",
        }],
    })
    parts_exp, _, warns_exp, _ = parse_visual_response(explicit, document_id="doc-exp", page_number=1)
    assert warns_exp == []
    assert parts_exp[0].personnel_number.value == "AB 123"
    assert parts_exp[0].department.value == "000007"


def test_vlm_schema_key_echo_combined_cell_and_diacritic_echo_fixes():
    # 1. Combined-name recovery on page with Şignatur (diacritic U+015E)
    p1 = json.dumps({
        "page_text": None,
        "identity_headers": ["Benutzer", "Benutzername", "Kurzzeichen", "Şignatur"],
        "participants": [{
            "first_name": None,
            "last_name": None,
            "identity_cells": ["00451546", "Postemer, Michael", "EF-262", None],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    g4 = geometry(4, boundaries=[0.1, 0.2, 0.4, 0.55, 0.9])
    parts1, _, _, audit1 = parse_visual_response(p1, document_id="doc-echo", page_number=1, column_geometry=g4)
    assert audit1["mapping_provenance"]["status"] == "detected_on_current_page"
    assert parts1[0].first_name.value == "Michael"
    assert parts1[0].last_name.value == "Postemer"
    assert parts1[0].personnel_number.value == "00451546"
    assert parts1[0].department.value == "EF-262"

    # 2. Schema-key echo on page 2 (140830 / 144217 bug) inherits p1 layout cleanly
    p2_schema_echo = json.dumps({
        "page_text": None,
        "identity_headers": ["personnel_number", "first_name", "last_name", "department"],
        "participants": [{
            "first_name": None,
            "last_name": None,
            "identity_cells": ["00444604", "Renner, Maximilian", "TS-431", None],
            "signature_present": True,
            "person_role": "participant",
        }],
    })
    parts2, _, _, audit2 = parse_visual_response(
        p2_schema_echo,
        document_context=audit1["column_context"],
        document_id="doc-echo",
        page_number=2,
        column_geometry=g4,
    )
    assert audit2["header_interpretation"] == "schema_key_echo"
    assert audit2["mapping_provenance"]["status"] == "inherited_from_previous_page"
    assert parts2[0].first_name.value == "Maximilian"
    assert parts2[0].last_name.value == "Renner"
    assert parts2[0].personnel_number.value == "00444604"
    assert parts2[0].department.value == "TS-431"

    # 3. Participant header echo with trailing '' vs None and split names (145794 p2 bug)
    p2_row_echo = json.dumps({
        "page_text": None,
        "identity_headers": ["00629848", "Andre", "Peschel", "ZX-T-46", ""],
        "participants": [{
            "first_name": "Andre",
            "last_name": "Peschel",
            "identity_cells": ["00629848", "Andre", "Peschel", "ZX-T-46", None],
            "person_role": "participant",
        }],
    })
    g5 = geometry(5, boundaries=[0.1, 0.2, 0.35, 0.5, 0.65, 0.9])
    _, _, _, audit3 = parse_visual_response(
        p2_row_echo,
        document_context=audit1["column_context"],
        document_id="doc-echo",
        page_number=3,
        column_geometry=g5,
    )
    assert audit3["header_interpretation"] == "current_participant_row_echo"


def _person(first_name: str, last_name: str) -> Participant:
    return Participant(
        first_name=TextField(value=first_name, state="read"),
        last_name=TextField(value=last_name, state="read"),
        personnel_number=TextField(),
        department=TextField(),
    )


def test_document_names_does_not_blindly_swap_commaless_rows_from_comma_default():
    orders = DocumentNameOrders()
    comma_dec = NameOrderDecision(
        order="family_given",
        basis="document",
        evidence="Comma-separated printed format 'Postemer, Michael'",
    )
    page = PageResult(
        run_id="r",
        document_id="doc-mixed",
        page_number=1,
        page_id="doc-mixed-p1",
        method_id="vlm",
        status="success",
        participants=[
            _person("Michael", "Postemer"),
            _person("Mehmedali", "Rushiti"),
            _person("Tarik", "Belkacem"),
        ],
    )
    raw = {
        "responses": [{
            "name_order": comma_dec.model_dump(),
            "participants": [
                {"first_name": "Michael", "last_name": "Postemer", "identity_cells": ["001", "Postemer, Michael", "EF-1"]},
                {"first_name": "Mehmedali", "last_name": "Rushiti", "identity_cells": ["002", "Mehmedali Rushiti", "EF-2"]},
                {"first_name": "Tarik", "last_name": "Belkacem", "identity_cells": ["003", "Tarik Belkacem", "EF-3"]},
            ],
            "identity_column_assignment": {
                "participant_rows": 3,
                "name_mapping_applied_rows": [],
                "identity_headers": ["Benutzer", "Name", "Kurzzeichen"],
            },
        }],
    }
    orders.apply(page, raw, comma_dec)
    assert page.participants[0].first_name.value == "Michael"
    assert page.participants[1].first_name.value == "Mehmedali"
    assert page.participants[1].last_name.value == "Rushiti"
    assert page.participants[2].first_name.value == "Tarik"
    assert page.participants[2].last_name.value == "Belkacem"

    # Schema echo or shifted first_name='Last, First' + last_name='EF-262' cannot trigger verified_separate_name_columns
    echo_raw = {
        "ocr_layout_analysis": {"mapping_provenance": {"status": "detected_on_current_page", "column_mapping": {"first_name": [1], "last_name": [2]}}},
        "responses": [{
            "participants": [{"first_name": "Postemer, Michael", "last_name": "EF-262"}],
            "identity_column_assignment": {
                "participant_rows": 1,
                "name_mapping_applied_rows": [0],
                "identity_headers": ["personnel_number", "first_name", "last_name"],
            },
        }],
    }
    assert verified_separate_name_columns(echo_raw, 0) is False


def _cell(text, row_idx, col_idx, x0):
    return {
        "text": text,
        "column_start": col_idx,
        "colspan": 1,
        "rowspan": 1,
        "native_ref": f"r{row_idx}c{col_idx}",
        "bbox": {"x0": x0, "y0": 0.1 + row_idx * 0.05, "x1": x0 + 0.1, "y1": 0.14 + row_idx * 0.05},
    }


def test_docling_flexible_headerless_inference_and_inherited_shift_guard():
    # Reordered headerless table: [Nr., Datum, Org, Nachname, ID, Vorname] (non-adjacent names!)
    rows = [
        {
            "id": f"r{i}",
            "row_index": i,
            "cells": [
                _cell(str(i + 1), i, 0, 0.05),
                _cell(f"1{i}.11.2024", i, 1, 0.15),
                _cell(org, i, 2, 0.30),
                _cell(ln, i, 3, 0.45),
                _cell(uid, i, 4, 0.60),
                _cell(fn, i, 5, 0.75),
            ],
        }
        for i, (org, ln, uid, fn) in enumerate([
            ("TK-434", "Weber", "00112233", "Mia"),
            ("EF-262", "Bauer", "00445566", "Lukas"),
            ("TS-110", "Keller", "00778899", "Hannah"),
        ])
    ]
    people, proofs = infer_headerless_columns_by_evidence(rows)
    assert len(people) == 3
    assert (people[0].first_name.value, people[0].last_name.value) == ("Mia", "Weber")
    assert people[0].personnel_number.value == "00112233"
    assert people[0].department.value == "TK-434"
    assert people[0].department.state == "uncertain"
    assert proofs[0]["fields"]["department"]["column_start"] == 2

    # Two competing org columns -> department remains unassigned (never arbitrarily merged)
    ambig_rows = [
        {
            "id": f"r{i}",
            "row_index": i,
            "cells": [
                _cell(org1, i, 0, 0.05),
                _cell(fnln, i, 1, 0.25),
                _cell(org2, i, 2, 0.50),
                _cell(uid, i, 3, 0.70),
            ],
        }
        for i, (org1, fnln, org2, uid) in enumerate([
            ("TK-434", "Weber, Mia", "EF-100", "00112233"),
            ("TK-435", "Bauer, Lukas", "EF-200", "00445566"),
        ])
    ]
    people_ambig, _ = infer_headerless_columns_by_evidence(ambig_rows)
    assert len(people_ambig) == 2
    assert people_ambig[0].department.value is None

    # Inherited Stage 1 shift guard in both extract_structured and extract_docling
    col_bounds = [(50, 190), (200, 390), (400, 590), (600, 790)]

    def _native_cells(grid):
        out = []
        for r_idx, row_vals in enumerate(grid):
            for c_idx, txt in enumerate(row_vals):
                left, right = col_bounds[c_idx]
                top, bottom = 100 + r_idx * 50, 140 + r_idx * 50
                out.append({
                    "text": txt,
                    "start_row_offset_idx": r_idx,
                    "end_row_offset_idx": r_idx + 1,
                    "start_col_offset_idx": c_idx,
                    "end_col_offset_idx": c_idx + 1,
                    "column_header": r_idx == 0 and len(grid) > 1,
                    "bbox": {"l": left, "t": top, "r": right, "b": bottom},
                })
        return {"num_rows": len(grid), "num_cols": 4, "table_cells": out}

    p1_html = (
        "<table>"
        "<tr><th>Benutzer</th><th>Vorname</th><th>Nachname</th><th>Kurzzeichen</th></tr>"
        "<tr><td>00123456</td><td>Erika</td><td>Muster</td><td>AB-12</td></tr>"
        "</table>"
    )
    p2_shifted_html = (
        "<table>"
        "<tr><td>TK-434</td><td>Dzenis</td><td>Dervic</td><td></td></tr>"
        "</table>"
    )
    p1_grid = [["Benutzer", "Vorname", "Nachname", "Kurzzeichen"], ["00123456", "Erika", "Muster", "AB-12"]]
    p2_grid = [["TK-434", "Dzenis", "Dervic", ""]]
    p1_rec = {"tables": [{"html": p1_html, "native": {"data": _native_cells(p1_grid)}}], "native": {"pages": {"1": {"size": {"width": 1000, "height": 1400}}}}}
    p2_rec = {"tables": [{"html": p2_shifted_html, "native": {"data": _native_cells(p2_grid)}}], "native": {"pages": {"1": {"size": {"width": 1000, "height": 1400}}}}}

    _, _, _, d_ctx = extract_docling(p1_rec, document_id="doc-dl", page_number=1)
    dl_p2, _, _, _ = extract_docling(p2_rec, context=d_ctx, document_id="doc-dl", page_number=2)
    assert dl_p2[0].personnel_number.value is None
    assert dl_p2[0].department.value == "TK-434"
    assert dl_p2[0].department.state == "uncertain"

    _, _, _, s_ctx = extract_structured(p1_rec, document_id="doc-sm", page_number=1)
    sm_p2, _, _, _ = extract_structured(p2_rec, context=s_ctx, document_id="doc-sm", page_number=2)
    assert sm_p2[0].personnel_number.value is None
    assert sm_p2[0].department.value == "TK-434"
    assert sm_p2[0].department.state == "uncertain"


def test_models_and_structure_assignment_flexible_guards(monkeypatch):
    # 1. check_ocr_evidence accepts tokens present in text_rows cells even if split in flat text
    p = Participant(
        first_name=TextField(value="David", state="read"),
        last_name=TextField(value="Kube", state="read"),
        personnel_number=TextField(value="r 00612531", state="read"),
        department=TextField(value="TA-34", state="read"),
    )
    ocr_data = {
        "text": "David Kube TA-34",
        "words": [],
        "text_rows": [{"text": "David Kube r 00612531 TA-34", "cells": [{"text": "r 00612531"}]}],
    }
    check_ocr_evidence([p], ocr_data)

    # 2. complete_ocr_mapped_columns rejects looks_like_org_not_id on inherited page and recovers dept
    shifted_p = Participant(
        first_name=TextField(value="Dzenis", state="read"),
        last_name=TextField(value="Dervic", state="read"),
        personnel_number=TextField(value="TK-434", state="read"),
        department=TextField(value=None, state="uncertain"),
    )
    proofs = [{"source_row": "r1", "fields": {"personnel_number": {"text": "TK-434"}}, "warnings": []}]
    complete_ocr_mapped_columns(
        [shifted_p],
        proofs,
        [{"id": "r1", "cells": []}],
        {"mapping_provenance": {"status": "inherited_from_previous_page"}, "column_mapping": {}},
    )
    assert shifted_p.personnel_number.value is None
    assert shifted_p.department.value == "TK-434"
    assert shifted_p.department.state == "uncertain"

    # 3. LocalModel.extract DOCUMENT_COLUMN_CONTEXT emits human-readable expected_roles (no raw snake_case keys)
    ctx, geom = _page1_four_col_context("doc-hint")
    model = LocalModel.__new__(LocalModel)
    model.method = "vlm"
    model.spec = SimpleNamespace(repo="dummy", tile_height=None, tile_overlap=0)
    model.document_page_context = {"document_id": "doc-hint", "page_number": 2}
    model.visual_column_context = {"doc-hint": ctx}
    model.calls = 0
    captured_prompts = []

    def fake_generate(text, tile, **kwargs):
        captured_prompts.append(text)
        return json.dumps({
            "page_text": None,
            "identity_headers": [None, None, None, None],
            "participants": [{
                "first_name": "Erika",
                "last_name": "Muster",
                "personnel_number": "00123456",
                "department": "AB-12",
                "identity_cells": ["00123456", "Erika", "Muster", "AB-12"],
                "person_role": "participant",
            }],
        }), {"output_budget_reached": False, "generation_seconds": 0.1, "input_tokens": 10, "output_tokens": 10}

    model.generate = fake_generate
    monkeypatch.setattr(
        "participant_bench.column_context.image_boundaries",
        lambda tile, include_page_margins=False: geom["edges"],
    )
    model.extract(Image.new("RGB", (200, 200), "white"))
    assert len(captured_prompts) == 1
    ctx_json = json.loads(captured_prompts[0].split("DOCUMENT_COLUMN_CONTEXT:\n", 1)[1])
    assert "expected_roles" in ctx_json["physical_columns"][0]
    role_strings = [r for col in ctx_json["physical_columns"] for r in col["expected_roles"]]
    assert "personnel_number" not in role_strings
    assert "user/personnel ID" in role_strings

    # 4. complete_observed_cells rejects org code for personnel_number and person name for department,
    #    while keeping legitimate non-name German department words like 'Logistik'
    obs_person = _person("Dzenis", "Dervic")
    obs_proof = {"source_row": "r1", "fields": {}}
    obs_row = {
        "id": "r1",
        "native_cells": [
            {"text": "TK-434", "bbox": {"x0": 0.06, "y0": 0.2, "x1": 0.14, "y1": 0.24}, "native_ref": "c0"},
            {"text": "Dzenis", "bbox": {"x0": 0.72, "y0": 0.2, "x1": 0.80, "y1": 0.24}, "native_ref": "c3"},
        ],
    }
    trace = {
        "status": "inherited_from_previous_page",
        "observed_cell_bands": {"personnel_number": [0.05, 0.20], "department": [0.70, 0.90]},
    }
    complete_observed_cells([obs_person], [obs_proof], [obs_row], trace)
    assert obs_person.personnel_number.value is None
    assert obs_person.department.value is None

    logistik_person = _person("Erika", "Muster")
    logistik_proof = {"source_row": "r2", "fields": {}}
    logistik_row = {
        "id": "r2",
        "native_cells": [
            {"text": "00123456", "bbox": {"x0": 0.06, "y0": 0.3, "x1": 0.14, "y1": 0.34}, "native_ref": "c0"},
            {"text": "Logistik", "bbox": {"x0": 0.72, "y0": 0.3, "x1": 0.82, "y1": 0.34}, "native_ref": "c3"},
        ],
    }
    complete_observed_cells([logistik_person], [logistik_proof], [logistik_row], trace)
    assert logistik_person.personnel_number.value == "00123456"
    assert logistik_person.department.value == "Logistik"
