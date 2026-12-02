import xml.etree.ElementTree as ET
from bisect import bisect_left
from dataclasses import dataclass
from datetime import datetime

from .geo import bearing_deg, haversine_m


def parse_time(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class Point:
    time: datetime
    lat: float
    lng: float


def load_gpx(path):
    root = ET.parse(path).getroot()
    points = []
    for el in root.iter():
        if el.tag.endswith("trkpt"):
            t = next((c.text for c in el if c.tag.endswith("time")), None)
            if t:
                points.append(Point(parse_time(t), float(el.get("lat")), float(el.get("lon"))))
    points.sort(key=lambda p: p.time)
    return points


class Track:
    def __init__(self, points):
        self.points = points
        self.times = [p.time for p in points]

    def at(self, t):
        """某個時間點的 (lat, lng, heading, speed_mps)；不在軌跡範圍內回傳 None"""
        if len(self.points) < 2 or t < self.times[0] or t > self.times[-1]:
            return None
        i = max(1, bisect_left(self.times, t))
        a, b = self.points[i - 1], self.points[i]
        span = (b.time - a.time).total_seconds()
        r = 0.0 if span == 0 else (t - a.time).total_seconds() / span
        lat = a.lat + (b.lat - a.lat) * r
        lng = a.lng + (b.lng - a.lng) * r
        heading = bearing_deg(a.lat, a.lng, b.lat, b.lng)
        speed = haversine_m(a.lat, a.lng, b.lat, b.lng) / span if span else 0.0
        return lat, lng, heading, speed
