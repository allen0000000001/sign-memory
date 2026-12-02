from signmem.geo import angle_diff, bearing_deg, haversine_m
from signmem.gpx import Track, load_gpx
from signmem.store import connect, ingest, load_jsonl


def test_angle_diff():
    assert angle_diff(10, 350) == 20
    assert angle_diff(0, 180) == 180


def test_bearing_north_and_east():
    assert round(bearing_deg(25.0, 121.5, 25.01, 121.5)) == 0
    assert round(bearing_deg(25.0, 121.5, 25.0, 121.51)) == 90


def test_haversine_one_degree_latitude():
    assert 111000 < haversine_m(25.0, 121.5, 26.0, 121.5) < 111400


def test_ingest_sample(tmp_path):
    conn = connect(tmp_path / "t.db")
    added, new_signs, skipped = ingest(
        conn, load_jsonl("data/sample_detections.jsonl"), Track(load_gpx("data/sample_track.gpx"))
    )
    assert new_signs == 4
    assert skipped == 6
    counts = [r[0] for r in conn.execute("SELECT seen_count FROM signs")]
    assert counts == [6, 6, 6, 6]
