import json
import sqlite3
from difflib import SequenceMatcher

from .geo import angle_diff, haversine_m
from .gpx import parse_time

SCHEMA = """
CREATE TABLE IF NOT EXISTS signs (
    id          INTEGER PRIMARY KEY,
    text_zh     TEXT NOT NULL,
    text_en     TEXT,
    level       TEXT,
    sign_kind   TEXT NOT NULL,
    lat         REAL NOT NULL,
    lng         REAL NOT NULL,
    heading     REAL NOT NULL,
    first_seen  TEXT NOT NULL,
    last_seen   TEXT NOT NULL,
    seen_count  INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS sightings (
    id           INTEGER PRIMARY KEY,
    sign_id      INTEGER REFERENCES signs (id),
    seen_at      TEXT NOT NULL,
    lat          REAL NOT NULL,
    lng          REAL NOT NULL,
    heading      REAL NOT NULL,
    speed        REAL,
    text_zh_raw  TEXT NOT NULL,
    confidence   REAL,
    video        TEXT,
    track_id     INTEGER,
    UNIQUE (video, track_id, seen_at)
);
"""

MERGE_DISTANCE_M = 50
MERGE_HEADING_DEG = 45
MERGE_TEXT_SIMILARITY = 0.6


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def text_similarity(a, b):
    return SequenceMatcher(None, a, b).ratio()


def find_same_sign(conn, lat, lng, heading, text):
    best = None
    for s in conn.execute("SELECT * FROM signs"):
        if haversine_m(lat, lng, s["lat"], s["lng"]) > MERGE_DISTANCE_M:
            continue
        if angle_diff(heading, s["heading"]) > MERGE_HEADING_DEG:
            continue
        score = text_similarity(text, s["text_zh"])
        if score >= MERGE_TEXT_SIMILARITY and (best is None or score > best[1]):
            best = (s["id"], score)
    return best[0] if best else None


def ingest(conn, detections, track):
    """把辨識結果對上 GPS 位置存進去，回傳 (新增看到次數, 新增路牌, 略過)"""
    added = new_signs = skipped = 0
    for d in sorted(detections, key=lambda d: d["time"]):
        if d.get("sign_kind") == "led":
            skipped += 1
            continue
        pos = track.at(parse_time(d["time"]))
        if pos is None:
            skipped += 1
            continue
        lat, lng, heading, speed = pos
        cur = conn.execute(
            "INSERT OR IGNORE INTO sightings (seen_at, lat, lng, heading, speed, text_zh_raw, confidence, video, track_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (d["time"], lat, lng, heading, speed, d["text_zh"], d.get("confidence"), d.get("video"), d.get("track_id")),
        )
        if cur.rowcount == 0:
            skipped += 1
            continue
        sighting_id = cur.lastrowid
        sign_id = find_same_sign(conn, lat, lng, heading, d["text_zh"])
        if sign_id is None:
            sign_id = conn.execute(
                "INSERT INTO signs (text_zh, text_en, level, sign_kind, lat, lng, heading, first_seen, last_seen) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (d["text_zh"], d.get("text_en"), d.get("level"), d.get("sign_kind", "fixed"),
                 lat, lng, heading, d["time"], d["time"]),
            ).lastrowid
            new_signs += 1
        else:
            conn.execute(
                "UPDATE signs SET last_seen = max(last_seen, ?), seen_count = seen_count + 1 WHERE id = ?",
                (d["time"], sign_id),
            )
        conn.execute("UPDATE sightings SET sign_id = ? WHERE id = ?", (sign_id, sighting_id))
        added += 1
    conn.commit()
    return added, new_signs, skipped


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
