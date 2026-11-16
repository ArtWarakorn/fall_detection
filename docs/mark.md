# งานคนที่ 2 (Mark) — API + เก็บข้อมูล (JSON) + แจ้งเตือนผ่านเว็บ

ไฟล์ที่รับผิดชอบ: `app/config.py`, `app/schemas.py`, `app/database.py`, `app/main.py`, `tests/test_api.py`

> ไม่ใช้ Telegram แล้วนะ แจ้งเตือนทั้งหมดขึ้นบนหน้าเว็บแทน ไฟล์ `app/notifier.py` เลยไม่ต้องทำ ปล่อยว่างไว้ได้เลย

## ตอนนี้โปรเจกต์มีอะไรแล้ว

| ส่วน | สถานะ |
|---|---|
| `app/camera.py` เลือกกล้อง Iriun → กล้องโน้ตบุ๊ก → `Not found camera` | เสร็จ |
| `app/detector.py` YOLO pose + tracking เจอคน + โครงกระดูก | เสร็จ |
| มุมลำตัว / อัตราส่วนกรอบ | คนที่ 1 ทำแล้ว รอ merge |
| `fall_logic.py`, `pipeline.py` (ตัดสินว่าล้ม + loop หลัก) | คนที่ 1 ยังไม่ทำ |
| ไฟล์ของ Mark และ `web/` ของ Camp | ว่างทั้งหมด |

**ภาพรวมงานของเรา:** กล้องเจอคนล้ม → จดลงไฟล์ `data/falls.json` → หน้าเว็บมาถามเราทุก 3 วินาทีว่า "มีคนล้มใหม่ไหม" → ถ้ามี หน้าเว็บก็เด้งแจ้งเตือน
พูดง่าย ๆ คือเราเป็น **คนกลาง** ระหว่างกล้อง (คนที่ 1) กับหน้าเว็บ (Camp)

**ทำไมใช้ JSON แทน SQLite:** JSON ก็คือไฟล์ข้อความธรรมดา เปิดดูด้วย VS Code ได้เลย เข้าใจง่ายกว่า โปรเจกต์เราข้อมูลไม่เยอะ ไฟล์เดียวพอ

---

## ข้อตกลงกลาง (ทั้ง 3 คนต้องใช้ตรงกัน ห้ามเปลี่ยนชื่อเองโดยไม่บอก)

### 1) หน้าตาข้อมูลใน `data/falls.json`
```json
[
  {
    "id": 1,
    "timestamp": "2026-11-16T14:03:22",
    "track_id": 3,
    "torso_angle": 78.5,
    "box_ratio": 1.42,
    "snapshot": "fall_20261116_140322_id3.jpg",
    "status": "new"
  }
]
```
แต่ละช่องคืออะไร:
- `id` เลขลำดับการล้ม 1, 2, 3, … ไม่ซ้ำกัน
- `timestamp` เวลาที่ล้ม
- `track_id` เลขประจำตัวคนในกล้อง (คนเดิมได้เลขเดิม)
- `torso_angle` ลำตัวเอียงกี่องศา (0 = ยืนตรง, 90 = นอนราบ)
- `box_ratio` กรอบรอบตัว กว้าง ÷ สูง (เกิน 1 แปลว่ากรอบแบน ๆ น่าจะนอนอยู่)
- `snapshot` ชื่อไฟล์รูปตอนล้ม อยู่ใน `data/snapshots/`
- `status` มี 3 แบบ: `new` (ยังไม่มีใครดู), `confirmed` (ล้มจริง), `false_alarm` (แจ้งเตือนผิด)

`torso_angle`, `box_ratio`, `snapshot` อาจเป็น `null` (ไม่มีค่า) ได้

### 2) ฟังก์ชันที่คนที่ 1 จะเรียกจาก `pipeline.py` (เราต้องทำให้มี)
```python
from app import database

database.add_event(track_id=3, torso_angle=78.5, box_ratio=1.42,
                   snapshot="fall_20261116_140322_id3.jpg")
```
แค่นี้เลย กล้องเจอคนล้มก็เรียกบรรทัดนี้ จบ ที่เหลือหน้าเว็บมาดึงเอง

### 3) ฟังก์ชันที่เราจะเรียกจาก `pipeline.py` (คนที่ 1 ต้องทำให้มี)
- `pipeline.run(stop_event)` — เปิดกล้องวนไปเรื่อย ๆ จนกว่าจะสั่งหยุด
- `pipeline.get_latest_jpeg()` — ขอภาพล่าสุดจากกล้อง (ไว้โชว์ภาพสดบนเว็บ)

### 4) API ที่ Camp จะเรียกจากหน้าเว็บ
API ก็คือ "ช่องทางให้หน้าเว็บมาขอข้อมูลจากเรา" เหมือนเมนูร้านอาหาร หน้าเว็บสั่งตาม path นี้ เราก็ส่งข้อมูลกลับไป

| Method | Path | ทำอะไร |
|---|---|---|
| GET | `/api/health` | เช็กว่าเซิร์ฟเวอร์ยังทำงานอยู่ |
| GET | `/api/alerts?after_id=5` | **ตัวแจ้งเตือน** ขอเฉพาะการล้มใหม่ที่ `id` มากกว่า 5 |
| GET | `/api/events?status=new&limit=50` | รายการการล้มทั้งหมด ใหม่สุดก่อน |
| GET | `/api/events/{id}` | ดูการล้มครั้งเดียว ไม่เจอได้ 404 |
| PATCH | `/api/events/{id}` | เปลี่ยนสถานะ ส่ง `{"status": "confirmed"}` มา |
| DELETE | `/api/events/{id}` | ลบ (ลบรูปด้วย) ได้ `{"ok": true}` |
| GET | `/api/stats` | ตัวเลขสรุป `{"total", "new", "confirmed", "false_alarm", "today"}` |
| GET | `/snapshots/<ชื่อไฟล์>` | รูปตอนล้ม |
| GET | `/video_feed` | ภาพสดจากกล้อง (ทำใน Step 10) |

GET = ขอดู, PATCH = แก้บางส่วน, DELETE = ลบ

หน้าเว็บ 4 หน้า (Camp ทำหน้าตา เราทำทางเข้าใน `app/main.py`): `/`, `/events`, `/events/{id}`, `/stats`

---

## ขั้นตอน

### Step 1: เตรียมเครื่อง
**📄 ไฟล์ที่ทำ:** ไม่มี (พิมพ์คำสั่งใน terminal)

```bash
git checkout main
git pull
git checkout -b person2/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
- `git pull` ดึงโค้ดล่าสุดของเพื่อนมาก่อน
- `git checkout -b person2/backend` แยกห้องทำงานของเราเอง (branch) จะได้ไม่ชนกับเพื่อน
- `venv` คือกล่องเก็บ library ของโปรเจกต์นี้ ไม่ปนกับเครื่อง
- `pip install` ลง library ทั้งหมดที่โปรเจกต์ใช้

### Step 2: ไฟล์ตั้งค่า
**📄 ไฟล์ที่ทำ:** `.env.example` (แก้), `.env.local` (สร้างใหม่ ห้าม commit), `app/config.py` (เขียนใหม่)

`.env.example`:
```
DATA_FILE=data/falls.json
SNAPSHOT_DIR=data/snapshots
```
แล้วพิมพ์ `cp .env.example .env.local`

`app/config.py`:
```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.local", extra="ignore")

    data_file: str = "data/falls.json"
    snapshot_dir: str = "data/snapshots"


settings = Settings()
```
อธิบายง่าย ๆ:
- ไฟล์นี้คือ **ที่รวมค่าตั้งต้น** ของโปรเจกต์ เช่น เก็บข้อมูลไว้ไฟล์ไหน เก็บรูปไว้โฟลเดอร์ไหน
- มันจะไปอ่านค่าจาก `.env.local` ก่อน ถ้าในนั้นไม่มี ก็ใช้ค่าที่เขียนหลัง `=` ในโค้ด
- ไฟล์อื่นอยากรู้ค่าก็แค่ `from app.config import settings` แล้วเรียก `settings.data_file`
- ข้อดีคือ ถ้าวันหลังอยากย้ายไฟล์ ก็แก้ที่ `.env.local` ที่เดียว ไม่ต้องไล่แก้โค้ด

### Step 3: กำหนดหน้าตาข้อมูล
**📄 ไฟล์ที่ทำ:** `app/schemas.py` (เขียนใหม่)

```python
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Status = Literal["new", "confirmed", "false_alarm"]


class FallEvent(BaseModel):
    id: int
    timestamp: datetime
    track_id: int
    torso_angle: float | None = None
    box_ratio: float | None = None
    snapshot: str | None = None
    status: Status = "new"


class FallEventUpdate(BaseModel):
    status: Status


class Stats(BaseModel):
    total: int
    new: int
    confirmed: int
    false_alarm: int
    today: int
```
อธิบายง่าย ๆ:
- ไฟล์นี้เหมือน **แบบฟอร์ม** บอกว่าข้อมูล 1 ชิ้นต้องมีช่องอะไรบ้าง แต่ละช่องเป็นชนิดอะไร
- `int` = จำนวนเต็ม, `float` = ทศนิยม, `str` = ข้อความ, `| None` = เว้นว่างได้
- `Literal["new", "confirmed", "false_alarm"]` = บังคับว่าต้องเป็น 1 ใน 3 คำนี้เท่านั้น ถ้าหน้าเว็บส่ง `"hello"` มา FastAPI จะตอบ error 422 ให้เองเลย เราไม่ต้องเขียนเช็กเอง
- `FallEvent` = การล้ม 1 ครั้ง, `FallEventUpdate` = ข้อมูลที่ส่งมาตอนเปลี่ยนสถานะ, `Stats` = ตัวเลขสรุป

### Step 4: เก็บข้อมูลลงไฟล์ JSON
**📄 ไฟล์ที่ทำ:** `app/database.py` (เขียนใหม่) — ตอนรันจะสร้าง `data/falls.json` ให้เอง

```python
import json
import os
import threading
from datetime import datetime
from pathlib import Path

from app.config import settings

_lock = threading.Lock()


def _path():
    return Path(settings.data_file)


def load_events():
    p = _path()
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_events(events):
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def add_event(track_id, torso_angle=None, box_ratio=None, snapshot=None):
    with _lock:
        events = load_events()
        event = {
            "id": max((e["id"] for e in events), default=0) + 1,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "track_id": int(track_id),
            "torso_angle": torso_angle,
            "box_ratio": box_ratio,
            "snapshot": snapshot,
            "status": "new",
        }
        events.append(event)
        save_events(events)
        return event


def list_events(status=None, limit=100):
    events = load_events()
    if status:
        events = [e for e in events if e["status"] == status]
    events.sort(key=lambda e: e["id"], reverse=True)
    return events[:limit]


def get_event(event_id):
    return next((e for e in load_events() if e["id"] == event_id), None)
```
อธิบายง่าย ๆ ทีละฟังก์ชัน:
- `load_events()` เปิดไฟล์ JSON อ่านออกมาเป็น list ถ้ายังไม่มีไฟล์ ก็ได้ list ว่าง `[]`
- `save_events(events)` เขียน list ทั้งก้อนกลับลงไฟล์
  - ทำไมต้องเขียนลงไฟล์ `.tmp` ก่อนแล้วค่อย `os.replace`? สมมติไฟดับตอนเขียนไปครึ่งไฟล์ ข้อมูลเก่าจะพังหมด เลยเขียนลงไฟล์สำรองให้เสร็จก่อน แล้วค่อยสลับทีเดียว ไฟล์จริงเลยไม่มีวันพังครึ่ง ๆ
  - `ensure_ascii=False` ให้ภาษาไทยอ่านออกในไฟล์ `indent=2` จัดย่อหน้าให้อ่านง่าย
- `add_event(...)` เพิ่มการล้มใหม่ 1 ครั้ง
  - `id` ใหม่ = id ที่มากที่สุดตอนนี้ + 1 (ยังไม่มีเลยก็เริ่มที่ 1)
  - เวลาใส่ให้อัตโนมัติ สถานะเริ่มต้นเป็น `new`
- `list_events(status, limit)` เอารายการออกมา กรองตามสถานะได้ เรียงใหม่สุดก่อน
- `get_event(id)` หาการล้มที่ id ตรงกัน ไม่เจอก็ได้ `None`

**`_lock` คืออะไร:** กล้องกับหน้าเว็บอาจเขียนไฟล์พร้อมกันพอดี เช่น กล้องกำลังเพิ่มข้อมูล ขณะที่เพื่อนกดลบบนเว็บ ถ้าไม่กันไว้ข้อมูลอาจหาย `with _lock:` เหมือน **กุญแจห้องน้ำ** ใครเข้าไปก่อนคนอื่นต้องรอ ใช้ครอบทุกฟังก์ชันที่ **แก้ไข** ไฟล์

ทำต่อเองให้ครบ (ใช้ `with _lock:` ด้วยทุกตัว):
- `update_event(event_id, status)` หาตัวที่ id ตรง เปลี่ยน status แล้ว `save_events` คืน event (ไม่เจอคืน `None`)
- `delete_event(event_id)` เอาออกจาก list ลบรูปด้วย `(Path(settings.snapshot_dir) / snapshot).unlink(missing_ok=True)` คืน `True` / `False`
- `get_stats()` นับจำนวนแต่ละ status กับ `today` (ตัวที่ `timestamp` ขึ้นต้นด้วยวันที่วันนี้ `date.today().isoformat()`)

ลองทดสอบเร็ว ๆ:
```bash
python -c "from app import database; print(database.add_event(1, 80.0, 1.5))"
```
แล้วเปิด `data/falls.json` ดู ต้องเห็นข้อมูล 1 ก้อน

### Step 5: แก้ไฟล์ที่ยังพูดถึง SQLite / Telegram
**📄 ไฟล์ที่ทำ:** `.gitignore`, `README.md`, `requirements.txt` (แก้)

- `.gitignore`: เปลี่ยน `data/falls.db` เป็น `data/falls.json` แล้วเพิ่ม `data/falls.tmp` กับ `data/clips/*.mp4` (คลิปของ Camp ไฟล์ใหญ่ แชร์ผ่าน Drive แทน)
- `README.md`:
  - บรรทัดแรก ตัดคำว่า "แจ้งเตือนผ่าน Telegram" เปลี่ยนเป็น "แจ้งเตือนผ่านหน้าเว็บ"
  - `database.py คนที่ 2 SQLite` → `JSON`
  - ลบบรรทัด `notifier.py คนที่ 2 Telegram`
  - `falls.db` → `falls.json`
- `requirements.txt`: comment `* SQLite ใช้ sqlite3 ...` → `* เก็บข้อมูลเป็นไฟล์ JSON ใช้ json ที่มากับ Python` และ comment ของ `httpx` เปลี่ยนเป็น "ใช้กับ TestClient ตอนเทสต์" (ยังต้องเก็บ `httpx` ไว้นะ เทสต์ใช้)

### Step 6: ระบบแจ้งเตือนผ่านเว็บ
**📄 ไฟล์ที่ทำ:** `app/database.py` (เพิ่มฟังก์ชัน `list_alerts`)

หลักการ: หน้าเว็บจะจำไว้ว่า "การล้มล่าสุดที่เห็นคือ id เท่าไหร่" แล้วทุก 3 วินาทีก็มาถามเราว่า "มีอันที่ใหม่กว่านี้ไหม"
เหมือนเช็กไลน์กลุ่มว่ามีข้อความใหม่หลังข้อความที่อ่านล่าสุดไหม

```python
def list_alerts(after_id=0):
    events = [e for e in load_events() if e["id"] > after_id and e["status"] == "new"]
    events.sort(key=lambda e: e["id"])
    return events
```
อธิบายง่าย ๆ:
- เอาเฉพาะตัวที่ id มากกว่าที่หน้าเว็บเคยเห็น (`after_id`) และยังเป็น `new` อยู่
- เรียงจากเก่าไปใหม่ หน้าเว็บจะได้แจ้งเตือนตามลำดับเวลา
- ถ้าไม่มีอะไรใหม่ ก็ได้ list ว่าง หน้าเว็บก็ไม่ต้องทำอะไร

ส่วนเด้งเตือน เล่นเสียง ขึ้นแถบแดง เป็นงานของ Camp ฝั่งหน้าเว็บ เราแค่ทำ endpoint `/api/alerts` ให้ใน Step 7

### Step 7: เปิดร้าน (API + ทางเข้าหน้าเว็บ)
**📄 ไฟล์ที่ทำ:** `app/main.py` (เขียนใหม่)

```python
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import database
from app.config import settings
from app.schemas import FallEvent, FallEventUpdate, Stats

app = FastAPI(title="Fall Detection")

Path(settings.snapshot_dir).mkdir(parents=True, exist_ok=True)
app.mount("/snapshots", StaticFiles(directory=settings.snapshot_dir), name="snapshots")
app.mount("/static", StaticFiles(directory="web/static", check_dir=False), name="static")
templates = Jinja2Templates(directory="web/templates")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/alerts", response_model=list[FallEvent])
def api_alerts(after_id: int = 0):
    return database.list_alerts(after_id)


@app.get("/api/events", response_model=list[FallEvent])
def api_list_events(status: str | None = None, limit: int = 100):
    return database.list_events(status, limit)


@app.get("/api/events/{event_id}", response_model=FallEvent)
def api_get_event(event_id: int):
    event = database.get_event(event_id)
    if event is None:
        raise HTTPException(404, "ไม่พบข้อมูล")
    return event


# ---------- หน้าเว็บ (หน้าตาเป็นของ Camp) ----------
@app.get("/", response_class=HTMLResponse)
def page_index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/events/{event_id}", response_class=HTMLResponse)
def page_event_detail(request: Request, event_id: int):
    return templates.TemplateResponse(request, "event_detail.html", {"event_id": event_id})
```
อธิบายง่าย ๆ:
- `app = FastAPI()` คือการเปิดร้าน
- `@app.get("/api/health")` คือการติดป้ายว่า "ถ้ามีคนมาที่ `/api/health` ให้ทำฟังก์ชันข้างล่างนี้" สิ่งที่ `return` คือสิ่งที่ส่งกลับไป (FastAPI แปลงเป็น JSON ให้เอง)
- `{event_id}` ใน path คือช่องว่างให้เติม เช่น `/api/events/7` → `event_id = 7`
- `after_id: int = 0` ที่อยู่ในวงเล็บแต่ไม่อยู่ใน path จะมาจากท้าย URL เช่น `/api/alerts?after_id=5`
- `response_model=FallEvent` บอกว่าส่งกลับตามแบบฟอร์มใน Step 3 FastAPI จะเช็กให้ว่าข้อมูลครบไหม
- `HTTPException(404, ...)` = ตอบกลับว่า "หาไม่เจอ"
- `app.mount("/snapshots", ...)` ทำให้เปิดรูปในโฟลเดอร์ `data/snapshots/` ผ่านเว็บได้
- `templates.TemplateResponse(request, "index.html")` เอาไฟล์ HTML ของ Camp ใน `web/templates/` มาแสดง

ทำต่อเองให้ครบ:
- `PATCH /api/events/{event_id}` รับ `body: FallEventUpdate` → `database.update_event(event_id, body.status)` (ไม่เจอ 404)
- `DELETE /api/events/{event_id}` → `database.delete_event` (ไม่เจอ 404) คืน `{"ok": True}`
- `GET /api/stats` (`response_model=Stats`) → `database.get_stats()`
- หน้า `/events` → `events.html` และ `/stats` → `stats.html`

### Step 8: ลองเล่นเอง (ยังไม่ต้องมีกล้อง)
**📄 ไฟล์ที่ทำ:** ไม่มี (รันคำสั่ง ข้อมูลปลอมจะไปอยู่ใน `data/falls.json`)

```bash
python -c "from app import database; [database.add_event(i, 70 + i, 1.3) for i in range(1, 6)]"
uvicorn app.main:app --reload
```
- บรรทัดแรก เพิ่มการล้มปลอม 5 ครั้ง
- บรรทัดสอง เปิดเซิร์ฟเวอร์ (`--reload` = แก้โค้ดแล้วรีสตาร์ตให้เอง)
- เปิด `http://127.0.0.1:8000/docs` จะเจอหน้าที่ FastAPI ทำให้ฟรี กดลองทุก API ได้เลย ลอง `/api/alerts` ใส่ `after_id=3` ต้องได้ id 4 กับ 5
- หน้า `/` จะ error จนกว่า Camp จะทำไฟล์ HTML ไม่ต้องตกใจ

### Step 9: เขียนเทสต์
**📄 ไฟล์ที่ทำ:** `tests/test_api.py` (เขียนใหม่)

```python
import pytest
from fastapi.testclient import TestClient

from app import database
from app.config import settings
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_file", str(tmp_path / "falls.json"))
    monkeypatch.setattr(settings, "snapshot_dir", str(tmp_path))
    return TestClient(app)


def test_empty(client):
    assert client.get("/api/events").json() == []


def test_alerts_only_newer(client):
    database.add_event(1)
    database.add_event(2)
    alerts = client.get("/api/alerts?after_id=1").json()
    assert [a["id"] for a in alerts] == [2]


def test_not_found(client):
    assert client.get("/api/events/999").status_code == 404
```
อธิบายง่าย ๆ:
- เทสต์ = โค้ดที่คอยเช็กว่าโค้ดเรายังทำงานถูก แก้อะไรไปแล้วรันเทสต์ ถ้าผ่านหมดก็สบายใจ
- `TestClient` เหมือนหน้าเว็บปลอม ยิง API ใส่เราได้โดยไม่ต้องเปิดเซิร์ฟเวอร์จริง
- `fixture client` สลับไปใช้ไฟล์ JSON ชั่วคราว (`tmp_path`) ข้อมูลจริงใน `data/falls.json` จะไม่โดนยุ่ง
- `assert` = "ต้องเป็นแบบนี้นะ" ถ้าไม่ใช่ เทสต์จะแดง

เพิ่มเองให้ครบ: PATCH เปลี่ยนสถานะ, PATCH ด้วยสถานะมั่ว ๆ (ต้องได้ 422), alert หายไปหลังเปลี่ยนเป็น `confirmed`, DELETE, `/api/stats`
```bash
pytest tests/test_api.py -v
```

### Step 10: ต่อกับกล้อง (รอคนที่ 1 ทำ `pipeline.py` เสร็จก่อน)
**📄 ไฟล์ที่ทำ:** `app/main.py` (แก้: เพิ่ม `lifespan` และ `/video_feed`) — ห้ามแก้ `app/pipeline.py` เพราะเป็นของคนที่ 1

```python
import threading
import time
from contextlib import asynccontextmanager

from fastapi.responses import StreamingResponse

from app import pipeline


@asynccontextmanager
async def lifespan(app):
    stop = threading.Event()
    threading.Thread(target=pipeline.run, args=(stop,), daemon=True).start()
    yield
    stop.set()

app = FastAPI(title="Fall Detection", lifespan=lifespan)


@app.get("/video_feed")
def video_feed():
    def frames():
        while True:
            jpg = pipeline.get_latest_jpeg()
            if jpg:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
            time.sleep(0.05)
    return StreamingResponse(frames(), media_type="multipart/x-mixed-replace; boundary=frame")
```
อธิบายง่าย ๆ:
- `lifespan` = สิ่งที่ทำตอนเปิดร้าน กับตอนปิดร้าน
  - ก่อน `yield` (ตอนเปิด): สั่งให้กล้องเริ่มทำงานใน **thread** (เหมือนจ้างพนักงานอีกคนมาเฝ้ากล้อง ร้านเราจะได้รับลูกค้าไปพร้อมกันได้)
  - หลัง `yield` (ตอนปิด): บอกกล้องให้หยุด
- รวมกล้องกับเว็บเป็นโปรแกรมเดียว → `_lock` ตัวเดียวก็กันไฟล์ JSON พังได้
- `/video_feed` ส่งรูป JPEG ต่อกันรัว ๆ ทุก 0.05 วินาที เบราว์เซอร์ก็เห็นเป็นวิดีโอ Camp แค่ใส่ `<img src="/video_feed">` ก็เห็นภาพสด
- เทสต์ใน Step 9 ใช้ `TestClient(app)` แบบไม่มี `with` เลยไม่เรียก `lifespan` กล้องไม่เปิดตอนเทสต์ ดีแล้ว

### Step 11: ส่งงาน
**📄 ไฟล์ที่ทำ:** ไม่มี (git)

```bash
pytest tests/
git add app/config.py app/schemas.py app/database.py app/main.py \
        tests/test_api.py .env.example .gitignore README.md requirements.txt
git commit -m "backend: JSON storage, API, web alerts"
git push -u origin person2/backend
```
แล้วไปเปิด Pull Request เข้า `main` บน GitHub บอก Camp ว่า API พร้อมแล้ว

---

## ลำดับเวลา
- **ทำได้ทันที:** Step 1–9 (ไม่ต้องรอใคร)
- **รอคนที่ 1:** Step 10 (ต้องมี `pipeline.run` กับ `pipeline.get_latest_jpeg`)
- **Camp รอเรา:** Camp จะต่อหน้าเว็บกับของจริงได้หลังเราทำ Step 7 เสร็จ ทำ Step 7 ก่อนแล้ว push ไว้ Camp จะได้ไม่ต้องรอนาน
