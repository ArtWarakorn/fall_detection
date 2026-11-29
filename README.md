# Fall Detection

ระบบตรวจจับการล้มด้วยกล้อง: YOLO11-pose (deep learning) หาโครงกระดูกคน แล้วใช้กฎตัดสินว่าล้ม บันทึกเป็น JSON เปิด API ด้วย Flask และแจ้งเตือนบนหน้าเว็บ

`กล้อง → YOLO pose + tracking → fall_logic → data/falls.json → Flask API → หน้าเว็บแจ้งเตือน`

**ส่ง:** วันจันทร์ 30 พ.ย. 2026

## ตัดสินว่าล้มยังไง

ถือว่า "ล้ม" เมื่อครบทั้ง 3 ข้อ (ตัวเลขอยู่ใน `app/fall_logic.py`)

1. ลำตัวเอียงมากกว่า 60 องศา (0 = ยืน, 90 = นอน)
2. กรอบรอบตัว กว้าง ÷ สูง มากกว่า 1.0
3. อยู่ในท่านั้นต่อเนื่องอย่างน้อย 2 วินาที

## โครงสร้าง ผู้รับผิดชอบ และสถานะ (29 พ.ย. 2026 หลัง merge PR #5)

| ไฟล์ | ใคร | หน้าที่ | สถานะบน `main` |
|---|---|---|---|
| `app/camera.py` | คนที่ 1 | เปิดกล้อง | รองรับ Linux, Mac, Windows (Windows ยังไม่ได้ลองเครื่องจริง) |
| `app/detector.py` | คนที่ 1 | YOLO pose + tracking | เขียนแล้ว |
| `app/fall_logic.py` | คนที่ 1 | กฎตัดสินการล้ม | เขียนแล้ว |
| `app/pipeline.py` | คนที่ 1 | ลูปหลัก | มี `run`, `get_latest_jpeg`, `process_video`, เตือนครั้งเดียว + เซฟรูป + บันทึกการล้ม |
| `app/config.py` | คนที่ 2 (Mark) | ที่อยู่ไฟล์ | เขียนแล้ว |
| `app/schemas.py` | คนที่ 2 (Mark) | รูปแบบข้อมูลการล้ม | เขียนแล้ว |
| `app/database.py` | คนที่ 2 (Mark) | อ่าน/เขียน `data/falls.json` | ครบตามแผน มี lock กันเขียนพร้อมกัน |
| `app/main.py` | คนที่ 2 (Mark) | Flask API | เขียน route ครบแล้ว แต่ใช้ไม่ได้เพราะขาด import (ดูด้านล่าง) |
| `web/` | คนที่ 3 (Camp) | หน้าเว็บ 4 หน้า + แจ้งเตือน | ยังไม่มี |
| `docs/` | คนที่ 3 (Camp) | รายงาน สไลด์ | มีแค่แผนงาน |
| `tests/` | ทุกคน | เทสต์และวัดผล | ยังว่าง |

**ต้องแก้ก่อน demo:**
1. `/api/...` และ `/dev/fake-fall` ได้ error 500 ทุกเส้นทาง ยกเว้น `/api/health` → เพิ่ม `from app import config, database` ใน `app/main.py`
2. หน้าเว็บ 4 หน้าได้ error 500 เพราะยังไม่มีไฟล์ใน `web/templates/` และต้องสร้างแอปเป็น `Flask(__name__, template_folder="../web/templates", static_folder="../web/static")`

`app/notifier.py` (Telegram) ไม่ใช้แล้ว เปลี่ยนเป็นแจ้งเตือนบนหน้าเว็บ

แผนของแต่ละคน: [คนที่ 1](PLAN.md) · [Mark](docs/mark.md) · [Camp](docs/camp.md)

## เริ่มต้นใช้งาน

ใช้ Python 3.10 ขึ้นไป

```bash
git clone https://github.com/ArtWarakorn/fall_detection.git
cd fall_detection
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

บน Mac / Linux ถ้าไม่มีคำสั่ง `python` ให้ใช้ `python3` ตอนสร้าง venv รันครั้งแรกต้องต่อเน็ต เพื่อโหลดโมเดล YOLO

คำสั่งทั้งหมดต้องรันในโฟลเดอร์ `fall_detection` ตอนเปิด venv อยู่ และใช้ `-m` เสมอ (ถ้ารัน `python app/camera.py` จะขึ้น `No module named 'app'`)

รันเซิร์ฟเวอร์:

```bash
python -m app.main               # เปิดกล้อง + เว็บ http://127.0.0.1:5000/api/health
```

API (นอกจาก `/api/health` ต้องแก้ import ก่อนถึงจะใช้ได้):

| Path | ได้อะไร |
|---|---|
| `/api/health` | `{"ok": true}` |
| `/api/events?status=new&limit=50` | รายการการล้ม ใหม่สุดก่อน (`limit` ต้องเป็นตัวเลข) |
| `/api/events/<id>` | การล้มครั้งเดียว ไม่เจอได้ 404 |
| `PATCH /api/events/<id>` | ส่ง `{"status": "confirmed"}` เปลี่ยนสถานะ |
| `/api/stats` | `{"total", "new", "confirmed", "false_alarm", "today"}` |
| `/api/alerts?after_id=5` | การล้มที่ id > 5 และยังเป็น `new` |
| `/dev/fake-fall` | สร้างการล้มปลอม 1 ครั้ง |
| `/snapshots/<file>` | รูปตอนล้ม |
| `/video_feed` | ภาพสดจากกล้อง |

ลองกล้อง:

```bash
python -m app.camera             # มีหน้าต่างภาพ กด q ที่หน้าต่างเพื่อปิด
python -m app.pipeline           # ไม่มีหน้าต่าง ล้มแล้วขึ้น FALL! กด Ctrl+C เพื่อหยุด
```

กล้องที่จะถูกเลือก:

- Linux: Iriun Webcam ก่อน ถ้าไม่มีใช้กล้องอื่น
- Mac: กล้องในตัวก่อน ถ้าไม่ได้ลองกล้องอื่น ครั้งแรกต้องอนุญาตที่ System Settings > Privacy & Security > Camera
- Windows (ยังไม่ได้ลองเครื่องจริง): ลองกล้อง index 0-4 ถ้าไม่ได้ให้เปิด Settings > Privacy & security > Camera > Let desktop apps access your camera และปิดโปรแกรมอื่นที่ใช้กล้องอยู่

## การทำงานร่วมกัน

1. ดึงงานล่าสุดก่อนเริ่มทุกครั้ง: `git pull`
2. แตก branch ของตัวเอง: `git checkout -b <ชื่อ>/<งาน>` เช่น `person1/detector`
3. แก้เฉพาะไฟล์ที่ตัวเองรับผิดชอบ เพื่อลด conflict
4. `git add` → `git commit -m "..."` → `git push -u origin <branch>`
5. เปิด Pull Request เข้า `main`

ห้าม commit ไฟล์ `.env.local`, `data/falls.json`, รูปใน `data/snapshots/`, ไฟล์โมเดล (`*.pt`, `*.onnx`)
(ตอนนี้ `data/falls.json` ติดอยู่ใน git ต้องเอาออก อยู่ในแผนของ Mark ข้อ 10)
