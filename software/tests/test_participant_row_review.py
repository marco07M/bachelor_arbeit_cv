"""Row preservation, bounded recovery and manual review on synthetic source evidence."""

import json

import pytest
from test_roster_benchmark import page, person, prediction, ref, saved_run, write_reference

from participant_bench.document_names import observed_name_cells
from participant_bench.field_signals import IDENTITY_REVIEW, field_format_issues, flag_field_formats
from participant_bench.hybrid import HINT_BYTE_BUDGET, INSTRUCTIONS, VERSION, hybrid_prompt, prompt_hints
from participant_bench.identifiers import normalized_user_id
from participant_bench.roster_benchmark.config import BenchmarkConfig, MatchingConfig, ReferenceConfig
from participant_bench.roster_benchmark.error_report import source_row_outcomes
from participant_bench.roster_benchmark.evaluation import evaluate_run
from participant_bench.roster_benchmark.metrics import course_metrics
from participant_bench.row_recovery import mark_recovered, restore_mapped_rows
from participant_bench.unlimited_assignment import AssignedRow, AssignmentResponse, ground_response


def test_ocr_noise_is_preserved_for_review_and_legible_international_names_survive():
    bad = person(first="11+", last="10)0+4", user="22t6t:90", code="2L-30")
    good = person(first="Anäïs Marie", last="O’Νείλος-Öztürk", user="Q0072", code="2L-30")
    p = page([bad, good])
    flag_field_formats(p)
    flag_field_formats(p)
    assert len(p.participants) == 2 and bad.first_name.value == "11+"
    assert bad.personnel_number.value == "22t6t:90" and bad.last_name.state == "uncertain"
    assert bad.department.state == "read" and bad.review_notes.count(IDENTITY_REVIEW) == 1
    assert not field_format_issues(good) and good.personnel_number.value == "Q0072"
    assert "department" in field_format_issues(person(code="2L:30"))


@pytest.mark.parametrize("value,expected", [("Q0072", "72"), ("Q0", "0"), ("QQ72", "QQ72"),
                                           ("A0072", "A0072"), ("Q7x", "Q7x"), ("Q 72", "Q 72")])
def test_id_prefix_requires_a_complete_numeric_suffix(value, expected):
    assert normalized_user_id(value) == expected


def test_q_rule_is_versioned_and_raw_score_retains_literal():
    p, refs = prediction(user="Q001234"), [ref(user="001234")]
    for active in (False, True):
        cfg = MatchingConfig(strip_numeric_q_prefix=active)
        score, _, fields, _ = course_metrics("123456", [p], refs, cfg, ReferenceConfig())
        detail = next(f for f in fields if f["field"] == "user_id")
        assert score["fields"]["user_id"]["exact_fields"] == int(active)
        assert not detail["raw_exact"] and detail["original_prediction_value"] == "Q001234"


def test_hybrid_prompt_does_not_repeat_native_evidence_or_present_weak_text_as_readable():
    raw = dict(version=VERSION, rows=[dict(cells=[["2L-30", 1, 2, 3, 4, .9],
                                                   ["11+", 5, 6, 7, 8, .12]])],
               table_rows=[[0, 0, [[0, 1, 1, "11+"]]]], plain_text="11+")
    original = json.dumps(raw)
    assert prompt_hints(raw) == {"ocr_rows": [["2L-30", None]]}
    assert json.dumps(raw) == original
    assert prompt_hints(dict(raw, rows=[dict(cells=[])])) == {"ocr_table_rows": [["11+"]]}
    payload, audit = hybrid_prompt(raw)
    assert payload == INSTRUCTIONS + json.dumps(raw, ensure_ascii=False, separators=(",", ":"))
    assert audit["mode"] == "full"
    large = dict(raw, layout_notes=["ö" * HINT_BYTE_BUDGET])
    payload, audit = hybrid_prompt(large)
    assert audit["mode"] == "compact_rows" and audit["submitted_bytes"] < audit["full_bytes"]
    assert "11+" not in payload and "2L-30" in payload


def test_recover_skipped_row_and_split_single_name_field_from_own_mapped_cells():
    names = ["Header, Data", "Adler, Anna", "Bach, Björn", "Clara, Dora", "Even, Elsa", "Footer, Data"]
    rows = [dict(id=f"r{i}", table_index=0, row_index=i, cells=[
        dict(index=j, text=s, column_start=j, colspan=1, rowspan=1)
        for j, s in enumerate((f"Q000{i}", n))]) for i, n in enumerate(names)]
    response = AssignmentResponse(participants=[
        AssignedRow(source_row="r1", first_name=(None, "Adler, Anna")),
        AssignedRow(source_row="r3", is_participant=False),
        AssignedRow(source_row="r4", first_name=(None, "Elsa"), last_name=(None, "Even"))])
    trace = dict(status="detected_on_current_page", column_mapping=dict(first_name=[1], last_name=[1],
                                                                       personnel_number=[0]))
    changes = restore_mapped_rows(response, rows, trace)
    people, proofs, _ = ground_response(response, rows, trusted_headers=False)
    mark_recovered(people, proofs, changes, rows)
    assert [p["source_row"] for p in proofs] == ["r1", "r2", "r4"]
    assert [p["output_index"] for p in proofs] == [0, 1, 2]
    assert [(p.first_name.value, p.last_name.value) for p in people] == [
        ("Anna", "Adler"), ("Björn", "Bach"), ("Elsa", "Even")]
    assert people[1].personnel_number.value == "Q0002" and people[1].first_name.state == "uncertain"
    assert changes.keys() == {"r1", "r2"}


def test_visual_name_proof_never_borrows_separator_from_another_person():
    raw = dict(responses=[dict(raw_response=json.dumps(dict(participants=[
        dict(identity_cells=["Alex Kim"]), dict(identity_cells=["Kim, Alex"])])))])
    assert observed_name_cells(person(first="Alex", last="Kim"), raw, 0) == [dict(text="Alex Kim")]


def test_duplicate_rows_keep_one_reference_credit_and_corresponding_html(tmp_path):
    source = saved_run(tmp_path / "source", [page([person(), person(user="Q001234")])])
    reference = tmp_path / "reference.csv"
    write_reference(reference)
    config = BenchmarkConfig(matching=MatchingConfig(mode="best_fit", strip_numeric_q_prefix=True))
    out, metrics = evaluate_run(source, reference, config, tmp_path / "reports", scientific_options=False)
    score = metrics["vlm"]
    assert score["predicted_participants"] == 2 and score["assigned_participants"] == 1
    assert score["overall"]["exact_fields"] == 4 and score["reference_participants"] == 1
    html = (out / "extraction_errors.html").read_text(encoding="utf8")
    assert "Mögliche doppelte Eintragungen" in html and "Physische Zeilentrennung unbelegt" in html
    assert "Q001234" in html and "Vergleichs-ID" in html
    preds = [prediction(), prediction(1, user="991234")]
    _, records, _, _ = course_metrics("123456", preds, [ref()], config.matching, ReferenceConfig())
    assert all(not r["possible_duplicate_entries"] for r in records)
    preds[1] = prediction(1)
    preds[1].document_id = "another"
    _, records, _, _ = course_metrics("123456", preds, [ref()], config.matching, ReferenceConfig())
    assert all(not r["possible_duplicate_entries"] for r in records)


def test_loss_table_distinguishes_omission_from_rejection_and_row_selection():
    raw = dict(ocr_layout_analysis=dict(text_rows=[{"id": "r1"}, {"id": "r2"}], context_rows=["r3"]),
               responses=[dict(raw_response='{"participants":[]}', rejected_rows=[
                   dict(source_row="r2", error="kein Zellbeleg")])])
    assert [r[-1] for r in source_row_outcomes(raw, page([]))] == [
        "Keine Modellzuordnung mit dieser Quell-ID", "kein Zellbeleg", "Von der Zeilenauswahl ausgelassen"]
