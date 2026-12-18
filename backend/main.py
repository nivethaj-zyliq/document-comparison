from difflib import SequenceMatcher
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
def sample(version: Literal["original", "revised"]):
    return FileResponse(SAMPLES / f"{version}.pdf")


def words(version):
    with pdfplumber.open(SAMPLES / f"{version}.pdf") as pdf:
        page = pdf.pages[0]
        return [
            dict(text=w["text"], x=w["x0"] / page.width, y=w["top"] / page.height,
                 width=(w["x1"] - w["x0"]) / page.width,
                 height=(w["bottom"] - w["top"]) / page.height)
            for w in page.extract_words()
        ]


@app.get("/api/demo")
def compare_samples():
    original, revised = words("original"), words("revised")
    matcher = SequenceMatcher(None, [w["text"] for w in original],
                             [w["text"] for w in revised], autojunk=False)
    return [
        {"original": original[i:j], "revised": revised[k:m]}
        for tag, i, j, k, m in matcher.get_opcodes() if tag != "equal"
    ]
