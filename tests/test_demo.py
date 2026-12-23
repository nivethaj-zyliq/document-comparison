from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_change():
    (change,) = client.get("/api/demo").json()
    for side, text in [("original", "monthly"), ("revised", "weekly")]:
        (word,) = change[side]
        assert word["text"] == text
        assert 0 < word["x"] < word["x"] + word["width"] < 1
        assert 0 < word["y"] < word["y"] + word["height"] < 1
        assert client.get("/api/samples/" + side).content.startswith(b"%PDF")
    assert client.get("/api/samples/unknown").status_code == 422


def test_handbook():
    pages = client.get("/api/handbook").json()
    assert len(pages) == 20
    assert [i for i, changes in enumerate(pages, 1) if not changes] == [4, 10, 15]
    assert sum(map(len, pages)) == 20
    assert [item["id"] for item in pages[0]] == [1, 2, 3, 4]
    assert [item["type"] for item in pages[0]] == [
        "added",
        "removed",
        "modified",
        "modified",
    ]
    assert not pages[2][0]["original"]
    assert not pages[4][0]["revised"]
    assert pages[-1][0]["revised"][0]["text"] == "February."
    for side in ("original", "revised"):
        assert client.get("/api/samples/handbook-" + side).content.startswith(b"%PDF")
