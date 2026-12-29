"""Convert validated Word documents in a temporary, per-file Office profile."""

import os
import shutil
import signal
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
from fastapi import HTTPException

from .compare import MAX_BYTES

SLOTS = BoundedSemaphore(2)
TIMEOUT = 45
WORD_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
)


def validate(stream, label):
    try:
        with ZipFile(stream) as package:
            entries = package.infolist()
            if len(entries) > 3000 or sum(e.file_size for e in entries) > 64 * 1024**2:
                raise HTTPException(413, f"{label} DOCX is too large when expanded.")
            types = fromstring(package.read("[Content_Types].xml"))
            if not any(
                part.get("PartName") == "/word/document.xml"
                and part.get("ContentType") == WORD_TYPE
                for part in types
            ):
                raise ValueError("Unexpected document type")
            for entry in entries:
                name = entry.filename.lower()
                if name.endswith("vbaproject.bin") or name.startswith(
                    ("word/activex/", "word/embeddings/")
                ):
                    raise HTTPException(
                        422,
                        f"{label} contains unsupported active or embedded objects. Export it as PDF.",
                    )
                if name.endswith(".rels"):
                    for rel in fromstring(package.read(entry)):
                        if rel.get("TargetMode") == "External" and not rel.get(
                            "Type", ""
                        ).endswith("/hyperlink"):
                            raise HTTPException(
                                422,
                                f"{label} contains linked resources. Embed images or export as PDF.",
                            )
            root = fromstring(package.read("word/document.xml"))
            if not root.tag.endswith("}document"):
                raise ValueError("Missing Word document")
            if package.testzip():
                raise ValueError("Corrupt archive")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            415, f"{label} must be a valid, unlocked DOCX file."
        ) from exc
    finally:
        stream.seek(0)


def convert(stream, label):
    with SLOTS, TemporaryDirectory(prefix="comparison-") as folder:
        work = Path(folder)
        doc = work / "input.docx"
        with doc.open("wb") as output:
            shutil.copyfileobj(stream, output)
        with doc.open("rb") as source:
            validate(source, label)
        office = shutil.which("soffice") or shutil.which("libreoffice")
        if not office:
            raise HTTPException(
                503, "LibreOffice is unavailable. Start the Docker app or upload a PDF."
            )
        process = subprocess.Popen(
            [
                office,
                "-env:UserInstallation=" + (work / "profile").as_uri(),
                "--headless",
                "--norestore",
                "--convert-to",
                "pdf:writer_pdf_Export",
                "--outdir",
                folder,
                str(doc),
            ],
            cwd=folder,
            env={**os.environ, "HOME": folder, "TMPDIR": folder},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            process.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired as exc:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            raise HTTPException(
                504, f"{label} conversion timed out. Try exporting the file as PDF."
            ) from exc
        pdf = doc.with_suffix(".pdf")
        if process.returncode or not pdf.is_file():
            raise HTTPException(
                422, f"Could not convert {label}. Check that the DOCX opens in Word."
            )
        if pdf.stat().st_size > MAX_BYTES * 2:
            raise HTTPException(
                413, f"{label} produces a PDF that is too large. Reduce image sizes."
            )
        return pdf.read_bytes()
