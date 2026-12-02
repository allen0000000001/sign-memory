"""用法：python -m signmem.replay data/sample_track.gpx --db data/signs.db"""
import argparse
from datetime import timedelta

from signmem.ahead import load_signs, replay
from signmem.gpx import Track, load_gpx
from signmem.store import connect

TAIWAN = timedelta(hours=8)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("gpx")
    p.add_argument("--db", default="data/signs.db")
    a = p.parse_args()
    signs = load_signs(connect(a.db))
    events = replay(signs, Track(load_gpx(a.gpx)))
    for e in events:
        t = (e["time"] + TAIWAN).strftime("%m-%d %H:%M:%S")
        print(f'{t}  #{e["sign_id"]} {e["text_en"]}  還有 {e["distance_m"]:.0f} 公尺（約 {e["seconds_before"]:.1f} 秒）')
    print(f"共唸了 {len(events)} 次")


if __name__ == "__main__":
    main()
