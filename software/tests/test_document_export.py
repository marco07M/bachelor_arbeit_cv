import json

import pymupdf
from test_roster_benchmark import page, person

from participant_bench.document_export import (
    document_data,
    download_section,
    export_documents,
    training_metadata,
)
from participant_bench.io import read_json
from participant_bench.row_recovery import mark_recovered, restore_mapped_rows
from participant_bench.unlimited_assignment import AssignedRow, AssignmentResponse, ground_response
from participant_bench.vlm_cells import parse_visual_response


def test_header_metadata_uses_all_method_pages_and_rejects_conflicts_and_non_course_dates():
    cover, table = page([]), page([person()], number=2)
    cover.page_text = "Anwesenheitsliste\nErste Hilfe [DE]\nDauer\n07.01.2026 (07:00 - 15:00)"
    raw = {table.page_id: {"responses": [{"training_header": "Thema: Erste Hilfe [DE]"}],
                           "ocr": {"text": "Geburtsdatum: 01.01.1990\nVorname\nDatum: 01.01.2000"}}}
    meta = training_metadata([cover, table], raw)
    assert meta["title"]["value"] == "Erste Hilfe [DE]" and meta["date"]["value"] == "07.01.2026"
    assert [r["page"] for r in meta["title"]["candidates"][0]["evidence"]] == [1, 2]
    raw[table.page_id]["responses"][0]["training_header"] = "Thema: Löttechnik\nSchulungsdatum: 31.02.2026"
    meta = training_metadata([cover, table], raw)
    assert meta["title"]["status"] == "conflict" and meta["title"]["value"] is None
    assert meta["date"]["status"] == "read"
    assert training_metadata([table], raw)["date"]["status"] == "missing"


def test_document_pdf_json_pagination_order_review_and_reference_isolation(tmp_path):
    cover, table = page([]), page([person(first=f"Person{i}", user=f"Q00{i}") for i in range(75)], number=2)
    cover.page_text = "Thema: Arbeitsschutz\nSchulungsdatum: 01.12.2026"
    table.participants[0].first_name.value = "Änne"
    table.participants[-1] = table.participants[0].model_copy(deep=True)
    table.participants[2].last_name.value = None
    table.participants[2].last_name.state = "uncertain"
    table.participants[1].signature_present, table.participants[1].signature_state = True, "read"
    table.participants[2].signature_present, table.participants[2].signature_state = False, "empty"
    meta = [{"document_id": "document", "source_path": "Kurs & Test.pdf",
             "ground_truth": "VERBOTENER-REFERENZTEXT", "training_title": "VERBOTENER-REFERENZTEXT"}]
    (tmp_path / "reference_snapshot.json").write_text('{"title":"VERBOTENER-REFERENZTEXT"}')
    timing = export_documents(tmp_path, "vlm", [table, cover], meta, [])
    assert timing["documents"] == 1 and timing["seconds"] > 0
    folder = tmp_path / "vlm" / "ergebnis_pdf"
    pdf_path = next(folder.glob("*.pdf"))
    data = read_json(pdf_path.with_suffix(".json"))
    assert data["participant_count"] == 75
    assert [r["source_row"] for r in data["participants"]] == list(range(1, 76))
    assert data["participants"][0]["duplicate"] and data["participants"][-1]["duplicate"]
    assert data["participants"][0]["personnel_number"] == {"value": "000", "original_value": "Q000", "state": "read"}
    assert table.participants[0].personnel_number.value == "Q000"
    assert "VERBOTENER-REFERENZTEXT" not in json.dumps(data)
    with pymupdf.open(pdf_path) as doc:
        pages = [p.get_text() for p in doc]
        assert len(pages) >= 3 and all("Unterschrift" in text for text in pages)
        text = "\n".join(pages)
        assert all(s in text for s in ("Arbeitsschutz", "01.12.2026", "Änne", "Mögliches Duplikat",
                                       "Vorhanden", "Nicht vorhanden", "Nicht erkannt", "75"))
        assert "VERBOTENER-REFERENZTEXT" not in text
    section = download_section(tmp_path, {"vlm": (tmp_path, "vlm")})
    assert pdf_path.name in section and "Kurs &amp; Test.pdf" in section
    assert not download_section(tmp_path, {"vlm": (tmp_path, "vlm")}, {"other"})


def test_only_confirmed_q_prefix_is_trimmed_and_failed_pages_are_distinct():
    rows = [person(user=v) for v in ("Q000123", "22t6t:90", "QQ123", None)]
    p = page(rows)
    p.status, p.error = "partial", "Teilfehler"
    data = document_data("vlm", "Kurs.pdf", [p], {})
    assert [r["personnel_number"]["value"] for r in data["participants"]] == ["000123", "22t6t:90", "QQ123", None]
    assert data["incomplete_pages"] == [1]


def test_grounded_partial_row_and_reversed_name_fields_follow_source_order():
    rows = []
    for i, cells in enumerate([("Ada", "Müller", "01"), ("", "Huber", "02"), ("Ida", "Huber", "03")]):
        rows.append(dict(id=f"r{i}", table_index=0, row_index=i, cells=[
            dict(index=j, text=value, column_start=j, rowspan=1, colspan=1) for j, value in enumerate(cells)]))
    response = AssignmentResponse(participants=[
        AssignedRow(source_row="r2", first_name=(None, "Huber"), last_name=(None, "Ida")),
        AssignedRow(source_row="r0", first_name=(None, "Ada"), last_name=(None, "Müller"))])
    trace = dict(status="inherited_from_previous_page",
                 column_mapping=dict(first_name=[0], last_name=[1], personnel_number=[2]))
    changes = restore_mapped_rows(response, rows, trace)
    people, proofs, _ = ground_response(response, rows, trusted_headers=False)
    mark_recovered(people, proofs, changes, rows)
    assert [(p.first_name.value, p.last_name.value) for p in people] == [("Ada", "Müller"), (None, "Huber"), ("Ida", "Huber")]
    assert [p["source_row"] for p in proofs] == ["r0", "r1", "r2"]
    assert people[1].personnel_number.state == "uncertain"


def test_conflicting_noisy_visual_cell_retains_semantic_image_reading_for_review():
    raw = dict(identity_headers=["Vorname", "Nachname"], training_header="Thema: Erste Hilfe",
               participants=[dict(first_name="Änne", last_name="Wolf", identity_cells=["11+", "Wolf"])], page_text=None)
    people, _, warnings, audit = parse_visual_response(json.dumps(raw))
    assert people[0].first_name.value == "Änne" and people[0].first_name.state == "uncertain"
    assert warnings and audit["training_header"] == raw["training_header"]
