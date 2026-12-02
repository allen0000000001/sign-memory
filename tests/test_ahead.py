from datetime import datetime, timezone

from signmem.ahead import ANNOUNCE_S, due_signs, lead_distance, load_signs, replay
from signmem.gpx import Track, load_gpx
from signmem.store import connect, ingest, load_jsonl

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
SIGN = {"id": 1, "sign_kind": "fixed", "lat": 25.01, "lng": 121.5, "heading": 0, "last_seen": "2026-12-01T00:00:00Z"}


def test_lead_distance():
    assert lead_distance(25) == 162.5   # 時速 90 公里
    assert lead_distance(5) == 100      # 很慢的時候至少 100 公尺


def test_ahead_is_due():
    assert len(due_signs([SIGN], 25.0095, 121.5, 0, 20, NOW)) == 1


def test_behind_not_due():
    assert due_signs([SIGN], 25.0105, 121.5, 0, 20, NOW) == []


def test_opposite_direction_not_due():
    assert due_signs([SIGN], 25.0105, 121.5, 180, 20, NOW) == []


def test_old_temporary_not_due():
    old = dict(SIGN, sign_kind="temporary", last_seen="2026-10-01T00:00:00Z")
    assert due_signs([old], 25.0095, 121.5, 0, 20, NOW) == []


def test_replay_sample(tmp_path):
    conn = connect(tmp_path / "t.db")
    track = Track(load_gpx("data/sample_track.gpx"))
    ingest(conn, load_jsonl("data/sample_detections.jsonl"), track)
    events = replay(load_signs(conn), track)
    assert len(events) == 8                      # 4 塊牌子 × 經過 2 次
    assert all(e["seconds_before"] >= ANNOUNCE_S for e in events)
