"""Regression tests for document user-ID duplicate handling, VLM continuation shifts,
birthday-column separation, ocr_rules baseline recovery, CUDA-OOM fallback, and optional crop re-read.
"""

import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw
from test_roster_benchmark import page, person, prediction, ref, saved_run, write_reference

from participant_bench.column_context import geometry
from participant_bench.column_headers import field_roles
from participant_bench.config import load_config
from participant_bench.crop_reread import reread_page_crops, select_crop_candidates
from participant_bench.field_signals import (
    USER_ID_CONFLICT_NOTE,
    USER_ID_DEPT_MISMATCH_NOTE,
    USER_ID_DOUBLE_ENTRY_NOTE,
    flag_document_user_id_duplicates,
)
from participant_bench.models import LocalModel
from participant_bench.roster_benchmark.config import BenchmarkConfig, MatchingConfig, ReferenceConfig
from participant_bench.roster_benchmark.duplicate_review import duplicate_review
from participant_bench.roster_benchmark.evaluation import evaluate_run
from participant_bench.roster_benchmark.metrics import course_metrics
from participant_bench.rules import extract_rules_with_context
from participant_bench.schema import Box, PageResult
from participant_bench.structure_assignment import header_bands, prepare_rows
from participant_bench.structure_assignment import roles as structure_roles
from participant_bench.vlm_cells import parse_visual_response


def test_user_id_double_entry_same_person_vs_conflicting_different_people(tmp_path):
    # Case 1: Same person enters twice (e.g. printed on p1, handwritten on p2 with Q prefix) -> ID stays read
    p1 = page([person(user="00677722", first="Atalay", last="Ari", code="PE-36")], document="doc-same", number=1)
    p2 = page([person(user="Q677722", first="Atalai", last="Ari", code="PE-36")], document="doc-same", number=2)
    p1.status = "success"
    p2.status = "success"
    raw_map = {p1.page_id: {}, p2.page_id: {}}
    reviews = flag_document_user_id_duplicates([p1, p2], raw_by_page_id=raw_map)
    assert p1.participants[0].personnel_number.state == "read"
    assert p2.participants[0].personnel_number.state == "read"
    assert p1.status == "success" and p2.status == "success"
    assert USER_ID_DOUBLE_ENTRY_NOTE in p1.participants[0].review_notes
    assert USER_ID_DOUBLE_ENTRY_NOTE in p2.participants[0].review_notes
    assert raw_map[p1.page_id]["document_user_id_review"][0]["kind"] == "same_person_double_entry"
    assert len(reviews[p2.page_id]) == 1

    # Case 2: Same person with differing non-empty organization -> ID stays read, dept becomes uncertain
    p_org1 = page([person(user="00677722", first="Atalay", last="Ari", code="PE-36")], document="doc-org", number=1)
    p_org2 = page([person(user="Q677722", first="Atalay", last="Ari", code="PE-76")], document="doc-org", number=2)
    p_org1.status = "success"
    p_org2.status = "success"
    flag_document_user_id_duplicates([p_org1, p_org2])
    assert p_org1.participants[0].personnel_number.state == "read"
    assert p_org1.participants[0].department.state == "uncertain"
    assert p_org2.participants[0].department.state == "uncertain"
    assert USER_ID_DEPT_MISMATCH_NOTE in p_org1.participants[0].review_notes
    assert p_org1.status == "partial"

    # Case 3: Different people sharing same ID (VLM copy-paste hallucination) -> uncertain + preserved value + idempotent
    p_conflict = page(
        [
            person(user="Q253535", first="Mehmet", last="Elma", code="TK-434"),
            person(user="Q253535", first="Artur", last="Klosa", code="TK-434"),
            person(user="Q253535", first="Giuseppe", last="Luciola", code="NL-1-A-1-W"),
        ],
        document="document",
        number=2,
    )
    p_conflict.status = "success"
    raw_conflict = {p_conflict.page_id: {}}
    flag_document_user_id_duplicates([p_conflict], raw_by_page_id=raw_conflict)
    flag_document_user_id_duplicates([p_conflict], raw_by_page_id=raw_conflict)  # idempotency
    for entry in p_conflict.participants:
        assert entry.personnel_number.value == "Q253535"
        assert entry.personnel_number.state == "uncertain"
        assert entry.review_notes.count(USER_ID_CONFLICT_NOTE) == 1
    assert p_conflict.status == "partial"
    assert raw_conflict[p_conflict.page_id]["document_user_id_review"][0]["kind"] == "conflicting_duplicate_user_id"

    # Evaluation + HTML reporting for conflicting IDs vs same-person double entries
    preds_conflict = [
        prediction(0, user="Q253535", first="Mehmet", last="Elma", code="TK-434"),
        prediction(1, user="Q253535", first="Artur", last="Klosa", code="TK-434"),
    ]
    refs = [
        ref(row=2, user="354007", first="Mehmet", last="Elma", code="TK-434"),
        ref(row=3, user="253535", first="Artur", last="Klosa", code="TK-434"),
    ]
    dups = duplicate_review(preds_conflict, refs, MatchingConfig(strip_numeric_q_prefix=True), ReferenceConfig())
    assert dups[0][0]["kind"] == "conflicting_user_id"
    assert dups[1][0]["kind"] == "conflicting_user_id"
    assert dups[0][0]["reference_rows"] == [3]
    dups_lit = duplicate_review(preds_conflict, refs, MatchingConfig(), ReferenceConfig())
    assert dups_lit[0][0]["kind"] == "conflicting_user_id"

    _, rows, _, _ = course_metrics("123456", preds_conflict, refs, MatchingConfig(), ReferenceConfig())
    assert all("conflicting_duplicate_user_id" in r["matching_review_reasons"] for r in rows)

    source = saved_run(tmp_path / "src", [p_conflict])
    ref_csv = tmp_path / "ref.csv"
    write_reference(
        ref_csv,
        rows=[
            ["123456", "354007", "Mehmet", "Elma", "TK-434"],
            ["123456", "253535", "Artur", "Klosa", "TK-434"],
            ["123456", "999999", "Giuseppe", "Luciola", "NL-1-A-1-W"],
        ],
    )
    out, _ = evaluate_run(
        source,
        ref_csv,
        BenchmarkConfig(matching=MatchingConfig(mode="best_fit", strip_numeric_q_prefix=True)),
        tmp_path / "rep",
        scientific_options=False,
    )
    html = (out / "extraction_errors.html").read_text(encoding="utf-8")
    assert "Mögliche doppelte Eintragungen" in html
    assert "Widersprüchliche ID-Dopplung" in html


def test_vlm_inherited_name_in_id_column_recovers_140829_p2_pattern():
    doc_id = "doc-140829-p2"
    g3 = geometry(3, boundaries=[0.08, 0.13, 0.26, 0.32])
    p1 = json.dumps({
        "page_text": None,
        "name_order": {"order": "family_given", "basis": "document", "evidence": "Albrecht, Rico"},
        "identity_headers": ["Benutzer", "Benutzername", "Kurzzeichen"],
        "participants": [{
            "first_name": "Rico",
            "last_name": "Albrecht",
            "personnel_number": "20006314",
            "department": "EF-341",
            "identity_cells": ["20006314", "Albrecht, Rico", "EF-341"],
            "person_role": "participant",
        }],
    })
    _, _, _, a1 = parse_visual_response(p1, document_id=doc_id, page_number=1, column_geometry=g3)

    # Real 140829 page 2 VLM failure pattern: blank ID column -> full name shifted into col 0, org into col 1
    p2 = json.dumps({
        "page_text": None,
        "name_order": {"order": "unknown", "basis": "unknown", "evidence": ""},
        "identity_headers": [None, None, None],
        "participants": [{
            "first_name": "Valon",
            "last_name": "Durmishi",
            "personnel_number": "TK 433",
            "department": None,
            "identity_cells": ["Valon Durmishi", "TK 433", None],
            "person_role": "participant",
        }],
    })
    parts, _, _, audit = parse_visual_response(
        p2, document_context=a1["column_context"], document_id=doc_id, page_number=2, column_geometry=g3
    )
    assert audit["mapping_provenance"]["status"] == "inherited_from_previous_page"
    assert parts[0].first_name.value == "Valon"
    assert parts[0].last_name.value == "Durmishi"
    assert parts[0].personnel_number.value is None
    assert parts[0].personnel_number.state == "uncertain"
    assert parts[0].department.value == "TK 433"
    assert parts[0].department.state == "uncertain"


def test_birthday_heading_recognized_as_date_and_bounds_name_band():
    assert field_roles("Geburtstag") == {"date"}
    assert field_roles("Geburtsdatum") == {"date"}
    assert structure_roles("Geburtstag") == {"date"}
    assert structure_roles("Geburtsdatum") == {"date"}

    recognized = {
        "native": {
            "pages": {"1": {"size": {"width": 1000, "height": 1000}}},
            "texts": [
                {"text": "Name, Vorname", "prov": [{"bbox": {"l": 70, "t": 270, "r": 250, "b": 290}}]},
                {"text": "Geburtstag", "prov": [{"bbox": {"l": 417, "t": 270, "r": 510, "b": 290}}]},
                {"text": "Unterschrift", "prov": [{"bbox": {"l": 613, "t": 270, "r": 720, "b": 290}}]},
            ],
        },
        "tables": [],
    }
    rows, _, _ = prepare_rows(recognized, "docling")
    bands = header_bands(rows)
    assert "first_name" in bands and "last_name" in bands
    assert bands["last_name"][1] < 0.417


def test_ocr_rules_extracts_combined_names_ignores_metadata_and_inherits_continuation():
    config = load_config(Path("configs/benchmark.yaml"))

    def w(text, x0, y0, x1=None, y1=None):
        return {
            "text": text,
            "bbox": {"x0": x0, "y0": y0, "x1": x1 if x1 is not None else x0 + 0.06, "y1": y1 if y1 is not None else y0 + 0.02},
            "ocr_confidence": 92,
        }

    # Page 1: metadata 'Unterschrift' at y=0.20, actual table header row at y=0.35
    with Image.new("RGB", (1000, 1000), "white") as img1:
        draw = ImageDraw.Draw(img1)
        for x in (80, 180, 380, 520, 850):
            draw.line((x, 340, x, 750), fill="black", width=3)
        for y in (340, 390, 500, 620):
            draw.line((80, y, 850, y), fill="black", width=3)
        words_p1 = [
            w("Unterschrift", 0.54, 0.20),
            w("Benutzer", 0.09, 0.355),
            w("Benutzename", 0.19, 0.355),
            w("Kurzzeichen", 0.39, 0.355),
            w("Signatur", 0.54, 0.355),
            w("20006314", 0.09, 0.42),
            w("Albrecht,", 0.19, 0.42),
            w("Rico", 0.28, 0.42),
            w("EF-341", 0.39, 0.42),
            w("00518909", 0.09, 0.54),
            w("Dragic,", 0.19, 0.54),
            w("Slaven", 0.28, 0.54),
            w("AL-DE-S-M", 0.39, 0.54),
        ]
        people1, _, _, ctx = extract_rules_with_context(img1, {"words": words_p1}, config)

    assert len(people1) == 2
    assert (people1[0].first_name.value, people1[0].last_name.value) == ("Rico", "Albrecht")
    assert people1[0].personnel_number.value == "20006314"
    assert people1[0].department.value == "EF-341"
    assert ctx is not None

    # Page 2: headerless continuation with matching vertical grid lines
    with Image.new("RGB", (1000, 1000), "white") as img2:
        draw = ImageDraw.Draw(img2)
        for x in (80, 180, 380, 520, 850):
            draw.line((x, 120, x, 500), fill="black", width=3)
        for y in (120, 240, 360):
            draw.line((80, y, 850, y), fill="black", width=3)
        words_p2 = [
            w("00641533", 0.09, 0.16),
            w("Horr,", 0.19, 0.16),
            w("Anja", 0.28, 0.16),
            w("ZX-MA-1", 0.39, 0.16),
        ]
        people2, notes2, _, _ = extract_rules_with_context(img2, {"words": words_p2}, config, ctx)

    assert len(people2) == 1
    assert (people2[0].first_name.value, people2[0].last_name.value) == ("Anja", "Horr")
    assert people2[0].personnel_number.value == "00641533"
    assert people2[0].department.value == "ZX-MA-1"
    assert any("Spaltenstruktur von vorheriger PDF-Seite übernommen" in n for n in notes2)


def test_vision_cuda_oom_fallback_compact_hybrid_and_downscale():
    valid_payload = json.dumps({
        "page_text": None,
        "name_order": {"order": "given_family", "basis": "document", "evidence": "Vorname Nachname"},
        "identity_headers": ["Benutzer", "Vorname", "Nachname", "Kurzzeichen"],
        "participants": [{
            "first_name": "Erika",
            "last_name": "Muster",
            "identity_cells": ["00123456", "Erika", "Muster", "AB-12"],
            "person_role": "participant",
        }],
    })

    # 1. ocr_vlm: first generate raises CUDA OOM -> retries with compact_hybrid_hints
    m_hybrid = LocalModel.__new__(LocalModel)
    m_hybrid.method = "ocr_vlm"
    m_hybrid.spec = SimpleNamespace(repo="dummy", tile_height=None, tile_overlap=0)
    m_hybrid.calls = 0
    calls_hybrid = []

    def gen_hybrid(text, image=None, **kwargs):
        calls_hybrid.append((len(text), image.size))
        if len(calls_hybrid) == 1:
            raise RuntimeError("CUDA out of memory. Tried to allocate 256.00 MiB")
        return valid_payload, {"output_budget_reached": False, "generation_seconds": 0.1, "input_tokens": 10, "output_tokens": 10}

    m_hybrid.generate = gen_hybrid
    hints = {
        "version": "paddle-visual-hints-v3-literature-guidelines",
        "coordinate_scale": 1000,
        "rows": [{"source_row": "r0", "cells": [["00123456", 10, 10, 50, 30, 0.95], ["Erika Muster", 60, 10, 200, 30, 0.95]]}],
        "table_rows": [],
        "plain_text": None,
    }
    with Image.new("RGB", (1000, 1000), "white") as img:
        parts, recs, status, _ = m_hybrid.extract(img, {"hints": hints})
    assert status == "success" and len(parts) == 1
    assert recs[0]["oom_fallback"]["strategy"] == "compact_hybrid_hints"
    assert recs[0]["oom_fallback"]["succeeded"] is True
    assert m_hybrid.calls == 2
    assert calls_hybrid[0][1] == calls_hybrid[1][1] == (1000, 1000)

    # 2. vlm: first generate raises CUDA OOM -> retries with 0.75x downscaled image
    m_vlm = LocalModel.__new__(LocalModel)
    m_vlm.method = "vlm"
    m_vlm.spec = SimpleNamespace(repo="dummy", tile_height=None, tile_overlap=0)
    m_vlm.calls = 0
    calls_vlm = []

    def gen_vlm(text, image=None, **kwargs):
        calls_vlm.append(image.size)
        if len(calls_vlm) == 1:
            raise RuntimeError("CUDA out of memory")
        return valid_payload, {"output_budget_reached": False, "generation_seconds": 0.1, "input_tokens": 10, "output_tokens": 10}

    m_vlm.generate = gen_vlm
    with Image.new("RGB", (1000, 1000), "white") as img:
        parts, recs, status, _ = m_vlm.extract(img)
    assert status == "success" and len(parts) == 1
    assert recs[0]["oom_fallback"]["strategy"] == "downscale_image_0.75"
    assert recs[0]["oom_fallback"]["succeeded"] is True
    assert calls_vlm == [(1000, 1000), (750, 750)]

    # 3. ocr_vlm cascading fallback: compact_hybrid_hints also OOMs -> cascades to downscale
    m_cascade = LocalModel.__new__(LocalModel)
    m_cascade.method = "ocr_vlm"
    m_cascade.spec = SimpleNamespace(repo="dummy", tile_height=None, tile_overlap=0)
    m_cascade.calls = 0
    calls_cascade = []

    def gen_cascade(text, image=None, **kwargs):
        calls_cascade.append((len(text), image.size))
        if len(calls_cascade) <= 2:
            raise RuntimeError("CUDA out of memory")
        return valid_payload, {"output_budget_reached": False, "generation_seconds": 0.1, "input_tokens": 10, "output_tokens": 10}

    m_cascade.generate = gen_cascade
    with Image.new("RGB", (1000, 1000), "white") as img:
        parts, recs, status, _ = m_cascade.extract(img, {"hints": hints})
    assert status == "success" and len(parts) == 1
    assert recs[0]["oom_fallback"]["attempts"] == [
        "compact_hybrid_hints",
        "compact_hybrid_hints+downscale_image_0.75",
    ]
    assert recs[0]["oom_fallback"]["strategy"] == "compact_hybrid_hints+downscale_image_0.75"
    assert recs[0]["oom_fallback"]["succeeded"] is True
    assert m_cascade.calls == 3
    assert calls_cascade[2][1] == (750, 750)


def test_crop_reread_structure_localization_ambiguity_and_thin_padding():
    p_match = person(user="00112233", first="Erika", last="Muster", code="TU-1")
    p_match.bbox = None
    p_match.personnel_number.bbox = None
    p_match.department.bbox = None
    p_match.department.state = "uncertain"

    # Shares identical weak token with two structure rows -> ambiguous -> must be skipped
    p_ambig = person(user=None, first=None, last="Schmidt", code=None)
    p_ambig.bbox = None
    p_ambig.first_name.bbox = None
    p_ambig.first_name.state = "uncertain"

    page_res = PageResult(
        run_id="r",
        document_id="d",
        page_id="p1",
        page_number=1,
        method_id="ocr_vlm",
        status="partial",
        parse_status="valid",
        participants=[p_match, p_ambig],
    )
    raw = {
        "responses": [{
            "identity_column_assignment": {
                "mapping_provenance": {
                    "column_intervals": {
                        "first_name": [0.15, 0.30],
                        "last_name": [0.30, 0.45],
                        "personnel_number": [0.05, 0.14],
                        "department": [0.50, 0.65],
                    }
                }
            }
        }],
        "structure": {
            "row_evidence": [
                {
                    "source_cells": [
                        {"text": "00112233", "bbox": {"x0": 0.05, "y0": 0.20, "x1": 0.14, "y1": 0.24}},
                        {"text": "Erika Muster", "bbox": {"x0": 0.15, "y0": 0.20, "x1": 0.45, "y1": 0.24}},
                    ],
                    "fields": {"first_name": {"text": "Erika", "bbox": {"x0": 0.15, "y0": 0.20, "x1": 0.30, "y1": 0.24}}},
                },
                {"source_cells": [{"text": "Schmidt", "bbox": {"x0": 0.30, "y0": 0.30, "x1": 0.45, "y1": 0.34}}], "fields": {}},
                {"source_cells": [{"text": "Schmidt", "bbox": {"x0": 0.30, "y0": 0.40, "x1": 0.45, "y1": 0.44}}], "fields": {}},
            ]
        },
    }
    cands = select_crop_candidates(page_res, raw)
    assert len(cands) == 1
    assert cands[0][0] == 0 and cands[0][1] == "department"
    assert cands[0][2] == Box(x0=0.50, y0=0.20, x1=0.65, y1=0.24)

    # Thin crop (10x80 px) gets centered onto >=32px minimum canvas before VLM generation
    p_thin = person(user="1234", first="Anna", last="Test", code="X")
    p_thin.department.state = "uncertain"
    p_thin.department.bbox = Box(x0=0.10, y0=0.20, x1=0.11, y1=0.28)
    page_thin = PageResult(
        run_id="r",
        document_id="d",
        page_id="p2",
        page_number=1,
        method_id="vlm",
        status="partial",
        parse_status="valid",
        participants=[p_thin],
    )
    seen_sizes = []
    fake_model = SimpleNamespace(calls=0)

    def gen_thin(prompt, image, **kwargs):
        seen_sizes.append(image.size)
        return json.dumps({"value": "AB-1", "legible": True}), {"output_tokens": 6}

    fake_model.generate = gen_thin
    raw_thin = {}
    with Image.new("RGB", (1000, 1000), "white") as img:
        entries = reread_page_crops(page_thin, img, raw_thin, fake_model, padding=0.0, upscale=1.0)
    assert len(seen_sizes) == 1
    assert min(seen_sizes[0]) >= 32
    assert seen_sizes[0] == (32, 80)
    assert entries[0]["applied"] is True and p_thin.department.value == "AB-1"

    # Standalone ocr_vlm fallback: localize from native.overall_ocr_res when row_evidence is absent
    p_native = person(user="00998877", first="Max", last="Huber", code="PE-10")
    p_native.bbox = None
    p_native.personnel_number.bbox = None
    p_native.department.bbox = None
    p_native.department.state = "uncertain"
    page_native = PageResult(
        run_id="r",
        document_id="d",
        page_id="p3",
        page_number=1,
        method_id="ocr_vlm",
        status="partial",
        parse_status="valid",
        participants=[p_native],
    )
    raw_native = {
        "responses": [{
            "identity_column_assignment": {
                "mapping_provenance": {
                    "column_intervals": {
                        "first_name": [0.15, 0.30],
                        "last_name": [0.30, 0.45],
                        "personnel_number": [0.05, 0.14],
                        "department": [0.50, 0.65],
                    }
                }
            }
        }],
        "structure": {
            "native": {
                "width": 1000,
                "height": 1000,
                "overall_ocr_res": {
                    "rec_texts": ["00998877", "Max", "Huber", "PE-10"],
                    "rec_boxes": [
                        [50, 220, 140, 250],
                        [150, 220, 290, 250],
                        [300, 220, 440, 250],
                        [500, 220, 640, 250],
                    ],
                },
            }
        },
    }
    native_cands = select_crop_candidates(page_native, raw_native)
    assert len(native_cands) == 1
    assert native_cands[0][0] == 0 and native_cands[0][1] == "department"
    assert native_cands[0][2] == Box(x0=0.50, y0=0.22, x1=0.65, y1=0.25)


def test_optional_crop_reread_updates_uncertain_field_and_logs_audit():
    p = person(user="Q253535", first="Mehmet", last="Elma", code="TU-434")
    p.personnel_number.state = "uncertain"
    p.personnel_number.bbox = Box(x0=0.1, y0=0.2, x1=0.25, y1=0.25)
    p.department.state = "uncertain"
    p.department.bbox = Box(x0=0.4, y0=0.2, x1=0.55, y1=0.25)
    page_res = PageResult(
        run_id="r",
        document_id="d",
        page_id="p1",
        page_number=1,
        method_id="vlm",
        status="partial",
        parse_status="valid",
        participants=[p],
    )
    fake_model = SimpleNamespace(calls=0)

    def fake_generate(prompt, image, **kwargs):
        if "personnel ID" in prompt:
            return json.dumps({"value": "0354007", "legible": True}), {"output_tokens": 8}
        raise RuntimeError("crop failure should not crash page")

    fake_model.generate = fake_generate
    raw = {}
    with Image.new("RGB", (1000, 1000), "white") as img:
        entries = reread_page_crops(page_res, img, raw, fake_model)
    assert len(entries) == 2
    assert p.personnel_number.value == "0354007"
    assert p.personnel_number.state == "uncertain"
    assert entries[0]["applied"] is True and entries[0]["previous_value"] == "Q253535"
    assert entries[1]["status"] == "failed" and p.department.value == "TU-434"
    assert raw["crop_rereads"] == entries
