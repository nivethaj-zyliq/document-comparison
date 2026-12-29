from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from backend import compare
from backend.main import app

client = TestClient(app)


def pdf(*pages, password=None):
    output = BytesIO()
    canvas = Canvas(output, encrypt=password)
    for page in pages:
        for i, line in enumerate(page.splitlines()):
            canvas.drawString(40, 750 - i * 22, line)
        canvas.showPage()
    canvas.save()
    return output.getvalue()


def upload(a, b, name="before.pdf"):
    return client.post(
        "/api/compare",
        files={
            "original": (name, a, "application/pdf"),
            "revised": ("after.pdf", b, "application/pdf"),
        },
    )


def test_separate_edits_and_types():
    response = upload(
        pdf("A red fox runs fast today", "End now"),
        pdf("A blue fox runs today outside", "End later"),
    )
    assert response.status_code == 200
    changes = response.json()["changes"]
    assert [c["id"] for c in changes] == [1, 2, 3, 4]
    assert [c["type"] for c in changes] == ["modified", "removed", "added", "modified"]
    assert [c["pages"]["original"] for c in changes] == [1, 1, 1, 2]
    assert response.headers["cache-control"] == "no-store"


def test_reflow_and_identical():
    data = pdf("Same words here")
    for other in [data, pdf("Same   words\nhere"), pdf("Same", "words here")]:
        assert upload(data, other).json()["changes"] == []


def test_inserted_page_preserves_alignment():
    a = pdf("First", "Second", "End old")
    b = pdf("First", "Inserted content", "Second", "End new")
    result = upload(a, b).json()
    assert result["pages"] == {"original": 3, "revised": 4}
    added, modified = result["changes"]
    assert added["type"] == "added" and added["pages"]["revised"] == 2
    assert modified["pages"] == {"original": 3, "revised": 4}
    assert upload(b, a).json()["changes"][0]["type"] == "removed"


@pytest.mark.parametrize(
    "bad",
    [b"", b"bad", b"%PDF-1.7\ncorrupt", pdf(""), pdf("Locked", password="secret")],
)
def test_invalid(bad):
    assert upload(bad, pdf("OK")).status_code == 422


def test_limits_and_type(monkeypatch):
    data = pdf("One")
    assert upload(data, data, "x.docx").status_code == 415
    assert (
        client.post("/api/compare", files={"original": ("a.pdf", data)}).status_code
        == 422
    )
    assert upload(pdf(*["ok"] * 51), data).status_code == 413
    assert upload(pdf(*["ok"] * 50), data).status_code == 200
    monkeypatch.setattr("backend.main.MAX_BYTES", 1000)
    assert upload(data, data).status_code == 413


def test_upload_streams_close(monkeypatch):
    streams = []
    extract = compare.extract

    def record(stream, label, limit):
        streams.append(stream)
        return extract(stream, label, limit)

    monkeypatch.setattr(compare, "extract", record)
    data = pdf("Hi")
    upload(data, data)
    upload(data, b"invalid")
    assert len(streams) == 4
    assert all(stream.closed for stream in streams)


def test_scroll_positions_follow_text_after_page_and_line_insertions():
    original = pdf("Title", "Alpha\nBravo\nCharlie")
    revised = pdf("Title", "New page", "Alpha\nExtra line\nBravo\nCharlie")
    result = upload(original, revised).json()
    first, middle, last = result["anchors"]["2:3"]
    assert first[0] == first[1]
    assert middle[1] > middle[0]
    assert last[1] > last[0]
    assert "2:2" not in result["anchors"]
