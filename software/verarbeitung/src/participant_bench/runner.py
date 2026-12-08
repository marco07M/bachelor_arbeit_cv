import copy
import gc
import json
import threading
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psutil
import yaml
from PIL import Image

from .config import STRUCTURE_METHODS, VISION_METHODS, structure_settings
from .doctor import environment, package_versions
from .document_names import DocumentNameOrders
from .evaluation import evaluate_groups
from .io import digest, file_hash, read_json, read_jsonl, write_csv, write_json, write_jsonl
from .models import (
    PROMPT_VERSION,
    LocalModel,
    Unavailable,
    create_model,
    extraction_prompt_snapshot,
    model_identity,
    require_offline,
    validate_model_environment,
)
from .ocr import OCR, raw_transcript
from .ocr_layout import readable_text, with_table_columns
from .pdf import prepare, run_identity, validate_manifest
from .person_roles import filter_page_people
from .progress import Progress
from .report import cost_scenario, report
from .rules import extract_rules_with_context, inspect_signature_cells
from .schema import (
    GroundTruthPage,
    PageResult,
    SignatureLocations,
    SignatureResponse,
)
from .signatures import LOCATION_SYSTEM, SIGNATURE_PROMPT_VERSION, SIGNATURE_SYSTEM, inspect_signatures


class MemoryMonitor:
    def __init__(self):
        self.peak = 0
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self.sample, daemon=True)

    def sample(self):
        process = psutil.Process()
        while not self.stop_event.is_set():
            try:
                processes = [process] + process.children(recursive=True)
                self.peak = max(self.peak, sum(p.memory_info().rss for p in processes if p.is_running()))
            except psutil.Error:
                pass
            self.stop_event.wait(0.1)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop_event.set()
        self.thread.join()


def _model_label(spec, identity=None):
    if spec.repo:
        return spec.repo
    if isinstance(identity, dict) and identity.get("model"):
        return str(identity["model"])
    return None


def aggregate_status(pages):
    counts = Counter(p.status for p in pages)
    if not pages:
        return "partial"
    if counts["unavailable"] == len(pages):
        return "unavailable"
    if counts["failed"] == len(pages):
        return "failed"
    if counts["success"] == len(pages):
        return "success"
    return "partial"


def signature_details(result, raw, image, model, config, method_dir, previous=None):
    started, previous_calls = time.perf_counter(), model.calls
    try:
        if "signature_cell_checks" not in raw:
            inspect_signature_cells(result.participants, image, raw, config, previous,
                                    document_id=result.document_id, page_number=result.page_number)
        records, _, calls = inspect_signatures(
            result.participants, image, model, config, method_dir, result.page_id,
            ocr_data=raw.get("ocr") or raw.get("signature_ocr"),
            cell_records=raw["signature_cell_checks"],
        )
    except Exception as exc:
        raw["signature_stage_error"] = f"{type(exc).__name__}: {exc}"
        result.calls += max(0, model.calls - previous_calls)
        result.timings["signature_seconds"] = result.timings.get("signature_seconds", 0.0) + time.perf_counter() - started
        result.review_notes.append("Zusätzliche Signaturprüfung fehlgeschlagen; Teilnehmerdaten bleiben erhalten")
        if result.status == "success":
            result.status = "partial"
        return
    raw["signature_checks"] = records
    result.calls += calls
    result.timings["signature_seconds"] = result.timings.get("signature_seconds", 0.0) + time.perf_counter() - started
    if result.status == "success" and (
        any(record.get("error") for record in records)
        or any(record.get("observation", {}).get("signature_present") is None
               for record in records if not record.get("skipped_known"))
        or any(person.signature_present is None for person in result.participants)
    ):
        result.status = "partial"


def load_truth(path, manifest, split, scope):
    pages = [GroundTruthPage.model_validate_json(json.dumps(row)) for row in read_jsonl(path)]
    keys = [(p.document_id, p.page_number) for p in pages]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate Ground Truth document/page")
    known_docs = {p["document_id"] for p in manifest["pages"]} | {
        i["sha256"] for i in manifest["inputs"] if i["kind"] == "pdf"
    }
    if any(p.document_id not in known_docs for p in pages):
        raise ValueError("Ground Truth document not present in input inventory")
    manifest_pages = {(p["document_id"], p["page_number"]): p for p in manifest["pages"]}
    readable_docs = {p["document_id"] for p in manifest["pages"]}
    for page in pages:
        key = (page.document_id, page.page_number)
        if page.document_id in readable_docs and key not in manifest_pages:
            raise ValueError("Ground Truth references nonexistent PDF page")
        annotation = manifest_pages.get(key, {})
        if annotation.get("split") is not None and annotation["split"] != page.split:
            raise ValueError("Ground Truth split disagrees with frozen page manifest")
    groups = {}
    docs = {}
    for page in pages:
        groups.setdefault(page.dependency_group, set()).add(page.split)
        docs.setdefault(page.document_id, set()).add(page.split)
    if any(len(s) > 1 for s in list(groups.values()) + list(docs.values())):
        raise ValueError("Document/dependency group crosses development/test boundary")
    selected = {(p["document_id"], p["page_number"]) for p in manifest["pages"] if p["include"]}
    return [
        p
        for p in pages
        if (split == "all" or p.split == split)
        and (scope != "curated" or (p.document_id, p.page_number) in selected)
    ]


def run(config, folder, manifest_path=None, truth_path=None, scope="end-to-end", split="all", resume=None, *, offline=False, document_sample=None):
    if document_sample is not None and (resume or manifest_path):
        raise ValueError("Neue PDF-Zufallsauswahl nicht mit Resume oder einem bestehenden Manifest kombinieren")
    if config.main_comparison:
        from .config import Config

        config = Config.model_validate(config.model_dump())
    require_offline(config, offline)
    validate_model_environment(config)
    started = time.perf_counter()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    output = Path(resume) if resume else Path(config.output_dir) / stamp
    if not resume:
        output.mkdir(parents=True, exist_ok=False)
    elif not (output / "identity.json").is_file():
        raise ValueError("Resume folder has no saved identity")
    progress = Progress(output / "progress.log")
    progress.log(f"{'Lauf fortsetzen' if resume else 'Lauf starten'}: {output.name}; Verfahren: {', '.join(config.methods)}")
    progress.log(f"Eingabe: {folder.resolve()}; Ergebnisse: {output.resolve()}")
    ocr, ocr_error = None, None
    if config.pdf.auto_orient or any(method in ("ocr_raw", "ocr_rules", "ocr_llm") for method in config.methods):
        try:
            with progress.activity("Lokale OCR für Ausrichtung bzw. Textextraktion initialisieren"):
                ocr = OCR(config)
        except (OSError, RuntimeError) as exc:
            ocr_error = str(exc)
            progress.log(f"OCR nicht verfügbar: {exc}; VLM kann weiterhin Seitenbilder verarbeiten")
    else:
        progress.log("VLM-Direktextraktion: alle Eingabeseiten ohne OCR-Voranalyse verarbeiten")
    if resume and manifest_path is None:
        manifest_path = Path(read_json(output / "identity.json")["source_manifest"])
    if manifest_path:
        with progress.activity("Vorhandenes Seitenmanifest, Eingaben und Bilder prüfen"):
            manifest = validate_manifest(manifest_path, folder, config, progress=progress)
    else:
        options = dict(document_sample=document_sample) if document_sample is not None else {}
        manifest = prepare(folder, config, output / "prepared", ocr, progress=progress, **options)
        manifest_path = output / "prepared/manifest.json"
    progress.log(f"Eingabeseiten: {len(manifest['pages'])}; "
                 f"{sum(p['include'] for p in manifest['pages'])} zur Extraktion enthalten")
    if scope == "curated" and not manifest.get("curated"):
        raise ValueError("Curated evaluation requires manually reviewed manifest with curated=true")
    if split != "all" and any(p.get("split") not in ("development", "validation", "test") for p in manifest["pages"]):
        raise ValueError("--split requires development/validation/test annotations on every manifest page")
    progress.log("Modellverfügbarkeit und Laufidentität prüfen")
    identities = {}
    for method in config.methods:
        if method in STRUCTURE_METHODS or method == "ocr_vlm":
            from .structure import structure_identity

            try:
                identities["hybrid_paddle" if method == "ocr_vlm" else method] = structure_identity(method, config)
            except (Unavailable, ValueError) as exc:
                identities[method] = {"unavailable": str(exc)}
        if method in config.models:
            try:
                identities[method] = model_identity(config.models[method])
            except Unavailable as exc:
                identities[method] = {"unavailable": str(exc)}
    unlimited_spec = config.models.get("unlimited_ocr")
    assignment_methods = [method for method in config.methods if (
        method == "unlimited_ocr" and unlimited_spec and unlimited_spec.options.get("extraction") == "llm") or (
        method in STRUCTURE_METHODS and structure_settings(config, method).extraction == "llm")]
    if assignment_methods:
        try:
            identities["ocr_assignment_llm"] = model_identity(config.models["ocr_llm"])
        except Unavailable as exc:
            identities["ocr_assignment_llm"] = {"unavailable": str(exc)}
    vlm_assist_methods = [
        method
        for method in config.methods
        if method == "docling" and "docling" in config.structures and structure_settings(config, method).vlm_assist
    ]
    if vlm_assist_methods:
        try:
            identities["docling_vlm_assist"] = model_identity(config.models["vlm"])
        except Unavailable as exc:
            identities["docling_vlm_assist"] = {"unavailable": str(exc)}
    if config.signature.backend in ("local_vlm", "vlm") and "vlm" in config.models:
        try:
            identities["signature_vlm"] = model_identity(config.models["vlm"])
        except Unavailable as exc:
            identities["signature_vlm"] = {"unavailable": str(exc)}
    code = {str(p.name): file_hash(p) for p in Path(__file__).parent.glob("*.py")}
    identity = digest(
        {
            "input_config": run_identity(config, manifest, identities),
            "code": code,
            "prompt": PROMPT_VERSION,
            "lock": file_hash(Path("uv.lock")),
            "ocr": ocr.identity if ocr else ocr_error,
            "scope": scope,
            "split": split,
            "ground_truth": file_hash(truth_path) if truth_path else None,
            "packages": package_versions(),
        }
    )
    if resume and read_json(output / "identity.json")["fingerprint"] != identity:
        raise ValueError("Resume rejected: inputs, config, code, environment, model, OCR or truth changed")
    run_id = output.name
    write_json(
        output / "identity.json",
        {
            "fingerprint": identity,
            "source_manifest": str(manifest_path.resolve()),
            "models": identities,
            "prompt_version": PROMPT_VERSION,
            "scope": scope,
            "split": split,
        },
    )
    (output / "config.yaml").write_text(
        yaml.safe_dump(config.model_dump(), allow_unicode=True), encoding="utf-8"
    )
    with progress.activity("Hardware, CUDA und Paketversionen erfassen"):
        write_json(output / "environment.json", environment(config))
    manifest_snapshot = copy.deepcopy(manifest)
    manifest_snapshot["source_manifest"] = str(manifest_path.resolve())
    for page in manifest_snapshot["pages"]:
        if page["status"] == "ready":
            page["image"] = str((manifest_path.parent / page["image"]).resolve())
    write_json(output / "manifest.json", manifest_snapshot)
    prompts = extraction_prompt_snapshot()
    prompts.update(signature_prompt_version=SIGNATURE_PROMPT_VERSION, signature_system=SIGNATURE_SYSTEM,
                   signature_location_system=LOCATION_SYSTEM,
                   signature_location_response_schema=SignatureLocations.model_json_schema(),
                   signature_response_schema=SignatureResponse.model_json_schema())
    prompts["component_sha256"].update({key:digest(value) for key,value in prompts.items()
                                       if key.startswith("signature_")})
    write_json(output / "prompts.json", prompts)
    page_dir = output / "pages"
    page_dir.mkdir(exist_ok=True)
    # Apply only explicit manual correction to the already metadata/OSD-oriented image.
    prepared_pages = []
    image_preparation_start = time.perf_counter()
    for index, original in enumerate(manifest["pages"], 1):
        progress.log(f"Laufbilder vorbereiten [{index}/{len(manifest['pages'])}]: "
                     f"{Path(original['source_path']).name}, PDF-Seite {original['page_number']}")
        page = dict(original)
        if split != "all" and page["split"] != split:
            page["include"] = False
        if page["status"] == "ready":
            source = manifest_path.parent / page["image"]
            with Image.open(source) as image:
                transformed = image.rotate(-page.get("curation_rotation_clockwise", 0), expand=True)
                target = page_dir / f"{page['page_id']}.png"
                transformed.save(target)
                transformed.close()
            page["run_image"] = str(target)
            page["run_image_sha256"] = file_hash(target)
        prepared_pages.append(page)
    write_json(output / "effective_pages.json", prepared_pages)
    image_preparation_seconds = time.perf_counter() - image_preparation_start
    truths = load_truth(truth_path, manifest, split, scope) if truth_path else None
    document_page_counts = Counter(p["document_id"] for p in prepared_pages)
    results, summaries, errors, metrics = {}, {}, list(manifest["errors"]), {}
    evaluation_details = {}
    if resume and (output / "errors.jsonl").is_file():
        errors.extend(read_jsonl(output / "errors.jsonl"))
    for method_index, method in enumerate(config.methods, 1):
        selected_pages = [p for p in prepared_pages if p["include"]]
        document_positions = {}
        for page in selected_pages:
            document_positions.setdefault(page["document_id"], len(document_positions))
        selected_pages.sort(key=lambda p: (document_positions[p["document_id"]], p["page_number"]))
        progress.log(f"Verfahren [{method_index}/{len(config.methods)}]: {method}; {len(selected_pages)} Seiten")
        method_dir = output / method
        method_dir.mkdir(exist_ok=True)
        checkpoint_path = method_dir / "checkpoint.jsonl"
        history_path = method_dir / "attempts.jsonl"
        history = (
            [PageResult.model_validate_json(json.dumps(r)) for r in read_jsonl(history_path)]
            if resume and history_path.is_file()
            else []
        )
        cached = {}
        if resume and checkpoint_path.is_file():
            cached = {
                p.page_id: p
                for p in [PageResult.model_validate_json(json.dumps(r)) for r in read_jsonl(checkpoint_path)]
                if p.status == "success"
            }
        page_results, raw_records = [], []
        name_orders = DocumentNameOrders()
        text_layouts = {}
        rules_layouts = {}
        signature_layouts = {}
        unavailable = ocr_error if method in ("ocr_raw", "ocr_rules", "ocr_llm") else None
        model, resource = None, {"load_failed": False}
        prior_resource = (
            read_json(method_dir / "resources.json")
            if resume and (method_dir / "resources.json").is_file()
            else {}
        )
        method_start = time.perf_counter()
        with MemoryMonitor() as memory:
            hybrid_records, hybrid_resource = {}, {}
            if method == "ocr_vlm":
                from .hybrid import prepare_hints
                from .structure import StructureModel

                hybrid_records, hybrid_resource = prepare_hints(config, selected_pages, output, progress,
                    lambda: StructureModel("paddle_llm", config, progress=progress))
                resource["hybrid_ocr_model"] = hybrid_resource
                if hybrid_records and all("error" in value for value in hybrid_records.values()):
                    unavailable = "Paddle-OCR-Belege für ocr_vlm nicht verfügbar"
            try:
                needs_model = method not in ("ocr_raw", "ocr_rules") and any(
                    p["include"] and p["status"] == "ready" and p["page_id"] not in cached
                    for p in prepared_pages
                )
                if needs_model and not unavailable:
                    if method not in config.models and method not in STRUCTURE_METHODS:
                        unavailable = "No model configuration for method"
                    else:
                        load_attempt_start = time.perf_counter()
                        try:
                            model = create_model(method, config, progress=progress, local_class=LocalModel)
                        except Unavailable as exc:
                            unavailable = str(exc)
                        except Exception as exc:
                            unavailable = f"Model load failed: {type(exc).__name__}: {exc}"
                            resource["load_failed"] = True
                        resource["load_attempt_wall_seconds"] = time.perf_counter() - load_attempt_start
                elif method not in ("ocr_raw", "ocr_rules") and not needs_model:
                    progress.log(f"{method}: kein Modellladen nötig; keine offenen verarbeitbaren Seiten")
                if unavailable:
                    progress.log(f"{method}: nicht verfügbar: {unavailable}")
                for page_index, page in enumerate(selected_pages, 1):
                    label = (f"{method} [{page_index}/{len(selected_pages)}]: "
                             f"{Path(page['source_path']).name}, PDF-Seite {page['page_number']}")
                    progress.log(label + "; Verarbeitung starten")
                    if page["page_id"] in cached:
                        page_results.append(cached[page["page_id"]])
                        previous_raw = read_json(method_dir / f"raw-{page['page_id']}.json")
                        if model is not None and hasattr(model, "restore_mapping"):
                            model.restore_mapping(page, previous_raw)
                        name_orders.restore(cached[page["page_id"]], previous_raw)
                        layout = previous_raw.get("ocr_layout_analysis", {})
                        if layout:
                            text_layouts[page["document_id"]] = layout
                        if previous_raw.get("rules_column_context"):
                            rules_layouts[page["document_id"]] = previous_raw["rules_column_context"]
                        if previous_raw.get("signature_column_context"):
                            signature_layouts[page["document_id"]] = previous_raw["signature_column_context"]
                        progress.log(label + "; erfolgreiches Ergebnis aus vorherigem Lauf übernommen")
                        continue
                    result = PageResult(
                        run_id=run_id,
                        document_id=page["document_id"],
                        page_number=page["page_number"],
                        page_id=page["page_id"],
                        method_id=method,
                        status="failed",
                        output_kind=("ocr_text" if method == "ocr_raw" or (method == "unlimited_ocr" and
                                     config.models[method].options.get("extraction", "none") == "none") else "structured"),
                    )
                    raw = {"page_id": page["page_id"], "method_id": method,
                           "run_image_sha256": page.get("run_image_sha256")}
                    page_start = time.perf_counter()
                    try:
                        if page["status"] != "ready":
                            raise ValueError("Page rendering failed: " + " | ".join(page["reasons"]))
                        if unavailable:
                            result.status = "failed" if resource.get("load_failed") else "unavailable"
                            result.error = unavailable
                        else:
                            with Image.open(page["run_image"]) as loaded:
                                image = loaded.convert("RGB")
                            try:
                                if method in ("ocr_raw", "ocr_rules", "ocr_llm"):
                                    lookup_start = time.perf_counter()
                                    with progress.activity("OCR für die Extraktion"):
                                        options = {} if method == "ocr_raw" or config.ocr.source == "ocr" else {
                                            "embedded_words": page.get("embedded_words"),
                                            "rotation_clockwise": (page.get("additional_rotation_clockwise", 0) + page.get("curation_rotation_clockwise", 0)) % 360,
                                        }
                                        data = ocr.recognize(image, page["run_image_sha256"], **options)
                                    progress.log("OCR aus Cache übernommen" if data["cache_hit"] else "OCR neu berechnet")
                                    result.timings["ocr_lookup_wall_seconds"] = (
                                        time.perf_counter() - lookup_start
                                    )
                                    result.timings["ocr_charged_seconds"] = data["elapsed_seconds"]
                                    result.timings["ocr_cache_hit"] = float(data["cache_hit"])
                                    raw["ocr"] = data
                                if method == "ocr_raw":
                                    result.page_text = raw_transcript(data)
                                    result.status = "success"
                                    result.parse_status = "not_attempted"
                                    result.review_notes.append("Tesseract-Rohtext; keine Feldzuordnung oder Unterschriftenprüfung")
                                elif method in STRUCTURE_METHODS:
                                    participants, response, status, elapsed = model.extract_page(image, page)
                                    raw["structure"] = response
                                    raw["responses"] = [{"raw_response": response["markdown"], "parse_status": "valid"}]
                                    result.participants, result.status = participants, status
                                    result.page_text = response["plain_text"]
                                    result.parse_status = "valid"
                                    result.review_notes.extend(response["review_notes"])
                                    result.calls = int(not response.get("cache_hit"))
                                    result.timings["model_extraction_seconds"] = elapsed
                                    result.timings["structure_cache_hit"] = float(response.get("cache_hit", False))
                                    result.timings["structure_recognition_charged_seconds"] = response.get("recognition_seconds", elapsed)
                                    result.timings["structure_cache_restore_seconds"] = response.get("recognition_seconds", 0.0) if response.get("cache_hit") else 0.0
                                    if method == "docling" and structure_settings(config, method).extraction == "table":
                                        filter_page_people(result, raw)
                                elif method == "unlimited_ocr":
                                    participants, responses, status, elapsed = model.extract(image)
                                    response = responses[0]
                                    raw["responses"] = [{key: response[key] for key in
                                        ("raw_response", "parse_status", "output_kind", "output_tokens", "output_budget_reached")}]
                                    raw["unlimited_ocr"] = {key: value for key, value in response.items() if key != "raw_response"}
                                    result.participants, result.status = participants, status
                                    result.output_kind = response["output_kind"]
                                    result.page_text = response["plain_text"]
                                    result.parse_status = response["parse_status"]
                                    result.review_notes.extend(response.get("review_notes", []))
                                    result.calls = 1
                                    result.timings["model_extraction_seconds"] = elapsed
                                    result.timings.update(response.get("timings", {}))
                                    if response.get("output_budget_reached"):
                                        result.review_notes.append("OCR-Ausgabe am Tokenlimit abgeschnitten; Rohtext erhalten")
                                elif method == "ocr_rules":
                                    progress.log("Tabellenzeilen, Felder und Unterschriftsfelder mit Regeln auswerten")
                                    participants, notes, timings, rules_ctx = extract_rules_with_context(
                                        image, data, config, rules_layouts.get(page["document_id"])
                                    )
                                    if rules_ctx:
                                        rules_layouts[page["document_id"]] = rules_ctx
                                        raw["rules_column_context"] = rules_ctx
                                    result.participants, result.review_notes = participants, notes
                                    result.timings.update(timings)
                                    result.parse_status = "valid"
                                    result.status = "partial" if notes and not participants else "success"
                                else:
                                    model.document_name_order_context = name_orders.context(page["document_id"])
                                    analysis_data = with_table_columns(data, image, text_layouts.get(page["document_id"]),
                                        document_id=page["document_id"], page_number=page["page_number"],
                                        row_policy=config.models[method].ocr_row_selection) if method == "ocr_llm" else None
                                    if method == "ocr_vlm":
                                        hybrid_record = hybrid_records.get(page["page_id"], {})
                                        if "hints" not in hybrid_record:
                                            raise Unavailable("Paddle-OCR für diese Hybridseite nicht verfügbar; kein VLM-only-Ersatz")
                                        raw["structure"] = hybrid_record["structure"]
                                        raw["hybrid_ocr"] = {key: value for key, value in hybrid_record.items() if key not in ("structure", "hints")}
                                        result.timings["hybrid_ocr_charged_seconds"] = hybrid_record.get("charged_seconds") or 0.0
                                        result.timings["hybrid_ocr_cache_hit"] = float(hybrid_record["cache_hit"])
                                        analysis_data = hybrid_record
                                    if method == "ocr_llm" and analysis_data is not None:
                                        raw["ocr_layout_analysis"] = {key: analysis_data[key] for key in
                                            ("physical_columns", "text_rows", "name_column_hint", "inherited_name_column", "context_rows",
                                             "column_mapping", "column_mapping_context", "mapping_provenance")}
                                        raw["ocr_layout_analysis"].update({key: analysis_data[key] for key in
                                            ("selection_diagnostics", "unassigned_word_ids", "all_text_rows", "row_selection_policy")})
                                        text_layouts[page["document_id"]] = raw["ocr_layout_analysis"]
                                    if method in VISION_METHODS:
                                        model.document_page_context = dict(
                                            document_id=page["document_id"],
                                            page_number=page["page_number"],
                                            page_count=document_page_counts.get(page["document_id"]),
                                        )
                                    participants, responses, status, elapsed = model.extract(
                                        image, analysis_data
                                    )
                                    raw["responses"] = responses
                                    result.calls = len(responses) + sum(bool(r.get("name_order_stage")) for r in responses)
                                    result.participants, result.status = participants, status
                                    result.review_notes.extend(
                                        note for response in responses for note in response.get("review_notes", [])
                                    )
                                    texts = [r["page_text"] for r in responses if r.get("page_text") is not None]
                                    result.page_text = "\n\n".join(texts) if texts else None
                                    result.text_fallback = any(r.get("text_fallback", False) for r in responses)
                                    if result.text_fallback:
                                        result.review_notes.append(
                                            "Keine Teilnehmer in mindestens einem Bildabschnitt erkannt; "
                                            "Seitentext als Fallback erhalten. Manuell prüfen."
                                        )
                                    response_errors = [r["error"] for r in responses if r.get("error")]
                                    result.error = " | ".join(response_errors) if response_errors else None
                                    result.parse_status = (
                                        "invalid"
                                        if any(r["parse_status"] != "valid" for r in responses)
                                        else "valid"
                                    )
                                    if not any(r["parse_status"] == "invalid" for r in responses):
                                        result.parse_status = (
                                            "valid"
                                            if any(r["parse_status"] == "valid" for r in responses)
                                            else "not_attempted"
                                        )
                                    result.timings["model_extraction_seconds"] = elapsed
                                    name_orders.apply(result, raw)
                                    name_audit = raw.get("document_name_order", {})
                                    if name_audit.get("decision"):
                                        progress.log(f"{method}: dokumentweite Namensreihenfolge {name_audit['decision']['order']}; "
                                                     f"festgelegt auf PDF-Seite {name_audit['origin_page']}")
                                    filter_page_people(result, raw)
                                    participants = result.participants
                                    if method in VISION_METHODS:
                                        result.review_notes.append(
                                            "Signaturpräsenz im Gesamtbild durch VLM beurteilt; "
                                            "zusätzliche Detailprüfung und Laufzeit separat protokolliert"
                                        )
                                        if config.signature.backend in ("local_vlm", "vlm") and participants:
                                            if ocr is not None and config.signature.use_ocr_positions:
                                                position_start = time.perf_counter()
                                                try:
                                                    raw["signature_ocr"] = ocr.recognize(image, page["run_image_sha256"])
                                                except Exception:
                                                    result.review_notes.append("OCR-Positionsbelege fehlen; VLM-Lokalisierung verwenden")
                                                lookup_elapsed = time.perf_counter() - position_start
                                                result.timings["signature_ocr_lookup_wall_seconds"] = lookup_elapsed
                                                result.timings["signature_seconds"] = raw.get("signature_ocr", {}).get("elapsed_seconds", lookup_elapsed)
                                            signature_details(result, raw, image, model, config, method_dir,
                                                              signature_layouts.get(result.document_id))
                                            signature_layouts[result.document_id] = raw.get("signature_column_context", {})
                            finally:
                                image.close()
                    except Unavailable as exc:
                        result.error, result.status = str(exc), "unavailable"
                    except Exception as exc:
                        result.error = f"{type(exc).__name__}: {exc}"
                        result.status = "failed"
                    if method == "ocr_rules":
                        filter_page_people(result, raw)
                    if method in ("ocr_rules", "ocr_llm") and not result.participants and "ocr" in raw:
                        result.page_text = readable_text(raw["ocr"])
                        result.text_fallback = True
                        result.review_notes.append(
                            "Keine Teilnehmer strukturiert erkannt; vorhandener OCR-Text als Fallback erhalten. "
                            "Manuell prüfen. OCR kann handschriftliche oder schlecht lesbare Inhalte übersehen."
                        )
                        progress.log(label + "; OCR-Text als Fallback gesichert")
                    if result.error:
                        progress.log(label + "; Fehler; Details in den lokalen Rohdaten")
                    result.timings["page_wall_seconds"] = time.perf_counter() - page_start
                    measured_stages = sum(
                        value
                        for key, value in result.timings.items()
                        if key
                        in (
                            "ocr_lookup_wall_seconds",
                            "structure_seconds",
                            "signature_seconds",
                            "model_extraction_seconds",
                        )
                    )
                    result.timings["page_overhead_seconds"] = max(
                        0.0, result.timings["page_wall_seconds"] - measured_stages
                    )
                    result = PageResult.model_validate_json(result.model_dump_json())
                    raw.update(parse_status=result.parse_status, status=result.status, error=result.error)
                    write_json(method_dir / f"raw-{page['page_id']}.json", raw)
                    attempt_number = 1 + sum(r.page_id == page["page_id"] for r in history)
                    write_json(method_dir / "attempts" / f"raw-{page['page_id']}-{attempt_number}.json", raw)
                    history.append(result)
                    write_jsonl(history_path, [r.model_dump() for r in history])
                    page_results.append(result)
                    write_jsonl(checkpoint_path, [r.model_dump() for r in page_results])
                    progress.log(
                        f"{label}; Status={result.status}, JSON={result.parse_status}, "
                        f"{len(result.participants)} Einträge, {result.timings['page_wall_seconds']:.1f}s; "
                        f"Ergebnis gesichert ({page_index / len(selected_pages):.0%})"
                    )
                    if result.error:
                        errors.append({"method": method, "page_id": page["page_id"], "reason": result.error})
                if model:
                    if method in VISION_METHODS and config.models[method].reread_uncertain_crops:
                        from .crop_reread import reread_page_crops
                        from .field_signals import flag_document_user_id_duplicates, flag_field_formats

                        for r in page_results:
                            flag_field_formats(r)
                        flag_document_user_id_duplicates(page_results)
                        for r in page_results:
                            if r.output_kind != "structured" or not r.participants:
                                continue
                            raw_path = method_dir / f"raw-{r.page_id}.json"
                            raw_page = read_json(raw_path) if raw_path.is_file() else {}
                            if "crop_rereads" in raw_page:
                                continue
                            prepared = next(p for p in selected_pages if p["page_id"] == r.page_id)
                            if not prepared.get("run_image") or not Path(prepared["run_image"]).is_file():
                                continue
                            reread_start = time.perf_counter()
                            with Image.open(prepared["run_image"]) as source:
                                with source.convert("RGB") as rgb:
                                    entries = reread_page_crops(r, rgb, raw_page, model)
                            reread_elapsed = time.perf_counter() - reread_start
                            if entries:
                                r.calls += sum(1 for e in entries if e.get("status") != "skipped")
                                r.timings["crop_reread_seconds"] = reread_elapsed
                                r.timings["page_wall_seconds"] = r.timings.get("page_wall_seconds", 0) + reread_elapsed
                                raw_page["status"] = r.status
                                matching = [i for i, attempt in enumerate(history) if attempt.page_id == r.page_id]
                                if matching:
                                    history[matching[-1]] = r
                            write_json(raw_path, raw_page)
                        write_jsonl(history_path, [row.model_dump() for row in history])
                        write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])
                    resource.update(model.resources())
                    if method in STRUCTURE_METHODS:
                        resource["recognition_calls"] = resource.get("calls", 0)
            finally:
                if model:
                    with progress.activity(f"{method}: Modell entladen und GPU-Speicher freigeben"):
                        model.close()
                gc.collect()
            # OCR methods finish/unload their extraction model before loading the shared signature VLM.
            # No participant values or assignments are transferred between extraction methods.
            if method in assignment_methods:
                from .unlimited_assignment import assign_pages

                def persist_assignment():
                    for result in page_results:
                        matching = [i for i, attempt in enumerate(history) if attempt.page_id == result.page_id]
                        if matching:
                            history[matching[-1]] = result
                    write_jsonl(history_path, [row.model_dump() for row in history])
                    write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])

                assignment_resource = assign_pages(
                    page_results, method_dir, config, progress,
                    lambda: create_model("ocr_llm", config, progress=progress, local_class=LocalModel),
                    persist_assignment, method=method,
                )
                resource["assignment_model"] = assignment_resource
                for key in ("load_seconds", "load_attempt_wall_seconds", "warmup_seconds", "warmup_calls"):
                    resource[key] = resource.get(key, 0) + assignment_resource.get(key, 0)
                for key in ("peak_gpu_allocated_bytes", "peak_gpu_reserved_bytes"):
                    resource[key] = max(resource.get(key) or 0, assignment_resource.get(key) or 0)
                errors.extend(dict(method=method, page_id=page.page_id, reason=page.error)
                              for page in page_results if page.error)
            if method in vlm_assist_methods:
                from .hybrid import assist_docling_pages

                def persist_vlm_assist():
                    for result in page_results:
                        matching = [i for i, attempt in enumerate(history) if attempt.page_id == result.page_id]
                        if matching:
                            history[matching[-1]] = result
                    write_jsonl(history_path, [row.model_dump() for row in history])
                    write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])

                vlm_assist_resource = assist_docling_pages(
                    page_results,
                    selected_pages,
                    method_dir,
                    config,
                    progress,
                    lambda: create_model(
                        "ocr_vlm" if "ocr_vlm" in config.models else "vlm",
                        config,
                        progress=progress,
                        local_class=LocalModel,
                    ),
                    persist_vlm_assist,
                )
                resource["vlm_assist_model"] = vlm_assist_resource
                for key in ("load_seconds", "load_attempt_wall_seconds", "warmup_seconds", "warmup_calls"):
                    resource[key] = resource.get(key, 0) + vlm_assist_resource.get(key, 0)
                for key in ("peak_gpu_allocated_bytes", "peak_gpu_reserved_bytes"):
                    resource[key] = max(resource.get(key) or 0, vlm_assist_resource.get(key) or 0)
                errors.extend(
                    dict(method=method, page_id=page.page_id, reason=page.error)
                    for page in page_results
                    if page.error
                )
            # All structured methods use their OWN rows and saved table evidence.
            # This inexpensive image check never transcribes signature marks or reruns OCR.
            cell_contexts = {}
            for result in page_results:
                raw_path = method_dir / f"raw-{result.page_id}.json"
                raw = read_json(raw_path)
                if "signature_cell_checks" in raw:
                    cell_contexts[result.document_id] = raw.get("signature_column_context", {})
                    continue
                if result.output_kind != "structured":
                    continue
                prepared = next(p for p in selected_pages if p["page_id"] == result.page_id)
                if not prepared.get("run_image") or not Path(prepared["run_image"]).is_file():
                    continue
                cell_start = time.perf_counter()
                try:
                    with Image.open(prepared["run_image"]) as image:
                        cell_contexts[result.document_id] = inspect_signature_cells(
                            result.participants, image, raw, config, cell_contexts.get(result.document_id),
                            document_id=result.document_id, page_number=result.page_number)
                except Exception as exc:
                    raw["signature_stage_error"] = f"{type(exc).__name__}: {exc}"
                    for person in result.participants:
                        person.signature_present, person.signature_state = None, "uncertain"
                        person.signature_method = "opencv_cells"
                    result.review_notes.append("Signaturzellenprüfung fehlgeschlagen; Status unbekannt, manuell prüfen")
                elapsed = time.perf_counter() - cell_start
                result.timings["signature_seconds"] = result.timings.get("signature_seconds", 0) + elapsed
                result.timings["page_wall_seconds"] += elapsed
                write_json(raw_path, raw)
                matching = [i for i, attempt in enumerate(history) if attempt.page_id == result.page_id]
                if matching:
                    history[matching[-1]] = result
            write_jsonl(history_path, [row.model_dump() for row in history])
            write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])
            if method not in VISION_METHODS and config.signature.backend in ("local_vlm", "vlm"):
                pending = [page for page in page_results if page.participants and not
                           read_json(method_dir / f"raw-{page.page_id}.json").get("signature_checks") and any(
                               r.get("cells") and r.get("row_basis") in ("measured_grid_lines", "explicit_row_box")
                               for r in read_json(method_dir / f"raw-{page.page_id}.json").get("signature_cell_checks", []))]
                signature_model = None
                signature_load_start = time.perf_counter()
                try:
                    if pending:
                        progress.log(f"{method}: separates VLM für Unterschriften initialisieren; "
                                     f"{len(pending)} Seiten mit Teilnehmenden")
                        signature_model = create_model("vlm", config, progress=progress, local_class=LocalModel)
                        resource["signature_load_attempt_wall_seconds"] = time.perf_counter() - signature_load_start
                    for result in pending:
                        page = next(page for page in selected_pages if page["page_id"] == result.page_id)
                        raw_path = method_dir / f"raw-{result.page_id}.json"
                        raw = read_json(raw_path)
                        detail_start = time.perf_counter()
                        try:
                            with Image.open(page["run_image"]) as source:
                                with source.convert("RGB") as image:
                                    signature_details(result, raw, image, signature_model, config, method_dir)
                        except Exception as exc:
                            raw["signature_stage_error"] = f"{type(exc).__name__}: {exc}"
                            result.review_notes.append("Signaturprüfung dieser Seite fehlgeschlagen; Teilnehmer bleiben erhalten")
                            if result.status == "success":
                                result.status = "partial"
                        result.timings["page_wall_seconds"] += time.perf_counter() - detail_start
                        raw["status"] = result.status
                        write_json(raw_path, raw)
                        last_attempt = max(i for i, attempt in enumerate(history) if attempt.page_id == result.page_id)
                        history[last_attempt] = result
                        write_jsonl(history_path, [row.model_dump() for row in history])
                        write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])
                    if signature_model:
                        resource["signature_model"] = signature_model.resources()
                        resource["warmup_calls"] = resource.get("warmup_calls", 0) + resource["signature_model"].get("warmup_calls", 0)
                        peak = resource["signature_model"].get("peak_gpu_allocated_bytes")
                        if peak is not None:
                            resource["peak_gpu_allocated_bytes"] = max(resource.get("peak_gpu_allocated_bytes") or 0, peak)
                except Exception as exc:
                    resource.setdefault("signature_load_attempt_wall_seconds", time.perf_counter() - signature_load_start)
                    for result in pending:
                        result.review_notes.append(f"Signaturprüfung nicht verfügbar: {type(exc).__name__}")
                        if result.status == "success":
                            result.status = "partial"
                    progress.log(f"{method}: Signaturprüfung nicht abgeschlossen ({type(exc).__name__}); Teilnehmer bleiben erhalten")
                finally:
                    if signature_model:
                        signature_model.close()
                    for result in pending:
                        matches = [i for i, attempt in enumerate(history) if attempt.page_id == result.page_id]
                        if matches:
                            history[matches[-1]] = result
                    write_jsonl(history_path, [row.model_dump() for row in history])
                    write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])
                    gc.collect()
        if method in ("ocr_llm", *VISION_METHODS):
            name_orders.finalize(page_results, method_dir)
            for result in page_results:
                matches = [i for i, attempt in enumerate(history) if attempt.page_id == result.page_id]
                if matches:
                    history[matches[-1]] = result
            write_jsonl(history_path, [row.model_dump() for row in history])
            write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])
        elif method in ("docling", "ocr_rules"):
            from .field_signals import flag_document_user_id_duplicates, flag_field_formats

            raw_by_page = {}
            for result in page_results:
                flag_field_formats(result)
                raw_path = method_dir / f"raw-{result.page_id}.json"
                if raw_path.is_file():
                    raw_by_page[result.page_id] = read_json(raw_path)
            flag_document_user_id_duplicates(page_results, raw_by_page_id=raw_by_page)
            for result in page_results:
                raw_path = method_dir / f"raw-{result.page_id}.json"
                if result.page_id in raw_by_page:
                    raw_by_page[result.page_id]["status"] = result.status
                    write_json(raw_path, raw_by_page[result.page_id])
                matches = [i for i, attempt in enumerate(history) if attempt.page_id == result.page_id]
                if matches:
                    history[matches[-1]] = result
            write_jsonl(history_path, [row.model_dump() for row in history])
            write_jsonl(checkpoint_path, [row.model_dump() for row in page_results])
        for key in ("load_seconds", "warmup_seconds", "warmup_calls", "load_attempt_wall_seconds",
                    "signature_load_attempt_wall_seconds", "http_model_requests", "oauth_token_requests"):
            resource[key] = resource.get(key, 0) + prior_resource.get(key, 0)
        for key in ("peak_gpu_allocated_bytes", "peak_gpu_reserved_bytes"):
            values = [v for v in (resource.get(key), prior_resource.get(key)) if v is not None]
            resource[key] = max(values) if values else None
        resource = {**prior_resource, **resource}
        for key in ("peak_gpu_allocated_bytes", "peak_gpu_reserved_bytes"):
            if resource.get("hybrid_ocr_model", {}).get(key) is not None:
                resource[key] = max(resource.get(key) or 0, resource["hybrid_ocr_model"][key])
        resource["calls"] = sum(r.calls for r in history)
        if resource.get("load_failed"):
            resource["load_seconds"] = max(resource["load_seconds"], resource["load_attempt_wall_seconds"])
        for page in page_results:
            raw_path = method_dir / f"raw-{page.page_id}.json"
            if raw_path.exists():
                raw_record = read_json(raw_path)
                if "ocr" in raw_record or "structure" in raw_record:
                    from .ocr_observations import audit

                    raw_record["ocr_observation_audit"] = audit(raw_record, page)
                    write_json(raw_path, raw_record)
                raw_records.append(raw_record)
        write_jsonl(method_dir / "raw.jsonl", raw_records)
        write_jsonl(method_dir / "extractions.jsonl", [r.model_dump() for r in page_results])
        timing_rows = [dict(page_id=r.page_id, status=r.status, **r.timings) for r in page_results]
        write_csv(method_dir / "timings.csv", timing_rows)
        document_times = {}
        for page in page_results:
            entry = document_times.setdefault(page.document_id, dict(document_id=page.document_id, pages=0,
                                             page_processing_seconds=0.0))
            entry["pages"] += 1
            entry["page_processing_seconds"] += page.timings.get("page_wall_seconds", 0.0)
        write_csv(method_dir / "document_timings.csv", list(document_times.values()))
        write_json(
            method_dir / "resources.json",
            dict(
                resource,
                peak_ram_rss_bytes=memory.peak,
                ram_scope="sampled 100ms process + children RSS, shared pages may be counted twice",
            ),
        )
        extraction_charge = sum(
            sum(
                v
                for k, v in r.timings.items()
                if k
                in (
                    "structure_seconds",
                    "vlm_assist_seconds",
                    "crop_reread_seconds",
                    "signature_seconds",
                    "model_extraction_seconds",
                    "assignment_seconds",
                    "hybrid_ocr_charged_seconds",
                    "structure_cache_restore_seconds",
                    "page_overhead_seconds",
                )
            )
            for r in history
        )
        seen_ocr_pages = set()
        for attempt in history:
            if attempt.page_id not in seen_ocr_pages:
                extraction_charge += attempt.timings.get("ocr_charged_seconds", 0.0)
                seen_ocr_pages.add(attempt.page_id)
            else:
                extraction_charge += attempt.timings.get("ocr_lookup_wall_seconds", 0.0)
        preparation_charge = (
            manifest["preparation_seconds"] if scope == "end-to-end" else 0.0
        ) + image_preparation_seconds
        full_charge = (preparation_charge + extraction_charge + resource.get("load_attempt_wall_seconds", 0.0)
                       + resource.get("signature_load_attempt_wall_seconds", 0.0))
        if method == "ocr_vlm":
            fresh = sum(record.get("charged_seconds") or 0.0 for record in hybrid_records.values() if not record.get("cache_hit"))
            full_charge += max(0.0, hybrid_resource.get("preparation_wall_seconds", 0.0) - fresh)
            if any(record.get("charged_seconds") is None and "hints" in record for record in hybrid_records.values()):
                full_charge = None
        valid_pages = sum(r.parse_status == "valid" or
                          r.output_kind == "ocr_text" and r.status == "success" for r in page_results)
        output_participants = [p for r in page_results for p in r.participants]
        unknown_fields = sum(
            getattr(p, field).state not in ("read", "empty")
            for p in output_participants
            for field in ("first_name", "last_name", "personnel_number", "department")
        )
        summaries[method] = {
            "output_kind": ("ocr_text" if method == "ocr_raw" or (method == "unlimited_ocr" and
                            config.models[method].options.get("extraction", "none") == "none") else "structured"),
            "status": aggregate_status(page_results),
            "selected_pages": len(page_results),
            "text_fallback_pages": sum(r.text_fallback for r in page_results),
            "valid_pages": valid_pages,
            "schema_failure_pages": sum(r.parse_status == "invalid" for r in page_results),
            "failed_pages": sum(r.status == "failed" for r in page_results),
            "unavailable_pages": sum(r.status == "unavailable" for r in page_results),
            "actual_method_wall_seconds": time.perf_counter() - method_start,
            "preprocessing_charged_seconds": preparation_charge,
            "extraction_charged_seconds": extraction_charge,
            "load_seconds": resource.get("load_seconds", 0.0),
            "warmup_seconds": resource.get("warmup_seconds", 0.0),
            "full_pipeline_charged_seconds": full_charge,
            "valid_pages_per_second": valid_pages / full_charge if full_charge and valid_pages else None,
            "peak_ram_rss_bytes": memory.peak,
            "peak_gpu_allocated_bytes": resource.get("peak_gpu_allocated_bytes"),
            "load_attempt_wall_seconds": resource["load_attempt_wall_seconds"],
            "output_text_fields": 4 * len(output_participants),
            "output_unknown_text_fields": unknown_fields,
            "output_signature_fields": len(output_participants),
            "signature_backend": "none" if method == "ocr_raw" else config.signature.backend,
            "signature_components": dict(
                native_extraction=(
                    ("Qwen3-VL page evidence" if config.models[method].backend == "local" else "API-VLM page evidence")
                    if method in VISION_METHODS
                    else "No signature decision from OCR text"
                ),
                common_stage=config.signature.backend,
                separate_vlm_detail_checks=config.signature.backend in ("local_vlm", "vlm"),
            ),
            "model_backend": (config.models[method].backend if method in config.models else
                              "local" if method in config.structures else "tesseract" if method == "ocr_raw" else "ocr_rules"),
            "assignment_backend": ("local_llm" if method in assignment_methods else
                                   "deterministic_headers_vlm_assist" if method in vlm_assist_methods else
                                   "deterministic_headers" if method == "docling" else None),
            "structure_backend": ("PP-StructureV3" if method in ("paddle_structure", "paddle_llm", "ocr_vlm") else
                                  "TableFormer" if method == "docling" else None),
            "models_required": [
                label
                for label in (
                    ([_model_label(config.models[method], identities.get(method))] if method in config.models else [])
                    + ([_model_label(config.models["ocr_llm"], identities.get("ocr_assignment_llm") or identities.get("ocr_llm"))] if method in assignment_methods else [])
                    + ([_model_label(config.models["vlm"], identities.get("docling_vlm_assist") or identities.get("vlm"))] if method in vlm_assist_methods else [])
                )
                if label
            ],
            "models_used": [
                label
                for label in (
                    ([_model_label(config.models[method], identities.get(method))] if method in config.models and not unavailable and not resource.get("load_failed") else [])
                    + ([_model_label(config.models["ocr_llm"], identities.get("ocr_assignment_llm") or identities.get("ocr_llm"))] if method in assignment_methods and resource.get("assignment_model", {}).get("status") != "unavailable" else [])
                    + ([_model_label(config.models["vlm"], identities.get("docling_vlm_assist") or identities.get("vlm"))] if method in vlm_assist_methods and resource.get("vlm_assist_model", {}).get("status") not in ("unavailable", "not_needed") else [])
                )
                if label
            ],
            "model_identity": identities.get(method),
            "inference_parameters": config.models[method].model_dump() if method in config.models else None,
            "ocr_cache_cost_basis": "Recorded recognition time is charged on cache hits; loading is measured per method",
            "hybrid_ocr_cache_pages": sum(record.get("cache_hit", False) for record in hybrid_records.values()),
            "signature_model_load_seconds": resource.get("signature_load_attempt_wall_seconds", 0.0),
            "output_unknown_signatures": sum(p.signature_present is None for p in output_participants),
            "generation_calls": (resource.get("assignment_model", {}).get("calls", 0) +
                                 resource.get("vlm_assist_model", {}).get("calls", 0) +
                                 resource.get("signature_model", {}).get("calls", 0) if method in STRUCTURE_METHODS else
                                 sum(r.calls for r in history)),
            "model_calls": sum(r.calls for r in history) + hybrid_resource.get("calls", 0),
            "ocr_inference_calls": (hybrid_resource.get("calls", 0) if method == "ocr_vlm" else
                                    resource.get("recognition_calls", 0) if method in STRUCTURE_METHODS else
                                    sum(int(not attempt.timings["ocr_cache_hit"]) for attempt in history if "ocr_cache_hit" in attempt.timings)),
            "warmup_calls": resource.get("warmup_calls", 0),
            "retries": len(history) - len({r.page_id for r in history}),
            "resume_reused_pages": sum(r.page_id in cached for r in page_results),
        }
        results[method] = page_results
        if summaries[method]["output_kind"] == "structured":
            from .document_export import export_documents

            summaries[method]["document_export"] = export_documents(
                output, method, page_results, prepared_pages, raw_records)
        progress.log(f"{method} abgeschlossen: {summaries[method]['status']}; "
                     f"{valid_pages}/{len(page_results)} Seiten mit gültiger Ausgabe, "
                     f"{len(output_participants)} Einträge; {summaries[method]['actual_method_wall_seconds']:.1f}s")
        if truths is not None and summaries[method]["output_kind"] == "structured":
            with progress.activity(f"{method}: Ergebnisse mit der Ground Truth vergleichen"):
                metrics[method], details = evaluate_groups(page_results, truths)
                evaluation_details[method] = details
            write_csv(method_dir / "evaluation_details.csv", details)
    if "vlm" in config.methods and "ocr_vlm" in config.methods:
        from .evaluation import normalized
        from .hybrid_evaluation import compare_fields, export_analysis

        analysis, paired = compare_fields(evaluation_details.get("vlm", []), evaluation_details.get("ocr_vlm", []),
            key_fields=("document_id", "page_number", "truth_index"), normalize=normalized)
        export_analysis(output, analysis, paired, summaries=summaries, source=output)
    write_json(output / "summary.json", summaries)
    write_jsonl(output / "errors.jsonl", errors)
    write_csv(
        output / "review_pages.csv",
        [
            dict(page_id=p["page_id"], page_number=p["page_number"], reasons=" | ".join(p["reasons"]))
            for p in manifest["pages"]
            if p["review_required"]
        ],
    )
    with progress.activity("HTML-Bericht und CSV-Ergebnisse erstellen"):
        report(output, summaries, results, metrics, manifest, cost_scenario(config))
    write_json(
        output / "run_timing.json",
        {
            "actual_run_wall_seconds": time.perf_counter() - started,
            "scope": scope,
            "resume": bool(resume),
            "quality_measured": truths is not None,
            "truth_pages_in_scope": len(truths) if truths is not None else None,
        },
    )
    print(f"Report: {(output / 'report.html').resolve()}", flush=True)
    progress.log(f"Lauf beendet nach {time.perf_counter() - started:.1f}s; Bericht: {(output / 'report.html').resolve()}")
    progress.log(f"Statusprotokoll: {(output / 'progress.log').resolve()}")
    return output, summaries
