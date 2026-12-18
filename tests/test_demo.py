from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_change():
    change, = client.get("/api/demo").json()
    for side, text in [("original", "monthly"), ("revised", "weekly")]:
        word, = change[side]
        assert word["text"] == text
        assert 0 < word["x"] < word["x"] + word["width"] < 1
        assert 0 < word["y"] < word["y"] + word["height"] < 1
        assert client.get("/api/samples/" + side).content.startswith(b"%PDF")
    assert client.get("/api/samples/unknown").status_code == 422
