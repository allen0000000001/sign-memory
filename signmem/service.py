"""API 背後真正做事的函式（不管網路，只管資料）"""
from datetime import datetime, timezone

from signmem.ahead import due_signs, is_active, lead_distance, load_signs
from signmem.gpx import Track, load_gpx
from signmem.store import ingest, load_jsonl

FIELDS = ["id", "text_zh", "text_en", "level", "sign_kind", "lat", "lng", "heading", "last_seen", "seen_count"]


def now_utc():
    return datetime.now(timezone.utc)


def sign_view(s, now):
    v = {k: s[k] for k in FIELDS}
    v["active"] = is_active(s, now)
    return v


def all_signs(conn, now):
    """整份下載：手機存起來離線用"""
    signs = load_signs(conn)
    return {
        "updated_at": max((s["last_seen"] for s in signs), default=None),
        "count": len(signs),
        "signs": [sign_view(s, now) for s in signs],
    }


def ahead(conn, lat, lng, heading, speed, now):
    """現在這個位置，前方有哪些該唸的牌子"""
    due = due_signs(load_signs(conn), lat, lng, heading, speed, now)
    return {
        "lead_m": round(lead_distance(speed), 1),
        "signs": [dict(sign_view(s, now), distance_m=round(d, 1)) for d, s in due],
    }


def upload(conn, detections_path, gpx_path):
    """上傳一次錄影的辨識結果和 GPS 軌跡"""
    added, new_signs, skipped = ingest(conn, load_jsonl(detections_path), Track(load_gpx(gpx_path)))
    total = conn.execute("SELECT COUNT(*) FROM signs").fetchone()[0]
    return {"added": added, "new_signs": new_signs, "skipped": skipped, "total_signs": total}
