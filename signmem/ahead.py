"""判斷前方有沒有該提前唸的牌子"""
from datetime import timedelta

from signmem.geo import angle_diff, bearing_deg, haversine_m
from signmem.gpx import parse_time

REACTION_S = 2.5        # 反應時間（AASHTO、台灣停車視距都用 2.5 秒）
ANNOUNCE_S = 4.0        # 唸一句英文大約要幾秒
MIN_LEAD_M = 100        # 最少提前 100 公尺
AHEAD_DEG = 30          # 牌子在車子前方：方位和行進方向差 30 度內
SAME_DIR_DEG = 45       # 同方向：牌子記錄的方向和行進方向差 45 度內
MIN_SPEED_MPS = 2       # 太慢（停紅燈）的時候方向算不準，先不唸
TEMPORARY_MAX_AGE = timedelta(days=14)  # 臨時牌 14 天沒再看到就不唸
RESET_M = 500           # 離開牌子 500 公尺以上，下次經過才會再唸


def lead_distance(speed):
    return max(MIN_LEAD_M, speed * (ANNOUNCE_S + REACTION_S))


def is_active(sign, now):
    if sign["sign_kind"] == "temporary":
        return now - parse_time(sign["last_seen"]) <= TEMPORARY_MAX_AGE
    return True


def due_signs(signs, lat, lng, heading, speed, now):
    """回傳現在該唸的牌子（由近到遠）"""
    if speed < MIN_SPEED_MPS:
        return []
    lead = lead_distance(speed)
    due = []
    for s in signs:
        if not is_active(s, now):
            continue
        if angle_diff(s["heading"], heading) > SAME_DIR_DEG:
            continue
        dist = haversine_m(lat, lng, s["lat"], s["lng"])
        if dist > lead:
            continue
        if angle_diff(bearing_deg(lat, lng, s["lat"], s["lng"]), heading) > AHEAD_DEG:
            continue
        due.append((dist, s))
    due.sort(key=lambda x: x[0])
    return due


class Announcer:
    """同一塊牌子每次經過只唸一次"""

    def __init__(self, signs):
        self.signs = signs
        self.announced = set()

    def update(self, lat, lng, heading, speed, now):
        for s in self.signs:
            if s["id"] in self.announced and haversine_m(lat, lng, s["lat"], s["lng"]) > RESET_M:
                self.announced.discard(s["id"])
        new = []
        for dist, s in due_signs(self.signs, lat, lng, heading, speed, now):
            if s["id"] not in self.announced:
                self.announced.add(s["id"])
                new.append((dist, s))
        return new


def load_signs(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM signs")]


def replay(signs, track):
    """把一條 GPS 軌跡重新跑一次，看會在哪裡唸哪塊牌子"""
    ann = Announcer(signs)
    events = []
    for p in track.points:
        pos = track.at(p.time)
        if pos is None:
            continue
        lat, lng, heading, speed = pos
        for dist, s in ann.update(lat, lng, heading, speed, p.time):
            events.append({"time": p.time, "sign_id": s["id"], "text_zh": s["text_zh"], "text_en": s["text_en"],
                           "level": s["level"], "distance_m": dist, "seconds_before": dist / speed})
    return events
