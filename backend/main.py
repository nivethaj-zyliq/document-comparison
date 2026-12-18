from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pdfplumber
from fastapi import FastAPI
from fastapi.responses import FileResponse

app = FastAPI()
SAMPLES = Path(__file__).resolve().parents[1] / "sample-documents"


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/samples/{version}")
def sample(version: Literal["original", "revised", "handbook-original", "handbook-revised"]):
    return FileResponse(SAMPLES / f"{version}.pdf")


def pages(version):
    with pdfplumber.open(SAMPLES / f"{version}.pdf") as pdf:
        return [[
            dict(text=w["text"], x=w["x0"] / page.width, y=w["top"] / page.height,
                 width=(w["x1"] - w["x0"]) / page.width,
                 height=(w["bottom"] - w["top"]) / page.height)
            for w in page.extract_words()
        ] for page in pdf.pages]


def compare_page(original, revised):
    matcher = SequenceMatcher(None, [w["text"] for w in original],
                             [w["text"] for w in revised], autojunk=False)
    return [
        {"original": original[i:j], "revised": revised[k:m]}
        for tag, i, j, k, m in matcher.get_opcodes() if tag != "equal"
    ]


@app.get("/api/demo")
def compare_samples():
    return compare_page(pages("original")[0], pages("revised")[0])


@app.get("/api/handbook")
@lru_cache(maxsize=1)
def handbook():
    original = pages("handbook-original")
    revised = pages("handbook-revised")
    return [compare_page(a, b) for a, b in zip(original, revised)]
