"""伺服器 API：uv run uvicorn signmem.api:app --port 8001"""
import os
import shutil
import tempfile

from fastapi import FastAPI, File, UploadFile
from fastapi.staticfiles import StaticFiles

from signmem import service
from signmem.gpx import load_gpx
from signmem.store import connect

DB = os.environ.get("SIGNMEM_DB", "data/signs.db")
STATIC = os.path.join(os.path.dirname(__file__), "static")

app = FastAPI(title="sign-memory", description="記住路牌、提前播報")


def save(upload, path):
    with open(path, "wb") as f:
        shutil.copyfileobj(upload.file, f)


@app.post("/upload")
def upload(detections: UploadFile = File(...), gpx: UploadFile = File(...)):
    """上傳一次錄影的辨識結果（JSONL）和 GPS 軌跡（GPX）"""
    with tempfile.TemporaryDirectory() as d:
        det_path = os.path.join(d, "detections.jsonl")
        gpx_path = os.path.join(d, "track.gpx")
        save(detections, det_path)
        save(gpx, gpx_path)
        conn = connect(DB)
        try:
            return service.upload(conn, det_path, gpx_path)
        finally:
            conn.close()


@app.get("/signs")
def signs():
    """整份下載，手機存起來離線用"""
    conn = connect(DB)
    try:
        return service.all_signs(conn, service.now_utc())
    finally:
        conn.close()


@app.get("/ahead")
def ahead(lat: float, lng: float, heading: float, speed: float):
    """現在這個位置、方向、車速（公尺/秒），前方有哪些該唸的牌子"""
    conn = connect(DB)
    try:
        return service.ahead(conn, lat, lng, heading, speed, service.now_utc())
    finally:
        conn.close()


@app.get("/sample-track")
def sample_track():
    """模擬開車用：模擬路線的第一天（時間隔超過 10 秒就當成下一段）"""
    points = load_gpx("data/sample_track.gpx")
    seg = [points[0]]
    for p in points[1:]:
        if (p.time - seg[-1].time).total_seconds() > 10:
            break
        seg.append(p)
    return [{"t": p.time.isoformat(), "lat": p.lat, "lng": p.lng} for p in seg]


# 網頁 App：放在最後，前面的網址優先
app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
