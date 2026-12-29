import base64
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import docx
from backend.main import app

client = TestClient(app)
samples = Path(__file__).resolve().parents[1] / "sample-documents"
office = pytest.mark.skipif(
    not (shutil.which("soffice") or shutil.which("libreoffice")),
    reason="Requires LibreOffice",
)


def word(side):
    return (samples / f"service-{side}.docx").read_bytes()


def submit(a, b):
    return client.post("/api/compare", files={"original": a, "revised": b})


def test_invalid_docx():
    for data in (b"not a document", b"PK\x03\x04invalid"):
        r = submit(("invalid.docx", data), ("file.pdf", b""))
        assert r.status_code == 415 and "DOCX" in r.json()["detail"]


@office
def test_word_and_mixed_formats(tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    a = ("original.DOCX", word("original"))
    b = ("revised.docx", word("revised"))
    result = submit(a, b)
    assert result.status_code == 200, result.text[:200]
    data = result.json()
    assert data["pages"] == {"original": 2, "revised": 2}
    assert [c["type"] for c in data["changes"]] == [
        "modified",
        "modified",
        "added",
        "removed",
    ]
    assert [c["pages"]["original"] for c in data["changes"]] == [1, 1, 2, 2]
    pdf = base64.b64decode(data["previews"]["original"])
    assert pdf.startswith(b"%PDF-")
    for left, right, converted in [
        (("a.pdf", pdf), b, "revised"),
        (b, ("a.pdf", pdf), "original"),
    ]:
        mixed = submit(left, right).json()
        assert list(mixed["previews"]) == [converted]
        assert len(mixed["changes"]) == 4
    assert submit(a, a).json()["changes"] == []
    assert not list(tmp_path.glob("comparison-*"))


@office
def test_timeout_cleanup(tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    monkeypatch.setattr(docx, "TIMEOUT", 0)
    response = submit(("a.docx", word("original")), ("b.pdf", b""))
    assert response.status_code == 504
    assert not list(tmp_path.glob("comparison-*"))
