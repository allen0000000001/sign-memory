"""產生模擬資料：一段模擬軌跡，加上模擬的辨識結果（不是實際道路）"""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = (25.0000, 121.5000)
SPEED = 20.0

SIGNS = [
    (30, "內側車道為超車道", "Inner lane for overtaking only", "prohibit", "fixed"),
    (60, "大型車除超車外應行駛外側車道", "Large vehicles keep to the outer lane except when overtaking", "prohibit", "fixed"),
    (90, "前方施工 請減速慢行", "Road work ahead, slow down", "warning", "temporary"),
    (100, "壅塞 車速40以下", "Congestion, speed below 40", "info", "led"),
    (130, "注意落石", "Watch for falling rocks", "warning", "fixed"),
]


def move(lat, lng, heading, dist):
    dlat = dist * math.cos(math.radians(heading)) / 111320
    dlng = dist * math.sin(math.radians(heading)) / (111320 * math.cos(math.radians(lat)))
    return lat + dlat, lng + dlng


def drive(t0):
    """往北直行 2 公里，右轉往東 1 公里，每秒一個點"""
    points, (lat, lng), t = [], START, t0
    for heading, meters in ((0, 2000), (90, 1000)):
        for _ in range(int(meters / SPEED)):
            points.append((t, lat, lng))
            lat, lng = move(lat, lng, heading, SPEED)
            t += timedelta(seconds=1)
    points.append((t, lat, lng))
    return points


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def noisy(text):
    i = len(text) // 2
    return text[:i] + "口" + text[i + 1:]


def main():
    out = Path("data")
    out.mkdir(exist_ok=True)
    passes = [datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc), datetime(2026, 12, 2, 6, 0, tzinfo=timezone.utc)]
    gpx = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="make_sample"><trk>']
    detections = []
    for n, t0 in enumerate(passes, start=1):
        gpx.append("<trkseg>")
        for t, lat, lng in drive(t0):
            gpx.append(f'<trkpt lat="{lat:.7f}" lon="{lng:.7f}"><time>{iso(t)}</time></trkpt>')
        gpx.append("</trkseg>")
        for k, (sec, zh, en, level, kind) in enumerate(SIGNS):
            for j, offset in enumerate((0.0, 0.5, 1.0)):
                detections.append({
                    "video": f"sample_pass{n}.mp4",
                    "time": iso(t0 + timedelta(seconds=sec + offset)),
                    "track_id": k,
                    "text_zh": noisy(zh) if j == 1 else zh,
                    "text_en": en,
                    "level": level,
                    "confidence": 0.9,
                    "sign_kind": kind,
                })
    gpx.append("</trk></gpx>")
    (out / "sample_track.gpx").write_text("\n".join(gpx), encoding="utf-8")
    with open(out / "sample_detections.jsonl", "w", encoding="utf-8") as f:
        for d in detections:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"模擬軌跡 2 趟、辨識結果 {len(detections)} 筆")


if __name__ == "__main__":
    main()
