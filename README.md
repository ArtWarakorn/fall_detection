# Fall Detection

ระบบตรวจจับการล้มด้วยกล้อง: YOLO11-pose (deep learning) หาโครงกระดูกคน แล้วใช้กฎตัดสินว่าล้ม บันทึกเป็น JSON เปิด API ด้วย Flask และแจ้งเตือนบนหน้าเว็บ

`กล้อง → YOLO pose + tracking → fall_logic → data/falls.json → Flask API → หน้าเว็บแจ้งเตือน`

**ส่ง:** วันจันทร์ 30 พ.ย. 2026

## ตัดสินว่าล้มยังไง

ถือว่า "ล้ม" เมื่อครบทั้ง 3 ข้อ (ตัวเลขอยู่ใน `app/fall_logic.py`)

1. ลำตัวเอียงมากกว่า 60 องศา (0 = ยืน, 90 = นอน)
2. กรอบรอบตัว กว้าง ÷ สูง มากกว่า 1.0
3. อยู่ในท่านั้นต่อเนื่องอย่างน้อย 2 วินาที

## โครงสร้าง ผู้รับผิดชอบ และสถานะ (29 พ.ย. 2026)

| ไฟล์ | ใคร | หน้าที่ | สถานะบน `main` |
|---|---|---|---|
| `app/camera.py` | คนที่ 1 | เปิดกล้อง | เขียนแล้ว ตอนนี้รองรับเฉพาะ Linux |
| `app/detector.py` | คนที่ 1 | YOLO pose + tracking | เขียนแล้ว |
| `app/fall_logic.py` | คนที่ 1 | กฎตัดสินการล้ม | เขียนแล้ว |
| `app/pipeline.py` | คนที่ 1 | ลูปหลัก | มี `run` แล้ว ยังไม่บันทึกการล้ม |
| `app/config.py` | คนที่ 2 (Mark) | ที่อยู่ไฟล์ | เขียนแล้ว |
| `app/schemas.py` | คนที่ 2 (Mark) | รูปแบบข้อมูลการล้ม | เขียนแล้ว |
| `app/database.py` | คนที่ 2 (Mark) | อ่าน/เขียน `data/falls.json` | ขาด `update_status`, `get_stats`, `list_alerts` |
| `app/main.py` | คนที่ 2 (Mark) | Flask API | มีแค่ `/api/health` |
| `web/` | คนที่ 3 (Camp) | หน้าเว็บ 4 หน้า + แจ้งเตือน | ยังไม่มี |
| `docs/` | คนที่ 3 (Camp) | รายงาน สไลด์ | มีแค่แผนงาน |
| `tests/` | ทุกคน | เทสต์และวัดผล | ยังว่าง |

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
pip install flask                # ยังไม่อยู่ใน requirements.txt
```

รันเซิร์ฟเวอร์:

```bash
python -m app.main               # เปิด http://127.0.0.1:5000/api/health
```

ลองกล้อง (Linux) กด Ctrl+C เพื่อหยุด:

```bash
python -m app.pipeline           # ล้มแล้วขึ้น FALL!
```

## การทำงานร่วมกัน

1. ดึงงานล่าสุดก่อนเริ่มทุกครั้ง: `git pull`
2. แตก branch ของตัวเอง: `git checkout -b <ชื่อ>/<งาน>` เช่น `person1/detector`
3. แก้เฉพาะไฟล์ที่ตัวเองรับผิดชอบ เพื่อลด conflict
4. `git add` → `git commit -m "..."` → `git push -u origin <branch>`
5. เปิด Pull Request เข้า `main`

ห้าม commit ไฟล์ `.env.local`, `data/falls.json`, รูปใน `data/snapshots/`, ไฟล์โมเดล (`*.pt`, `*.onnx`)
(ตอนนี้ `data/falls.json` ติดอยู่ใน git ต้องเอาออก อยู่ในแผนของ Mark ข้อ 10)
