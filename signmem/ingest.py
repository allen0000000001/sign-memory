import argparse

from .gpx import Track, load_gpx
from .store import connect, ingest, load_jsonl


def main():
    p = argparse.ArgumentParser(description="把辨識結果和 GPS 軌跡存進資料庫")
    p.add_argument("detections")
    p.add_argument("gpx")
    p.add_argument("--db", default="data/signs.db")
    args = p.parse_args()
    conn = connect(args.db)
    added, new_signs, skipped = ingest(conn, load_jsonl(args.detections), Track(load_gpx(args.gpx)))
    total = conn.execute("SELECT count(*) FROM signs").fetchone()[0]
    print(f"新增看到次數 {added}、新增路牌 {new_signs}、略過 {skipped}；資料庫共 {total} 塊路牌")


if __name__ == "__main__":
    main()
