# งานคนที่ 3 (Camp) — หน้าเว็บ 4 หน้า + แจ้งเตือนบนเว็บ + คลิปทดสอบ + รายงาน

ไฟล์ที่รับผิดชอบ: ทุกอย่างใน `web/` และ `docs/` (ยกเว้น `docs/mark.md`, `docs/ART_code_review.md`), คลิปใน `data/clips/`

> ไม่ใช้ Telegram แล้วนะ **การแจ้งเตือนทั้งหมดอยู่บนหน้าเว็บของเรา** (แถบแดง + เสียง + แจ้งเตือนของเบราว์เซอร์) งานนี้เลยสำคัญขึ้นอีก

## ตอนนี้โปรเจกต์มีอะไรแล้ว

| ส่วน | สถานะ |
|---|---|
| `app/camera.py` เลือกกล้อง Iriun → กล้องโน้ตบุ๊ก → `Not found camera` | เสร็จ |
| `app/detector.py` YOLO pose + tracking เจอคน + โครงกระดูก | เสร็จ |
| มุมลำตัว / อัตราส่วนกรอบ | คนที่ 1 ทำแล้ว รอ merge |
| `fall_logic.py`, `pipeline.py` (ตัดสินว่าล้ม + loop หลัก) | คนที่ 1 ยังไม่ทำ |
| API + เก็บข้อมูล JSON | Mark กำลังทำ (ดู `docs/mark.md`) |
| `web/` | ว่าง |

**ภาพรวมงานของเรา:** กล้องเจอคนล้ม → Mark จดลงไฟล์ → หน้าเว็บเราถาม Mark ทุก 3 วินาทีว่า "มีคนล้มใหม่ไหม" → ถ้ามี เราเด้งแจ้งเตือนให้คนดูรู้ทันที

ข้อมูลเก็บเป็นไฟล์ JSON (`data/falls.json`) แต่เราไม่ต้องไปเปิดไฟล์นี้เอง ขอผ่าน API ของ Mark อย่างเดียวพอ

---

## ข้อตกลงกลาง (ทั้ง 3 คนต้องใช้ตรงกัน)

### 1) หน้าตาข้อมูลการล้ม 1 ครั้ง
```json
{
  "id": 1,
  "timestamp": "2026-11-16T14:03:22",
  "track_id": 3,
  "torso_angle": 78.5,
  "box_ratio": 1.42,
  "snapshot": "fall_20261116_140322_id3.jpg",
  "status": "new"
}
```
- `id` เลขลำดับการล้ม ไม่ซ้ำกัน ยิ่งใหม่ยิ่งเลขเยอะ
- `timestamp` เวลาที่ล้ม
- `track_id` เลขประจำตัวคนในกล้อง
- `torso_angle` ลำตัวเอียงกี่องศา (0 = ยืนตรง, 90 = นอนราบ)
- `box_ratio` กรอบรอบตัว กว้าง ÷ สูง
- `snapshot` ชื่อรูปตอนล้ม เปิดดูได้ที่ `/snapshots/<snapshot>`
- `status`: `new` (ยังไม่มีใครดู), `confirmed` (ล้มจริง), `false_alarm` (แจ้งเตือนผิด)

`torso_angle`, `box_ratio`, `snapshot` อาจเป็น `null` (ไม่มีค่า) ได้ หน้าเว็บต้องรับมือด้วย เช่น แสดง `-`

### 2) API ที่หน้าเว็บเรียกได้ (Mark ทำ)
API = ช่องทางขอข้อมูลจาก Mark เหมือนสั่งอาหารตามเมนู เราเรียก path ไหนก็ได้ข้อมูลแบบนั้นกลับมา

| Method | Path | ได้อะไร |
|---|---|---|
| GET | `/api/alerts?after_id=5` | **ตัวแจ้งเตือน** การล้มใหม่ที่ `id` มากกว่า 5 และยังเป็น `new` |
| GET | `/api/events?status=new&limit=50` | รายการการล้ม ใหม่สุดก่อน |
| GET | `/api/events/{id}` | การล้มครั้งเดียว (ไม่เจอได้ 404) |
| PATCH | `/api/events/{id}` | ส่ง `{"status": "confirmed"}` เปลี่ยนสถานะ |
| DELETE | `/api/events/{id}` | ลบ ได้ `{"ok": true}` |
| GET | `/api/stats` | `{"total", "new", "confirmed", "false_alarm", "today"}` |
| GET | `/video_feed` | ภาพสดจากกล้อง ใส่ใน `<img>` ได้เลย (มีหลัง Mark ทำ Step 10) |

GET = ขอดู, PATCH = แก้บางส่วน, DELETE = ลบ

### 3) หน้าเว็บ 4 หน้า (Mark ทำทางเข้าใน `app/main.py`, เราทำหน้าตา)

| URL | ไฟล์ของเรา | หน้า |
|---|---|---|
| `/` | `web/templates/index.html` | หน้าหลัก ภาพสด + แจ้งเตือน |
| `/events` | `web/templates/events.html` | ประวัติการล้ม |
| `/events/{id}` | `web/templates/event_detail.html` | รายละเอียด 1 ครั้ง (ได้ตัวแปร `event_id` มาให้) |
| `/stats` | `web/templates/stats.html` | สถิติ + กราฟ |

ไฟล์ CSS / JS / รูป / เสียง อยู่ใน `web/static/` เรียกผ่าน `/static/...`

### 4) ไฟล์ทั้งหมดที่เราจะสร้าง
```
web/
├── dev_server.py            เซิร์ฟเวอร์ชั่วคราว (ลบก่อนส่ง PR)
├── templates/
│   ├── base.html            โครงหน้า + เมนู + ระบบแจ้งเตือน (ทุกหน้าใช้)
│   ├── index.html           หน้า 1 หน้าหลัก
│   ├── events.html          หน้า 2 ประวัติ
│   ├── event_detail.html    หน้า 3 รายละเอียด
│   └── stats.html           หน้า 4 สถิติ
└── static/
    ├── css/style.css
    ├── js/app.js            ฟังก์ชันที่ใช้ร่วมกันทุกหน้า
    ├── js/alerts.js         ระบบแจ้งเตือน
    ├── sound/alert.mp3      เสียงแจ้งเตือน
    ├── no-image.png         รูปแทนเมื่อไม่มี snapshot
    └── mock_events.json     ข้อมูลปลอม (ลบก่อนส่ง PR)
data/clips/
├── fall_01.mp4 ...          คลิปทดสอบ (ไม่ขึ้น git แชร์ผ่าน Drive)
└── labels.csv               เฉลยว่าคลิปไหนล้ม
docs/
├── report.md                รายงาน
├── images/                  ภาพหน้าจอ / กราฟ / diagram
└── slides/                  สไลด์นำเสนอ
```

---

## ขั้นตอน

### Step 1: เตรียมเครื่อง
**📄 ไฟล์ที่ทำ:** ไม่มี (พิมพ์คำสั่งใน terminal)

```bash
git checkout main
git pull
git checkout -b person3/web
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
- `git pull` ดึงโค้ดล่าสุดของเพื่อนมาก่อน
- `git checkout -b person3/web` แยกห้องทำงานของเราเอง (branch) จะได้ไม่ชนกับเพื่อน
- `venv` คือกล่องเก็บ library ของโปรเจกต์นี้ ไม่ปนกับเครื่อง
- `pip install` ลง library ทั้งหมดที่โปรเจกต์ใช้

### Step 2: ข้อมูลปลอม + เซิร์ฟเวอร์ชั่วคราว (เริ่มทำเว็บได้เลย ไม่ต้องรอ Mark)
**📄 ไฟล์ที่ทำ:** `web/static/mock_events.json` (สร้างใหม่), `web/dev_server.py` (สร้างใหม่), รูปตัวอย่างใส่ใน `data/snapshots/`

`web/static/mock_events.json` — ใส่สัก 8–10 อัน วันต่างกัน สถานะต่างกัน:
```json
[
  {"id": 1, "timestamp": "2026-11-14T09:12:05", "track_id": 1, "torso_angle": 82.1,
   "box_ratio": 1.55, "snapshot": "sample1.jpg", "status": "confirmed"},
  {"id": 2, "timestamp": "2026-11-15T18:40:51", "track_id": 4, "torso_angle": 65.0,
   "box_ratio": 1.10, "snapshot": "sample2.jpg", "status": "false_alarm"},
  {"id": 3, "timestamp": "2026-11-16T14:03:22", "track_id": 3, "torso_angle": 78.5,
   "box_ratio": 1.42, "snapshot": "sample3.jpg", "status": "new"}
]
```
หารูปอะไรก็ได้ ตั้งชื่อ `sample1.jpg`, `sample2.jpg`, … ใส่ใน `data/snapshots/` (โฟลเดอร์นี้ไม่ขึ้น git)

`web/dev_server.py`:
```python
"""เซิร์ฟเวอร์ชั่วคราว ใช้ระหว่างรอ API จริงของ Mark
รัน: uvicorn web.dev_server:app --reload   แล้วเปิด http://127.0.0.1:8000
"""
import json
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

WEB = Path(__file__).parent
app = FastAPI()
app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")
app.mount("/snapshots", StaticFiles(directory="data/snapshots"), name="snapshots")
templates = Jinja2Templates(directory=WEB / "templates")
EVENTS = json.loads((WEB / "static" / "mock_events.json").read_text(encoding="utf-8"))


@app.get("/api/alerts")
def alerts(after_id: int = 0):
    return [e for e in EVENTS if e["id"] > after_id and e["status"] == "new"]


@app.get("/api/events")
def list_events(status: str | None = None, limit: int = 100):
    events = [e for e in EVENTS if not status or e["status"] == status]
    return sorted(events, key=lambda e: e["id"], reverse=True)[:limit]


@app.get("/api/events/{event_id}")
def get_event(event_id: int):
    for e in EVENTS:
        if e["id"] == event_id:
            return e
    raise HTTPException(404, "ไม่พบข้อมูล")


@app.patch("/api/events/{event_id}")
def update_event(event_id: int, body: dict):
    e = get_event(event_id)
    e["status"] = body["status"]
    return e


@app.delete("/api/events/{event_id}")
def delete_event(event_id: int):
    EVENTS.remove(get_event(event_id))
    return {"ok": True}


@app.get("/api/stats")
def stats():
    count = lambda s: sum(e["status"] == s for e in EVENTS)
    today = date.today().isoformat()
    return {"total": len(EVENTS), "new": count("new"), "confirmed": count("confirmed"),
            "false_alarm": count("false_alarm"),
            "today": sum(e["timestamp"].startswith(today) for e in EVENTS)}


@app.post("/dev/fake-fall")
def fake_fall():
    """กดใน /docs เพื่อจำลองว่ามีคนล้มใหม่ ไว้ทดสอบแจ้งเตือน"""
    event = {"id": max((e["id"] for e in EVENTS), default=0) + 1,
             "timestamp": datetime.now().isoformat(timespec="seconds"),
             "track_id": 9, "torso_angle": 85.0, "box_ratio": 1.6,
             "snapshot": None, "status": "new"}
    EVENTS.append(event)
    return event


@app.get("/")
def page_index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/events")
def page_events(request: Request):
    return templates.TemplateResponse(request, "events.html")


@app.get("/events/{event_id}")
def page_event_detail(request: Request, event_id: int):
    return templates.TemplateResponse(request, "event_detail.html", {"event_id": event_id})


@app.get("/stats")
def page_stats(request: Request):
    return templates.TemplateResponse(request, "stats.html")
```
อธิบายง่าย ๆ:
- ไฟล์นี้คือ **Mark ตัวปลอม** ทำ API ทุกตัวเหมือนของจริง (path เดียวกันเป๊ะ) แต่เอาข้อมูลมาจาก `mock_events.json`
- ข้อดีคือเราทำหน้าเว็บได้เลยไม่ต้องรอ Mark พอของจริงเสร็จก็ลบไฟล์นี้ทิ้ง หน้าเว็บไม่ต้องแก้สักบรรทัด
- `@app.get("/api/events")` = ติดป้ายว่า "ใครมาที่ path นี้ ให้ทำฟังก์ชันข้างล่าง" สิ่งที่ `return` คือคำตอบที่ส่งกลับไป
- `/dev/fake-fall` มีแค่ในตัวปลอมนี้ ใช้กดจำลองว่ามีคนล้ม ไว้ทดสอบแจ้งเตือน (เปิด `http://127.0.0.1:8000/docs` แล้วกด Try it out)
- ข้อมูลอยู่ในหน่วยความจำ ปิดเซิร์ฟเวอร์แล้วจะกลับเป็นเหมือนเดิม

รันจากโฟลเดอร์โปรเจกต์:
```bash
uvicorn web.dev_server:app --reload
```

### Step 3: โครงหน้า + ฟังก์ชันที่ใช้ร่วมกัน
**📄 ไฟล์ที่ทำ:** `web/templates/base.html`, `web/static/js/app.js`, `web/static/css/style.css` (สร้างใหม่ทั้ง 3 ไฟล์)

`web/templates/base.html`:
```html
<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Fall Detection{% endblock %}</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div id="alert" class="alert-banner" hidden>
    ⚠️ ตรวจพบคนล้ม! <a id="alert-link">ดูรายละเอียด</a>
    <button onclick="closeAlert()">ปิด</button>
  </div>

  <nav class="nav">
    <a href="/">หน้าหลัก</a>
    <a href="/events">ประวัติ</a>
    <a href="/stats">สถิติ</a>
    <button id="enable-alert" onclick="enableAlerts()">🔔 เปิดการแจ้งเตือน</button>
  </nav>

  <main class="container">
    {% block content %}{% endblock %}
  </main>

  <script src="/static/js/app.js"></script>
  <script src="/static/js/alerts.js"></script>
  {% block scripts %}{% endblock %}
</body>
</html>
```
อธิบายง่าย ๆ:
- นี่คือ **แม่แบบ** ของทุกหน้า ส่วนที่ทุกหน้าเหมือนกัน (เมนู, แถบแจ้งเตือน) เขียนไว้ที่นี่ที่เดียว
- `{% block content %}{% endblock %}` คือ **ช่องว่าง** ที่แต่ละหน้ามาเติมเนื้อหาของตัวเอง
- หน้าอื่นเริ่มด้วย `{% extends "base.html" %}` = "ใช้แม่แบบนี้นะ" แล้วเขียนเฉพาะ `{% block content %}...{% endblock %}`
- แถบแจ้งเตือนอยู่ใน base เลย **แปลว่าเปิดหน้าไหนอยู่ก็ได้รับแจ้งเตือน** ไม่ใช่แค่หน้าหลัก
- `<meta name="viewport" ...>` ทำให้เปิดในมือถือแล้วไม่เล็กจิ๋ว

`web/static/js/app.js`:
```javascript
async function fetchJSON(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${url}`);
  return res.json();
}

const STATUS_TEXT = { new: "ใหม่", confirmed: "ล้มจริง", false_alarm: "แจ้งเตือนผิด" };

function formatTime(iso) {
  return new Date(iso).toLocaleString("th-TH");
}

function statusBadge(status) {
  return `<span class="badge badge-${status}">${STATUS_TEXT[status]}</span>`;
}

function snapshotUrl(event) {
  return event.snapshot ? `/snapshots/${event.snapshot}` : "/static/no-image.png";
}
```
อธิบายง่าย ๆ:
- `fetchJSON(url)` = ไปขอข้อมูลจาก API แล้วแปลงเป็น object ใช้ต่อได้เลย ถ้า error (เช่น 404) จะโยน error ออกมา
  - `async` / `await` = "รอให้ข้อมูลมาก่อนค่อยทำบรรทัดต่อไป" เพราะขอข้อมูลผ่านเน็ตต้องใช้เวลานิดนึง
- `STATUS_TEXT` แปลง `new` → "ใหม่" ให้คนอ่านเข้าใจ
- `formatTime` แปลง `2026-11-16T14:03:22` เป็นวันเวลาแบบไทย
- `statusBadge` สร้างป้ายสีตามสถานะ (สีกำหนดใน CSS)
- `snapshotUrl` ถ้าไม่มีรูปก็ใช้รูปสำรองแทน หน้าเว็บจะได้ไม่มีรูปแตก

`web/static/css/style.css`: ใส่สีป้าย 3 แบบ (`.badge-new` แดง, `.badge-confirmed` ส้ม, `.badge-false_alarm` เทา), `.alert-banner` แถบแดงติดด้านบนจอ (`position: sticky; top: 0`), ตาราง, การ์ด และ `@media (max-width: 600px) { ... }` ให้ดูในมือถือได้

### Step 4: ระบบแจ้งเตือน (หัวใจของงานเรา)
**📄 ไฟล์ที่ทำ:** `web/static/js/alerts.js` (สร้างใหม่), `web/static/sound/alert.mp3` (หาไฟล์เสียงมาใส่)

หลักการ: จำไว้ว่า "การล้มล่าสุดที่เห็นแล้วคือ id เท่าไหร่" แล้วทุก 3 วินาทีไปถาม Mark ว่ามีอันใหม่กว่านี้ไหม
เหมือนเช็กไลน์กลุ่มว่ามีข้อความใหม่หลังข้อความที่อ่านล่าสุดไหม

```javascript
let lastSeenId = null;
const sound = new Audio("/static/sound/alert.mp3");

async function initAlerts() {
  const latest = await fetchJSON("/api/events?limit=1");
  lastSeenId = latest.length ? latest[0].id : 0;
  setInterval(checkAlerts, 3000);
}

async function checkAlerts() {
  const alerts = await fetchJSON(`/api/alerts?after_id=${lastSeenId}`);
  if (alerts.length === 0) return;

  const newest = alerts[alerts.length - 1];
  lastSeenId = newest.id;
  showAlert(newest);
}

function showAlert(event) {
  document.getElementById("alert").hidden = false;
  document.getElementById("alert-link").href = `/events/${event.id}`;
  sound.play().catch(() => {});
  if (Notification.permission === "granted") {
    new Notification("⚠️ ตรวจพบคนล้ม!", { body: `เวลา ${formatTime(event.timestamp)}` });
  }
  document.dispatchEvent(new Event("fall-alert"));
}

function closeAlert() {
  document.getElementById("alert").hidden = true;
}

async function enableAlerts() {
  await Notification.requestPermission();
  sound.play().then(() => sound.pause()).catch(() => {});
  document.getElementById("enable-alert").hidden = true;
}

initAlerts();
```
อธิบายง่าย ๆ:
- `initAlerts()` ตอนเปิดหน้า ไปดูว่าตอนนี้การล้มล่าสุด id อะไร จำไว้เป็น `lastSeenId` (ของเก่าจะได้ไม่เด้งเตือนซ้ำทุกครั้งที่เปิดหน้า) แล้วตั้งให้ `checkAlerts` ทำงานทุก 3000 มิลลิวินาที (= 3 วินาที)
- `checkAlerts()` ถาม Mark ว่า "มีอันที่ใหม่กว่า `lastSeenId` ไหม" ถ้าไม่มีก็จบ ถ้ามีก็จำ id ใหม่แล้วเรียก `showAlert`
- `showAlert()` ทำ 3 อย่าง:
  1. โชว์แถบแดงด้านบน พร้อมลิงก์ไปหน้ารายละเอียด
  2. เล่นเสียง
  3. เด้งแจ้งเตือนของเบราว์เซอร์ (ขึ้นมุมจอ เห็นแม้จะเปิดแท็บอื่นอยู่)
  - บรรทัด `dispatchEvent(new Event("fall-alert"))` = ตะโกนบอกหน้าอื่น ๆ ว่ามีคนล้มนะ หน้าหลักจะได้รีเฟรชรายการ (ดู Step 5)
- `enableAlerts()` ทำไมต้องมีปุ่ม "เปิดการแจ้งเตือน"? เพราะเบราว์เซอร์ **ไม่ยอมให้เว็บเล่นเสียงหรือเด้งแจ้งเตือนเอง** จนกว่าผู้ใช้จะกดอะไรสักอย่างก่อน (กันเว็บโฆษณาเปิดเสียงใส่) เลยให้กดปุ่มนี้ 1 ครั้งตอนเริ่มใช้
- แจ้งเตือนของเบราว์เซอร์ใช้ได้เมื่อเปิดผ่าน `http://127.0.0.1` หรือ `localhost` ถ้าเปิดจากมือถือผ่าน IP ของคอม จะได้แค่แถบแดง + เสียง (ข้อจำกัดของเบราว์เซอร์ ไม่ใช่บั๊กเรา)

ทดสอบ: เปิดหน้าเว็บ → กด "เปิดการแจ้งเตือน" → ไปที่ `/docs` กด `/dev/fake-fall` → ภายใน 3 วินาทีต้องมีแถบแดง + เสียง + แจ้งเตือนมุมจอ

### Step 5: หน้า 1 หน้าหลัก
**📄 ไฟล์ที่ทำ:** `web/templates/index.html` (สร้างใหม่)

มี 3 ส่วน: ภาพสดจากกล้อง, การ์ดตัวเลขสรุป 4 ใบ, การล้ม 5 ครั้งล่าสุด
```html
{% extends "base.html" %}
{% block content %}
<img id="live" src="/video_feed" alt="ภาพสด"
     onerror="this.hidden = true; document.getElementById('no-camera').hidden = false">
<div id="no-camera" class="no-camera" hidden>ยังไม่มีภาพจากกล้อง</div>

<div id="stats" class="cards"></div>

<h2>ล่าสุด</h2>
<ul id="latest"></ul>
{% endblock %}

{% block scripts %}
<script>
async function loadDashboard() {
  const stats = await fetchJSON("/api/stats");
  document.getElementById("stats").innerHTML = `
    <div class="card">วันนี้<b>${stats.today}</b></div>
    <div class="card">ทั้งหมด<b>${stats.total}</b></div>
    <div class="card">ล้มจริง<b>${stats.confirmed}</b></div>
    <div class="card">แจ้งเตือนผิด<b>${stats.false_alarm}</b></div>`;

  const events = await fetchJSON("/api/events?limit=5");
  document.getElementById("latest").innerHTML = events.map(e => `
    <li><a href="/events/${e.id}">${formatTime(e.timestamp)}</a> ${statusBadge(e.status)}</li>
  `).join("");
}

loadDashboard();
document.addEventListener("fall-alert", loadDashboard);
</script>
{% endblock %}
```
อธิบายง่าย ๆ:
- `<img src="/video_feed">` ภาพสดจากกล้อง แค่นี้เลย (Mark ทำฝั่งส่งภาพให้)
- `onerror` ถ้ายังไม่มีกล้อง (โหลดภาพไม่ได้) ก็ซ่อนรูป แล้วโชว์กล่อง "ยังไม่มีภาพจากกล้อง" แทน
- `loadDashboard()` ขอตัวเลขสรุปกับ 5 รายการล่าสุด แล้วเอามาเขียนลงหน้า
  - `` `...${stats.today}...` `` คือการเอาค่าตัวแปรมาแปะในข้อความ HTML
  - `events.map(e => ...)` = เอาแต่ละรายการมาแปลงเป็น `<li>` 1 บรรทัด แล้ว `.join("")` ต่อกันเป็นก้อนเดียว
- `addEventListener("fall-alert", loadDashboard)` = พอได้ยิน alerts.js ตะโกนว่ามีคนล้ม ก็โหลดตัวเลขใหม่ทันที ไม่ต้องกดรีเฟรช

### Step 6: หน้า 2 ประวัติการล้ม
**📄 ไฟล์ที่ทำ:** `web/templates/events.html` (สร้างใหม่)

- ตาราง: รูปย่อ, เวลา, ID คน, มุมลำตัว, สถานะ
- dropdown `<select id="filter">` กรองสถานะ: ทั้งหมด / ใหม่ / ล้มจริง / แจ้งเตือนผิด
- คลิกแถวไปหน้ารายละเอียด
- ถ้าไม่มีข้อมูลเลย แสดง "ยังไม่มีการล้ม"

```javascript
async function load() {
  const status = document.getElementById("filter").value;
  const url = status ? `/api/events?status=${status}` : "/api/events";
  const events = await fetchJSON(url);
  document.getElementById("rows").innerHTML = events.map(e => `
    <tr onclick="location.href='/events/${e.id}'">
      <td><img class="thumb" src="${snapshotUrl(e)}"></td>
      <td>${formatTime(e.timestamp)}</td>
      <td>${e.track_id}</td>
      <td>${e.torso_angle ?? "-"}</td>
      <td>${statusBadge(e.status)}</td>
    </tr>`).join("");
}

document.getElementById("filter").addEventListener("change", load);
load();
document.addEventListener("fall-alert", load);
```
อธิบายง่าย ๆ:
- อ่านค่าที่เลือกใน dropdown ถ้าเลือกสถานะก็ต่อท้าย URL ว่า `?status=...` ถ้าเลือก "ทั้งหมด" ก็ไม่ต่อ
- แต่ละรายการแปลงเป็น 1 แถวในตาราง (`<tr>`) กดแถวไหนก็ไปหน้ารายละเอียดของอันนั้น
- `e.torso_angle ?? "-"` = ถ้าไม่มีค่า (`null`) ให้แสดง `-` แทน
- `addEventListener("change", load)` = เปลี่ยน dropdown เมื่อไหร่ โหลดใหม่ทันที

### Step 7: หน้า 3 รายละเอียด
**📄 ไฟล์ที่ทำ:** `web/templates/event_detail.html` (สร้างใหม่)

- แสดงรูปเต็ม, เวลา, ID, มุมลำตัว, อัตราส่วนกรอบ, สถานะ
- ปุ่ม "✅ ล้มจริง" / "❌ แจ้งเตือนผิด" / "🗑 ลบ"
- ถ้า id ไม่มีอยู่จริง (404) แสดง "ไม่พบข้อมูล"

```javascript
const EVENT_ID = {{ event_id }};

async function setStatus(status) {
  await fetchJSON(`/api/events/${EVENT_ID}`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
  load();
}

async function remove() {
  if (!confirm("ลบรายการนี้?")) return;
  await fetchJSON(`/api/events/${EVENT_ID}`, { method: "DELETE" });
  location.href = "/events";
}
```
อธิบายง่าย ๆ:
- `{{ event_id }}` ฝั่ง Python (Mark) เติมเลข id มาให้ตอนสร้างหน้า เช่น เปิด `/events/7` บรรทัดนี้จะกลายเป็น `const EVENT_ID = 7;`
- `setStatus("confirmed")` ส่งไปบอก Mark ว่าเปลี่ยนสถานะเป็นอันนี้นะ (method `PATCH` = แก้บางส่วน) เสร็จแล้วโหลดหน้าใหม่ให้เห็นสถานะใหม่
  - ปุ่มใน HTML ก็แค่ `<button onclick="setStatus('confirmed')">✅ ล้มจริง</button>`
- `remove()` ถามยืนยันก่อน (`confirm` เด้งกล่อง OK/Cancel) กด OK ถึงจะลบ แล้วกลับไปหน้าประวัติ
- ทำไมการกด "ล้มจริง / แจ้งเตือนผิด" สำคัญ? เพราะตัวเลขพวกนี้เอาไปใช้ในรายงาน (ระบบเตือนผิดบ่อยแค่ไหน)
- ต้องเขียน `load()` เองด้วย: `fetchJSON(`/api/events/${EVENT_ID}`)` แล้วเอาข้อมูลมาแสดง ใช้ `try { ... } catch { ... }` ถ้า error ให้แสดง "ไม่พบข้อมูล"

### Step 8: หน้า 4 สถิติ
**📄 ไฟล์ที่ทำ:** `web/templates/stats.html` (สร้างใหม่)

- โหลด Chart.js (library วาดกราฟ) ใส่ใน `{% block scripts %}`:
  `<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>`
- **กราฟแท่ง** จำนวนการล้มต่อวัน
- **กราฟวงกลม** สัดส่วน ล้มจริง / แจ้งเตือนผิด / ยังไม่ตรวจ (จาก `/api/stats`)
- ตัวเลข **อัตราแจ้งเตือนผิด** = `false_alarm / (confirmed + false_alarm)` ใส่ในรายงานได้

```javascript
const events = await fetchJSON("/api/events?limit=1000");
const perDay = {};
for (const e of events) {
  const day = e.timestamp.slice(0, 10);
  perDay[day] = (perDay[day] || 0) + 1;
}
const days = Object.keys(perDay).sort();

new Chart(document.getElementById("daily"), {
  type: "bar",
  data: { labels: days, datasets: [{ label: "จำนวนการล้ม", data: days.map(d => perDay[d]) }] },
});
```
อธิบายง่าย ๆ:
- ขอการล้มทั้งหมดมา แล้วนับเองว่าแต่ละวันกี่ครั้ง
  - `e.timestamp.slice(0, 10)` ตัดเอาแค่ 10 ตัวแรก `2026-11-16T14:03:22` → `2026-11-16` (เหลือแค่วันที่)
  - `perDay[day] = (perDay[day] || 0) + 1` = วันนี้เคยนับไว้เท่าไหร่ (ไม่เคยก็ 0) บวกเพิ่ม 1
- `new Chart(...)` วาดกราฟลงใน `<canvas id="daily"></canvas>` บอกแค่ว่าเป็นกราฟแท่ง (`bar`) แกนล่างคือวัน ความสูงคือจำนวน
- กราฟวงกลมก็ทำแบบเดียวกัน เปลี่ยน `type: "pie"` แล้วใช้ตัวเลขจาก `/api/stats`

### Step 9: ต่อกับของจริงของ Mark
**📄 ไฟล์ที่ทำ:** ลบ `web/dev_server.py` และ `web/static/mock_events.json`

ทำเมื่อ Mark push `app/main.py` ขึ้นมาแล้ว:
```bash
git checkout main && git pull
git checkout person3/web && git merge main
uvicorn app.main:app --reload
```
- `git merge main` = ดึงงานของ Mark มารวมกับของเรา
- เปิดทุกหน้า ข้อมูลต้องขึ้นเหมือนตอนใช้ตัวปลอม
- ทดสอบแจ้งเตือนกับของจริง (เปิดอีก terminal):
  ```bash
  python -c "from app import database; database.add_event(1, 80.0, 1.5)"
  ```
  หน้าเว็บต้องเด้งเตือนภายใน 3 วินาที
- เปิดในมือถือ (Wi-Fi เดียวกัน): รัน `uvicorn app.main:app --host 0.0.0.0` แล้วมือถือเข้า `http://<IP คอม>:8000` (ดู IP ด้วยคำสั่ง `hostname -I`)

### Step 10: คลิปทดสอบสำหรับวัดผล
**📄 ไฟล์ที่ทำ:** คลิปใน `data/clips/` (เช่น `fall_01.mp4`, `notfall_01.mp4`), `data/clips/labels.csv` (สร้างใหม่)

- ถ่ายคลิปละ 5–15 วินาที เห็นคนเต็มตัว
- **ล้ม** อย่างน้อย 10 คลิป: ล้มไปข้างหน้า, ข้างหลัง, ด้านข้าง, ล้มจากเก้าอี้
- **ไม่ล้ม** อย่างน้อย 10 คลิป: เดิน, นั่งลง, ก้มเก็บของ, นอนลงช้า ๆ บนเตียง, ผูกเชือกรองเท้า (ท่าพวกนี้ระบบชอบสับสน เลยต้องมี)
- ถ่ายล้มระวังเจ็บนะ ใช้เบาะหรือที่นอนรอง

`data/clips/labels.csv` (เฉลยว่าคลิปไหนล้ม 1 = ล้ม, 0 = ไม่ล้ม):
```csv
clip,is_fall
fall_01.mp4,1
fall_02.mp4,1
notfall_01.mp4,0
notfall_02.mp4,0
```
คลิปไฟล์ใหญ่ ไม่ต้อง commit (Mark เพิ่มใน `.gitignore` แล้ว) แชร์ผ่าน Google Drive แต่ `labels.csv` commit ได้

### Step 11: รายงาน + สไลด์
**📄 ไฟล์ที่ทำ:** `docs/report.md` (สร้างใหม่), รูปใน `docs/images/`, สไลด์ใน `docs/slides/`

โครงรายงาน `docs/report.md`:
1. ที่มาและปัญหา (ผู้สูงอายุล้มอยู่คนเดียว ต้องรู้ให้เร็ว)
2. ภาพรวมระบบ + diagram: กล้อง → YOLO pose + tracking → กฎตัดสินการล้ม → บันทึก JSON → หน้าเว็บแจ้งเตือน (`docs/images/architecture.png`)
3. วิธีตัดสินการล้ม (มุมลำตัว, อัตราส่วนกรอบ, ความเร็ว — ขอรายละเอียดจากคนที่ 1)
4. ผลการทดลอง: precision / recall / F1 + confusion matrix จาก `tests/evaluate.py` ด้วยคลิปใน Step 10 (`docs/images/confusion_matrix.png`)
5. ภาพหน้าจอเว็บทั้ง 4 หน้า + ตอนแจ้งเตือนเด้ง (`docs/images/screen_*.png`)
6. ข้อจำกัดและสิ่งที่ทำต่อได้ (เช่น ต้องเปิดหน้าเว็บค้างไว้ถึงจะได้แจ้งเตือน)
7. สรุป

`tests/evaluate.py` ต้องรอคนที่ 1 ทำฟังก์ชัน `pipeline.process_video(path) -> bool` (ใส่คลิปเข้าไป บอกว่าเจอล้มไหม) ก่อน แล้วค่อยเขียนด้วยกัน: อ่าน `labels.csv` → รันทุกคลิป → `sklearn.metrics` คำนวณผล → `matplotlib` วาด confusion matrix

### Step 12: ส่งงาน
**📄 ไฟล์ที่ทำ:** ไม่มี (git)

```bash
git add web/ data/clips/labels.csv docs/report.md docs/images/ docs/slides/
git commit -m "web: 4 pages + web alerts + report"
git push -u origin person3/web
```
แล้วไปเปิด Pull Request เข้า `main` บน GitHub (เช็กก่อนว่าลบ `web/dev_server.py` กับ `mock_events.json` แล้ว)

---

## ลำดับเวลา
- **ทำได้ทันที:** Step 1–8 (ใช้ตัวปลอม), Step 10 (ถ่ายคลิป)
- **รอ Mark:** Step 9 (ต้องมี `app/main.py`), ภาพสดหน้าหลักต้องรอ `/video_feed`
- **รอคนที่ 1:** ผลการทดลองใน Step 11 (ต้องมี `pipeline.process_video`)
