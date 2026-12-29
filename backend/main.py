from base64 import b64encode
from io import BytesIO
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from .docx import convert
from .compare import MAX_BYTES, MAX_PAGES, compare

app = FastAPI()
SAMPLES = Path(__file__).resolve().parents[1] / "sample-documents"


@app.middleware("http")
async def bound_upload(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/compare":
        size = request.headers.get("content-length", "")
        if not size.isdecimal():
            return JSONResponse(
                {"detail": "A request size is required."}, status_code=411
            )
        if int(size) > 2 * MAX_BYTES + 65536:
            return JSONResponse({"detail": "The upload is too large."}, status_code=413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/samples/{version}")
def sample(
    version: Literal["original", "revised", "handbook-original", "handbook-revised"],
):
    return FileResponse(SAMPLES / f"{version}.pdf")


@app.get("/api/example")
@lru_cache(maxsize=1)
def example():
    with (SAMPLES / "handbook-original.pdf").open("rb") as a, (
        SAMPLES / "handbook-revised.pdf"
    ).open("rb") as b:
        return {
            **compare(a, b, page_limit=20),
            "maxBytes": MAX_BYTES,
            "maxPages": MAX_PAGES,
        }


@app.get("/api/demo")
def compare_samples():
    with (SAMPLES / "original.pdf").open("rb") as a, (SAMPLES / "revised.pdf").open(
        "rb"
    ) as b:
        return compare(a, b)["changes"]


@app.get("/api/handbook")
def handbook():
    result = example()
    return [
        [c for c in result["changes"] if c["pages"]["original"] == page]
        for page in range(1, result["pages"]["original"] + 1)
    ]


@app.post("/api/compare")
def compare_uploads(original: UploadFile, revised: UploadFile):
    # FastAPI owns and closes both spooled files at the end of the request.
    for label, upload in (("Original", original), ("Revised", revised)):
        if not (upload.filename or "").lower().endswith((".pdf", ".docx")):
            raise HTTPException(415, f"{label} must be a PDF or DOCX file.")
        if upload.size and upload.size > MAX_BYTES:
            raise HTTPException(413, f"{label} exceeds {MAX_BYTES // 1048576} MB.")
    streams = []
    previews = {}
    for side, upload in (("original", original), ("revised", revised)):
        if upload.filename.lower().endswith(".docx"):
            pdf = convert(upload.file, side.capitalize())
            streams.append(BytesIO(pdf))
            previews[side] = b64encode(pdf).decode("ascii")
        else:
            streams.append(upload.file)
    result = compare(*streams)
    if previews:
        result["previews"] = previews
    return result
