from fastapi.testclient import TestClient

from signmem import api


def make_client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DB", str(tmp_path / "t.db"))
    client = TestClient(api.app)
    with open("data/sample_detections.jsonl", "rb") as d, open("data/sample_track.gpx", "rb") as g:
        r = client.post("/upload", files={"detections": d, "gpx": g})
    assert r.status_code == 200
    assert r.json()["new_signs"] == 4
    return client


def test_signs(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    r = client.get("/signs").json()
    assert r["count"] == 4
    assert r["updated_at"] is not None


def test_ahead(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    q = {"lat": 25.0043, "lng": 121.5, "heading": 0, "speed": 20}
    r = client.get("/ahead", params=q).json()
    assert [s["id"] for s in r["signs"]] == [1]          # 前方 122 公尺是第一塊
    r = client.get("/ahead", params=dict(q, heading=180)).json()
    assert r["signs"] == []                              # 反方向不唸


def test_web_app(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    r = client.get("/")
    assert "sign-memory" in r.text                       # 網頁打得開
    pts = client.get("/sample-track").json()
    assert len(pts) == 151                               # 150 秒，每秒一個點
