"""Extract visible PDF words and align them across page boundaries."""

import os
from itertools import groupby, zip_longest
from unicodedata import normalize

import pdfplumber
from fastapi import HTTPException
from pdfminer.pdfdocument import PDFPasswordIncorrect
from rapidfuzz.distance import LCSseq

MAX_PAGES = int(os.getenv("MAX_PAGES", "50"))
MAX_BYTES = int(os.getenv("MAX_FILE_MB", "10")) * 1024 * 1024
MAX_WORDS = 50000


def extract(stream, side, page_limit):
    if stream.read(5) != b"%PDF-":
        raise HTTPException(422, f"{side} is not a valid PDF.")
    stream.seek(0)
    words = []
    try:
        with pdfplumber.open(stream) as pdf:
            if pdf.doc.encryption:
                raise HTTPException(422, f"{side} is encrypted. Use an unlocked PDF.")
            count = len(pdf.pages)
            if count > page_limit:
                raise HTTPException(413, f"{side} exceeds the {page_limit}-page limit.")
            for number, page in enumerate(pdf.pages, 1):
                left, top, right, bottom = page.cropbox
                width, height = right - left, bottom - top
                for word in page.extract_words():
                    x0, x1 = max(left, word["x0"]), min(right, word["x1"])
                    y0, y1 = max(top, word["top"]), min(bottom, word["bottom"])
                    if x1 <= x0 or y1 <= y0:
                        continue
                    words.append(
                        dict(
                            text=word["text"],
                            page=number,
                            x=(x0 - left) / width,
                            y=(y0 - top) / height,
                            width=(x1 - x0) / width,
                            height=(y1 - y0) / height,
                        )
                    )
                    if len(words) > MAX_WORDS:
                        raise HTTPException(413, f"{side} exceeds {MAX_WORDS:,} words.")
                page.close()
    except HTTPException:
        raise
    except PDFPasswordIncorrect:
        raise HTTPException(422, f"{side} is password protected. Use an unlocked PDF.")
    except Exception as exc:
        raise HTTPException(
            422, f"Could not read {side}. Check for PDF damage."
        ) from exc
    if not words:
        raise HTTPException(422, f"{side} has no selectable text. Scans require OCR.")
    return count, words


def compare(original, revised, page_limit=MAX_PAGES):
    a_count, a = extract(original, "Original", page_limit)
    b_count, b = extract(revised, "Revised", page_limit)
    changes = []
    anchors = {}

    # Match words across the whole document, ignoring line and page breaks.
    def tokens(words):
        return [normalize("NFC", w["text"]) for w in words]

    def chunks(words):
        return (list(group) for _, group in groupby(words, key=lambda w: w["page"]))

    def nearby(words, index, target):
        # At a page break, prefer the nearest page to the changed text.
        before = words[max(0, index - 1)]["page"]
        after = words[min(index, len(words) - 1)]["page"]
        return min(after, max(before, target))

    i = j = 0
    # The final zero-length match flushes any trailing insertion or deletion.
    for start, other, length in LCSseq.opcodes(
        tokens(a), tokens(b)
    ).as_matching_blocks():
        for old, new in zip_longest(
            chunks(a[i:start]), chunks(b[j:other]), fillvalue=[]
        ):
            page_a = old[0]["page"] if old else nearby(a, start, new[0]["page"])
            page_b = new[0]["page"] if new else nearby(b, other, old[0]["page"])
            changes.append(
                {
                    "id": len(changes) + 1,
                    "type": (
                        "added" if not old else "removed" if not new else "modified"
                    ),
                    "pages": {"original": page_a, "revised": page_b},
                    "original": old,
                    "revised": new,
                }
            )
        # One pair per matching line, without sending unchanged words to the UI.
        for offset in range(length):
            left, right = a[start + offset], b[other + offset]
            key = f"{left['page']}:{right['page']}"
            points = anchors.setdefault(key, [])
            x = round(left["y"] + left["height"] / 2, 5)
            y = round(right["y"] + right["height"] / 2, 5)
            if not points or (x > points[-1][0] + 0.003 and y > points[-1][1] + 0.003):
                points.append([x, y])
        i, j = start + length, other + length
    return {
        "pages": {"original": a_count, "revised": b_count},
        "changes": changes,
        "anchors": anchors,
    }
