"""Mark the visible text differences between two rendered thesis PDFs."""

import argparse
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import fitz

YELLOW = (1, 0.81, 0.19)
RED = (0.76, 0.17, 0.2)
INK = (0.13, 0.18, 0.24)
CITATION_NUMBER = re.compile(r"[\[\](),.;:\d]+")
TEXT_FLAGS = (fitz.TEXTFLAGS_RAWDICT | fitz.TEXT_DEHYPHENATE) & ~fitz.TEXT_PRESERVE_IMAGES
REFLOW_ANCHOR_WORDS = 7


@dataclass(frozen=True)
class Word:
    key: str
    page: int
    fragments: tuple[fitz.Rect, ...]


def rectangles(characters):
    """Keep the two physical pieces of a dehyphenated word separate."""
    baselines = {}
    for character in characters:
        baseline = round(character["origin"][1], 1)
        box = fitz.Rect(character["bbox"])
        if baseline in baselines:
            baselines[baseline] |= box
        else:
            baselines[baseline] = box
    return tuple(baselines.values())


def citation_links(document):
    links_by_page, labels = {}, {}
    for page in document:
        links = [(link["from"], link["nameddest"]) for link in page.get_links()
                 if (link.get("nameddest") or "").startswith("cite.")]
        links_by_page[page.number] = links
        for box, target in links:
            label = page.get_textbox(box).strip()
            if CITATION_NUMBER.fullmatch(label):
                number = re.search(r"\d+", label)
                if number:
                    labels[number.group()] = target
    return links_by_page, labels


def read_words(document):
    links_by_page, labels = citation_links(document)
    outline = document.get_toc()
    bibliography = next((p - 1 for _, name, p in outline if name == "Literaturverzeichnis"), None)
    appendix = next((p - 1 for level, _, p in outline if level == 1 and bibliography is not None
                     and p - 1 > bibliography), len(document))
    for page in document:
        # The thesis uses dedicated outer bands for running heads and folios.
        height = page.rect.height
        body = fitz.Rect(0, 0.066 * height, page.rect.width, 0.866 * height)
        links = links_by_page[page.number]
        for block in page.get_text("rawdict", clip=body, flags=TEXT_FLAGS)["blocks"]:
            for line in block.get("lines", []):
                chars = [char for span in line["spans"] for char in span["chars"]]
                content = "".join(char["c"] for char in chars)
                for match in re.finditer(r"\S+", content):
                    fragments = rectangles(chars[match.start():match.end()])
                    key = unicodedata.normalize("NFC", match.group())
                    if CITATION_NUMBER.fullmatch(key):
                        left = fragments[0]
                        center = (left.tl + left.br) * 0.5
                        identifier = next((target for box, target in links if center in box), None)
                        number = re.fullmatch(r"\[(\d+)\]", key)
                        if (identifier is None and number and bibliography is not None
                                and bibliography <= page.number < appendix):
                            identifier = labels.get(number[1])
                        if identifier:
                            # The same source can receive another IEEE label after a new citation.
                            key = re.sub(r"\d+", identifier, key)
                    yield Word(key, page.number, fragments)


def page_reflow(old_words, new_words, old_keys, new_keys, old_ranges, new_ranges):
    """Recognize unchanged text that a nearby floating table moved in the text stream."""
    windows = defaultdict(list)
    size = REFLOW_ANCHOR_WORDS
    for lower, upper in old_ranges:
        for start in range(lower, upper - size + 1):
            windows[tuple(old_keys[start:start + size])].append((start, upper))

    old_matched, new_matched = set(), set()
    for lower, upper in new_ranges:
        for start in range(lower, upper - size + 1):
            if start in new_matched:
                continue
            for older, old_limit in windows[tuple(new_keys[start:start + size])]:
                if abs(old_words[older].page - new_words[start].page) > 4:
                    continue
                if old_matched.intersection(range(older, older + size)):
                    continue
                if new_matched.intersection(range(start, start + size)):
                    continue
                span = size
                while (start + span < upper and older + span < old_limit
                       and new_keys[start + span] == old_keys[older + span]
                       and start + span not in new_matched and older + span not in old_matched):
                    span += 1
                old_matched.update(range(older, older + span))
                new_matched.update(range(start, start + span))
                break
    return old_matched, new_matched


def differences(before, after):
    old_words, new_words = list(read_words(before)), list(read_words(after))
    if not old_words or not new_words:
        raise ValueError("Für den Vergleich müssen beide PDFs eine Textebene enthalten.")
    old_keys = [word.key for word in old_words]
    new_keys = [word.key for word in new_words]
    edits = [edit for edit in SequenceMatcher(a=old_keys, b=new_keys, autojunk=False).get_opcodes()
             if edit[0] != "equal"]
    old_ranges = [(a, b) for _, a, b, _, _ in edits]
    new_ranges = [(a, b) for _, _, _, a, b in edits]
    old_matched, new_matched = page_reflow(old_words, new_words, old_keys, new_keys, old_ranges, new_ranges)
    removed, added = defaultdict(list), defaultdict(list)
    for lower, upper in old_ranges:
        for index in range(lower, upper):
            if index not in old_matched:
                word = old_words[index]
                removed[word.page].extend(word.fragments)
    for lower, upper in new_ranges:
        for index in range(lower, upper):
            if index not in new_matched:
                word = new_words[index]
                added[word.page].extend(word.fragments)
    return removed, added


def merge_fragments(boxes):
    """Combine neighboring highlights on the same physical line."""
    rows = defaultdict(list)
    for box in boxes:
        rows[round((box.y0 + box.y1) / 2)].append(box)
    for row in rows.values():
        pending = None
        for box in sorted(row, key=lambda rect: rect.x0):
            if pending is not None and box.x0 > pending.x1 + 3:
                yield pending
                pending = None
            pending = fitz.Rect(box) if pending is None else pending | box
        if pending is not None:
            yield pending


def paint(page, boxes, *, removed=False):
    shape = page.new_shape()
    for box in merge_fragments(boxes):
        if removed:
            y = box.y0 + box.height * 0.54
            shape.draw_line(fitz.Point(box.x0, y), fitz.Point(box.x1, y))
        else:
            shape.draw_rect(fitz.Rect(box.x0 - 0.7, box.y0 + 1.1, box.x1 + 0.7, box.y1 - 0.3))
    if removed:
        shape.finish(width=0.8, color=RED, stroke_opacity=0.78)
    else:
        shape.finish(width=0, color=None, fill=YELLOW, fill_opacity=0.48)
    shape.commit(overlay=removed)


def add_guide(page, before_count, after_count, added, removed):
    def line(y, text, *, size=11, bold=False, color=INK):
        page.insert_text((58, y), text, fontsize=size, fontname="hebo" if bold else "helv", color=color)

    line(86, "Bachelorarbeit", size=13, bold=True)
    line(126, "Fassung mit Änderungsmarkierungen", size=24, bold=True)
    line(157, f"Vergleich der Fassung mit {before_count} Seiten mit der Fassung mit {after_count} Seiten.")
    page.draw_rect(fitz.Rect(58, 190, 538, 225), color=None, fill=(1, 0.94, 0.69))
    line(212, "Gelb markiert sind neue oder neu formulierte Textstellen.", bold=True)
    page.draw_rect(fitz.Rect(58, 241, 538, 276), color=None, fill=(0.98, 0.89, 0.9))
    line(263, "Rote Durchstreichungen zeigen im Anhang den früheren Text.", bold=True)
    line(309, "Die gedruckten Seitenzahlen der beiden Fassungen bleiben erhalten.")
    line(328, "Der Vergleich folgt dem Textkörper über Seitenumbrüche hinweg.")
    line(346, "Literaturbelege werden anhand der zitierten Quelle erkannt.")
    line(400, f"Aktuelle Fassung öffnen ({len(added)} Seiten mit gelber Markierung)", bold=True)
    page.insert_link({"kind": fitz.LINK_GOTO, "from": fitz.Rect(57, 387, 510, 406),
                      "page": (min(added) + 1) if added else 1})
    if removed:
        line(434, f"Frühere Passagen öffnen ({len(removed)} Seiten mit roter Markierung)", bold=True, color=RED)
        page.insert_link({"kind": fitz.LINK_GOTO, "from": fitz.Rect(57, 420, 510, 440),
                          "page": after_count + 1})


def render_comparison(before_path, after_path, output_path):
    if output_path.resolve() in {before_path.resolve(), after_path.resolve()}:
        raise ValueError("Die Ausgabe muss sich von den beiden Eingabedateien unterscheiden.")
    with fitz.open(before_path) as before, fitz.open(after_path) as after:
        removed, added = differences(before, after)
        current_count = len(after)
        toc = after.get_toc()
        page_labels = after.get_page_labels() or [{"startpage": 0, "style": "D", "firstpagenum": 1}]
        width, height = after[0].rect.width, after[0].rect.height
        for page, boxes in added.items():
            paint(after[page], boxes)
        for page, boxes in sorted(removed.items()):
            after.insert_pdf(before, from_page=page, to_page=page, links=False, annots=False)
            paint(after[-1], boxes, removed=True)
        guide = after.new_page(0, width=width, height=height)
        add_guide(guide, len(before), current_count, added, removed)
        navigation = [[1, "Änderungsübersicht", 1], [1, "Aktuelle Fassung", 2]]
        navigation.extend([level + 1, title, page + 1] for level, title, page in toc)
        labels = [{"startpage": 0, "prefix": "Vergleich", "style": ""}]
        labels.extend({**label, "startpage": label["startpage"] + 1} for label in page_labels)
        if removed:
            navigation.append([1, "Frühere Fassung mit entfallenen oder ersetzten Passagen", current_count + 2])
            # Label every excerpt with its original folio, since they are non-consecutive.
            for index, old_page in enumerate(sorted(removed), start=current_count + 2):
                label = before[old_page].get_label() or str(old_page + 1)
                navigation.append([2, f"Frühere Seite {label}", index])
                labels.append({"startpage": index - 1, "prefix": f"Vorher {label}", "style": ""})
        after.set_toc(navigation)
        after.set_page_labels(labels)
        scratch = output_path.with_name(output_path.stem + ".tmp.pdf")
        after.save(scratch, garbage=4, deflate=True)
        scratch.replace(output_path)
    print(f"Markierte Seiten: {len(added)} aktuell, {len(removed)} früher. PDF: {output_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="vorherige PDF-Fassung")
    parser.add_argument("after", type=Path, help="aktuelle PDF-Fassung")
    parser.add_argument("output", type=Path, help="separate PDF-Fassung mit Markierungen")
    args = parser.parse_args()
    render_comparison(args.before, args.after, args.output)


if __name__ == "__main__":
    main()
