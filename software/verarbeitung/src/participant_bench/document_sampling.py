"""Optional random PDF subset shared by every method; originals and full PDF pages stay intact."""

import random
import secrets
from pathlib import Path

from .io import write_json


def make_sample(inputs, count, seed=None):
    documents = sorted({r["sha256"] for r in inputs if r["kind"] == "pdf"})
    if type(count) is not int or not 1 <= count <= len(documents):
        raise ValueError(f"Dokumentanzahl muss zwischen 1 und {len(documents)} liegen")
    seed = secrets.randbits(63) if seed is None else seed
    if type(seed) is not int or seed < 0:
        raise ValueError("Der Zufalls-Seed muss eine nichtnegative ganze Zahl sein")
    selected = sorted(random.Random(seed).sample(documents, count))
    return dict(
        version=1,
        count=count,
        available_documents=len(documents),
        seed=seed,
        selected_document_ids=selected,
        population=inputs,
    )


def _normalize_file_tokens(files):
    tokens, seen = [], set()
    for item in files or ():
        for part in str(item).split(","):
            token = part.strip()
            if token and token.casefold() not in seen:
                seen.add(token.casefold())
                tokens.append(token)
    return tokens


def make_file_sample(inputs, files):
    pdf_inputs = [r for r in inputs if r["kind"] == "pdf"]
    documents = sorted({r["sha256"] for r in pdf_inputs})
    tokens = _normalize_file_tokens(files)
    if not tokens:
        raise ValueError("Mindestens eine PDF-Datei angeben")
    available_names = ", ".join(sorted({Path(r["path"]).name for r in pdf_inputs})[:15])
    matched_hashes = set()
    for raw_token in tokens:
        needle = raw_token.replace("\\", "/").casefold()
        hits = [r for r in pdf_inputs if Path(r["path"]).name.casefold() == needle]
        if not hits:
            hits = [r for r in pdf_inputs if Path(r["path"]).stem.casefold() == needle]
        if not hits:
            hits = [
                r
                for r in pdf_inputs
                if ("/" + r["path"].replace("\\", "/").casefold()).endswith("/" + needle)
            ]
        hashes = {r["sha256"] for r in hits}
        if not hashes:
            raise ValueError(f"PDF nicht gefunden: {raw_token} (verfügbar: {available_names})")
        if len(hashes) > 1:
            raise ValueError(f"PDF-Auswahl nicht eindeutig: {raw_token}")
        matched_hashes.update(hashes)
    selected = sorted(matched_hashes)
    return dict(
        version=1,
        mode="explicit",
        count=len(selected),
        available_documents=len(documents),
        seed=None,
        requested_files=tokens,
        selected_document_ids=selected,
        population=inputs,
    )


def selected_inputs(inputs, sample):
    """Verify the frozen pool and deterministic choice; keep aliases for existing ambiguity checks."""
    if not isinstance(sample, dict) or sample.get("population") != inputs:
        raise ValueError("PDF-Auswahl passt nicht mehr zu Eingabepfaden und Prüfsummen")
    if sample.get("mode") == "explicit":
        expected = make_file_sample(inputs, sample.get("requested_files"))
        if sample != expected:
            raise ValueError("Gespeicherte PDF-Auswahl wurde verändert")
    else:
        expected = make_sample(inputs, sample.get("count"), sample.get("seed"))
        if sample != expected:
            raise ValueError("Gespeicherte PDF-Zufallsauswahl wurde verändert")
    ids = set(sample["selected_document_ids"])
    return [r for r in inputs if r["kind"] == "pdf" and r["sha256"] in ids]


def ask_selection(inputs):
    pdf_inputs = [r for r in inputs if r["kind"] == "pdf"]
    names = sorted({Path(r["path"]).name for r in pdf_inputs})
    available = len({r["sha256"] for r in pdf_inputs})
    example_stem = Path(names[0]).stem if names else "140830"
    print(f"Verfügbare PDFs ({available}): " + ", ".join(names), flush=True)
    while True:
        try:
            answer = input(
                f"Auswahl [Dateiname/ID z. B. {example_stem} (mehrere mit Komma), "
                f"Anzahl 1–{available} für Zufall, Enter = alle]: "
            ).strip()
        except EOFError:
            raise ValueError(
                "Keine Eingabe verfügbar; --file DATEI, --documents ANZAHL oder --all-documents angeben"
            ) from None
        if not answer or answer.lower() in ("alle", "all"):
            return None
        tokens = _normalize_file_tokens([answer])
        file_error = None
        try:
            make_file_sample(inputs, tokens)
            return ("files", tokens)
        except ValueError as exc:
            file_error = str(exc)
        if len(tokens) == 1:
            try:
                count = int(tokens[0])
            except ValueError:
                count = 0
            if 1 <= count <= available:
                return ("count", count)
        if len(tokens) == 1 and tokens[0].isdigit():
            print(
                f"Bitte eine ganze Zahl von 1 bis {available}, einen Dateinamen oder Enter für alle PDFs eingeben.",
                flush=True,
            )
        else:
            print(f"{file_error}. Bitte gültige Datei(en), Anzahl 1–{available} oder Enter eingeben.", flush=True)


def ask_count(available):
    while True:
        try:
            answer = input(f"Wie viele PDFs testen? [1–{available}, Enter = alle]: ").strip()
        except EOFError:
            raise ValueError(
                "Keine Eingabe verfügbar; --documents ANZAHL oder --all-documents angeben"
            ) from None
        if not answer or answer.lower() in ("alle", "all"):
            return None
        try:
            count = int(answer)
        except ValueError:
            count = 0
        if 1 <= count <= available:
            return count
        print(f"Bitte eine ganze Zahl von 1 bis {available} eingeben, oder Enter für alle PDFs.", flush=True)


def annotate_report(output, manifest):
    sample = manifest.get("document_sample")
    if sample is None:
        return
    from .roster_benchmark.detail_report import esc

    chosen = selected_inputs(sample["population"], sample)
    write_json(output / "document_sample.json", sample)
    names = ", ".join(Path(r["path"]).name for r in chosen)
    if sample.get("mode") == "explicit":
        summary = f"Dateiauswahl im Quelllauf: {sample['count']} von {sample['available_documents']} PDFs"
        link_label = "Auswahlprotokoll mit Prüfsummen"
        scope_note = (
            "Diese Dateiauswahl ist ein gezielter Teillauf, keine nach Abhängigkeiten geprüfte Studienstichprobe. "
            "Bei mehreren PDFs derselben Schulung bleibt deren vollständige Kursreferenz im Nenner."
        )
    else:
        summary = (
            f"Zufallsauswahl im Quelllauf: {sample['count']} von "
            f"{sample['available_documents']} PDFs · Seed {sample['seed']}"
        )
        link_label = "Auswahlprotokoll mit Seed und Prüfsummen"
        scope_note = (
            "Diese Zufallsauswahl ist ein verkürzter Testlauf, keine nach Abhängigkeiten geprüfte Studienstichprobe. "
            "Bei mehreren PDFs derselben Schulung bleibt deren vollständige Kursreferenz im Nenner."
        )
    note = (
        f"<details data-document-sample><summary>{summary}</summary>"
        "<p>Alle Verfahren erhalten im Quelllauf dieselben vollständigen PDFs. Originaldateien bleiben unverändert. "
        "Die Anzahl zählt unterschiedliche PDF-Inhalte; identische Dateikopien werden gemeinsam behandelt.</p>"
        f'<p>{esc(names)}</p><p><a href="document_sample.json">{link_label}</a></p>'
        f"<p>{scope_note}</p></details>"
    )
    for name in ("report.html", "standard_report.html"):
        path = output / name
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if "data-document-sample" not in text:
                path.write_text(text.replace("</h1>", "</h1>" + note, 1), encoding="utf-8")
