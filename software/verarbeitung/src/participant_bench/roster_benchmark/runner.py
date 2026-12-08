"""Reuse the extraction runner sequentially, then compare frozen reference values in a separate step."""

from pathlib import Path

from ..config import Config
from ..config import load_config as load_extraction_config
from ..document_sampling import ask_selection, make_file_sample, make_sample, selected_inputs
from ..io import file_hash
from ..models import require_offline
from ..pdf import inventory
from ..runner import run as extract
from .config import reference_path, resolve
from .evaluation import evaluate_run, identify_course
from .references import read_reference


def preflight(config, base, input_override=None, reference_override=None):
    folder = input_override.resolve() if input_override else resolve(base, config.input_dir)
    if not folder.is_dir():
        raise ValueError("PDF-Eingabeordner fehlt")
    pdfs = sorted(path for path in folder.rglob("*") if path.is_file() and path.suffix.lower() == ".pdf")
    if not pdfs:
        raise ValueError("Keine PDFs im Eingabeordner; PDFs in testframework/eingabe_pdfs ablegen")
    reference = reference_path(config, base, reference_override)
    reference_hash = file_hash(reference)
    data = read_reference(reference, config.reference)
    if file_hash(reference) != reference_hash:
        raise ValueError("Referenzdatei wurde während des Einlesens geändert")
    known = {person.class_id for person in data.people}
    input_courses = {identify_course(str(path), known) for path in pdfs}
    common = known & input_courses
    if not common:
        raise ValueError("Keine gemeinsamen Schulungs-IDs: PDF-Dateiname muss zur Class ID der Referenz passen")
    overview = dict(input_pdfs=len(pdfs), reference_rows=len(data.people), reference_courses=len(known),
                    courses_compared=len(common), pdf_courses_without_reference=len(input_courses - known),
                    reference_courses_outside_input=len(known - input_courses),
                    merged_identical_reference_rows=sum(row["copies"] - 1 for row in data.duplicate_rows))
    return folder, reference, (data, reference_hash), overview


def run_benchmark(config, base: Path, *, input_override=None, reference_override=None, methods=None, resume=None,
                  allow_api=False, manifest_path=None, documents=None, sample_seed=None, prompt_documents=False,
                  files=None):
    if (documents is not None or sample_seed is not None or files) and (resume or manifest_path):
        raise ValueError("Bei Resume/Manifest bleibt die gespeicherte Dokumentauswahl erhalten; keine neue Auswahl angeben")
    if files and (documents is not None or sample_seed is not None):
        raise ValueError("--file kann nicht mit --documents oder --sample-seed kombiniert werden")
    folder, reference, frozen, overview = preflight(config, base, input_override, reference_override)
    extraction = load_extraction_config(resolve(base, config.extraction_config))
    if methods:
        extraction = Config.model_validate(dict(extraction.model_dump(), methods=methods))
    extraction.pdf.recursive = True
    extraction.pdf.include_images = False
    if not config.signature_detail_checks:
        extraction.signature.backend = "opencv"
    output_root = resolve(base, config.output_dir)
    if output_root.is_relative_to(folder) or Path(extraction.output_dir).resolve().is_relative_to(folder):
        raise ValueError("Eingabe und Ergebnisordner müssen getrennt liegen")
    require_offline(extraction, not allow_api)
    document_sample = None
    if files:
        inputs = inventory(folder, True, include_images=False)
        available = len({r["sha256"] for r in inputs if r["kind"] == "pdf"})
        document_sample = make_file_sample(inputs, files)
        names = ", ".join(Path(r["path"]).name for r in selected_inputs(inputs, document_sample))
        print(f"Ausgewählt: {document_sample['count']} von {available} PDFs\nPDFs: {names}", flush=True)
    elif (prompt_documents and not resume and manifest_path is None) or documents is not None:
        inputs = inventory(folder, True, include_images=False)
        available = len({r["sha256"] for r in inputs if r["kind"] == "pdf"})
        if documents is None:
            choice = ask_selection(inputs)
            if choice is not None:
                kind, value = choice
                if kind == "files":
                    document_sample = make_file_sample(inputs, value)
                    names = ", ".join(Path(r["path"]).name for r in selected_inputs(inputs, document_sample))
                    print(f"Ausgewählt: {document_sample['count']} von {available} PDFs\nPDFs: {names}", flush=True)
                else:
                    documents = value
        if documents is not None:
            document_sample = make_sample(inputs, documents, sample_seed)
            names = ", ".join(Path(r["path"]).name for r in selected_inputs(inputs, document_sample))
            print(f"Ausgewählt: {documents} von {available} PDFs; Seed {document_sample['seed']}\nPDFs: {names}", flush=True)
    if sample_seed is not None and documents is None:
        raise ValueError("--sample-seed benötigt eine Dokumentanzahl (--documents)")
    if document_sample is not None:
        if document_sample.get("mode") == "explicit":
            print(f"Testframework: {document_sample['count']} gezielt ausgewählte PDF(s) für alle Verfahren "
                  f"(Eingabepool: {overview['input_pdfs']} PDF-Dateien)", flush=True)
        else:
            print(f"Testframework: {document_sample['count']} zufällig ausgewählte PDFs für alle Verfahren "
                  f"(Eingabepool: {overview['input_pdfs']} PDF-Dateien)", flush=True)
    else:
        print(f"Testframework: {overview['input_pdfs']} PDFs, {overview['courses_compared']} Schulungen im Referenzabgleich", flush=True)
    print("Modelle verarbeiten PDFs/Seiten nacheinander. Referenzwerte werden nicht an die Extraktion übergeben.", flush=True)
    # Only model configuration and PDF directory enter the existing inference runner.
    options = dict(resume=resume, offline=not allow_api)
    if document_sample is not None:
        options["document_sample"] = document_sample
    if manifest_path is not None:
        options["manifest_path"] = manifest_path.resolve()
    source, _ = extract(extraction, folder, **options)
    print("Extraktion abgeschlossen; Schulungen gruppieren und Teilnehmer global zuordnen ...", flush=True)
    return evaluate_run(source, reference, config, output_root, methods, frozen_reference=frozen)
