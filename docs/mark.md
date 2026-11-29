# แผนโปรเจค: Fall Detection — คนที่ 2 (Mark) API + เก็บข้อมูล
**ทำอะไร:** เป็นคนกลางระหว่างกล้องกับหน้าเว็บ รับข้อมูลการล้มจากกล้องมาบันทึกลงไฟล์ JSON แล้วเปิด API ให้หน้าเว็บมาดึงข้อมูลไปใช้
**ใช้อะไร:** Python + Flask + ไฟล์ `data/falls.json` (ใช้ `json` ที่มากับ Python)
**ส่ง:** วันจันทร์ 30 พ.ย. 2026
**อัปเดต:** อา. 29 พ.ย. 2026 (ดูจากโค้ดบน `main` หลัง merge PR #5)
**🔴 ทำก่อนอย่างอื่น:** เพิ่ม `from app import config, database` ใน `app/main.py` ตอนนี้ API ได้ error 500 ทุกเส้นทางยกเว้น `/api/health` เพราะ PR #5 ลบ import ออก (ลองเติมในตัวทดสอบแล้ว API ทำงานครบ)
**วิธีทำ:** โค้ดแสดงในแชททีละส่วน เพื่อนพิมพ์ลงไฟล์เอง แล้วซ้อมตอบอาจารย์ทุกส่วน
**ไฟล์ของเรา:** `app/config.py`, `app/schemas.py`, `app/database.py`, `app/main.py`

## ภาพรวม
กล้องเจอคนล้ม → `database.add_event()` → `data/falls.json` → Flask API ส่ง JSON → หน้าเว็บของ Camp ถามทุก 3 วิ → เด้งเตือน

## ข้อตกลงกลาง (ห้ามเปลี่ยนเองโดยไม่บอกเพื่อน)
- รันเซิร์ฟเวอร์: `python -m app.main` → เปิด `http://127.0.0.1:5000`
- ข้อมูลการล้ม 1 ครั้ง:
  `{"id": 1, "timestamp": "2026-11-16T14:03:22", "track_id": 3, "torso_angle": 78.5, "box_ratio": 1.42, "snapshot": "fall_20261116_140322_id3.jpg", "status": "new"}`
  - `status` มี 3 แบบ: `new`, `confirmed`, `false_alarm`
  - `torso_angle`, `box_ratio`, `snapshot` เป็น `null` ได้
- คนที่ 1 เรียกจาก `pipeline.py`: `database.add_event(track_id, torso_angle, box_ratio, snapshot)`
- เราเรียกของคนที่ 1: `pipeline.run(stop_event)`, `pipeline.get_latest_jpeg()`

| Method | Path | ทำอะไร |
|---|---|---|
| GET | `/api/health` | `{"ok": true}` |
| GET | `/api/events?status=new&limit=50` | รายการการล้ม ใหม่สุดก่อน |
| GET | `/api/events/<id>` | การล้มครั้งเดียว ไม่เจอตอบ 404 |
| PATCH | `/api/events/<id>` | ส่ง `{"status": "confirmed"}` เปลี่ยนสถานะ |
| GET | `/api/stats` | `{"total", "new", "confirmed", "false_alarm", "today"}` |
| GET | `/api/alerts?after_id=5` | การล้มที่ id > 5 และยังเป็น `new` |
| GET | `/dev/fake-fall` | สร้างการล้มปลอม 1 ครั้ง (ไว้ทดสอบ + แผนสำรองวัน demo) |
| GET | `/snapshots/<file>` | รูปตอนล้ม |
| GET | `/video_feed` | ภาพสดจากกล้อง |
| GET | `/`, `/events`, `/events/<id>`, `/stats` | หน้าเว็บ 4 หน้าของ Camp |

## ส่วนย่อย

**เสร็จแล้ว** (4b และ 5 ทดสอบแล้วด้วยสำเนาข้อมูล)
- [x] 1. Setup + Flask ตัวแรก — branch `person2/backend`, venv, `pip install flask`, `app/main.py` มี `/api/health` → เสร็จแล้วจะเห็น: เปิด `http://127.0.0.1:5000/api/health` ได้ `{"ok": true}` (~1 ชม.)
- [x] 2. ค่าตั้งต้น + รูปแบบข้อมูล — `config.py` เก็บที่อยู่ไฟล์, `schemas.py` มี list สถานะ 3 แบบ + function สร้าง dict การล้ม 1 ครั้ง → เสร็จแล้วจะเห็น: print ออกมาเป็น dict 1 ก้อน (~1 ชม.)
- [x] 3. อ่าน/เขียนไฟล์ JSON — `load_events`, `save_events`, `add_event` ใน `database.py` → เสร็จแล้วจะเห็น: เรียก `add_event` แล้วเปิด `data/falls.json` มีข้อมูล (~2 ชม.)
- [x] 4a. ค้นหาข้อมูล — `get_event`, `list_events` ใน `database.py`
- [x] 4b. แก้ข้อมูล — `update_status`, `get_stats` ใน `database.py`
- [x] 5. API อ่านข้อมูล — `GET /api/events`, `/api/events/<id>` (ไม่เจอตอบ 404), `/api/stats`
  หมายเหตุ: ข้อ 5 เคยใช้ได้หลัง PR #3 แต่พังอีกครั้งใน PR #5 จนกว่าจะแก้ import และ `?limit=abc` ได้ error 500 ถ้าส่งตัวเลขใช้ได้ปกติ

**อา. 29 — โค้ดเขียนแล้ว (มาจาก branch `person3/api`) ติ๊กได้เมื่อแก้ import แล้วลองผ่าน**
- [ ] 6. API แจ้งเตือน — `list_alerts`, `GET /api/alerts?after_id=`, `/dev/fake-fall` → เสร็จแล้วจะเห็น: เปิด fake-fall แล้ว `/api/alerts` มีรายการใหม่ (~1.5 ชม.)
- [ ] 7. API เปลี่ยนสถานะ — `PATCH /api/events/<id>` รับ `{"status": "confirmed"}` → เสร็จแล้วจะเห็น: ยิงด้วย curl แล้วค่าในไฟล์ JSON เปลี่ยน (~1 ชม.)
- [ ] 8. รูป + ทางเข้าหน้าเว็บ 4 หน้า — `/snapshots/<file>`, `/`, `/events`, `/events/<id>`, `/stats` ด้วย `render_template` → เสร็จแล้วจะเห็น: push ขึ้น GitHub แล้วบอก Camp ใน group (~1 ชม.)
  route ครบแล้ว เหลือ: หน้าเว็บอยู่ใน `web/` จึงต้องสร้างแอปเป็น `Flask(__name__, template_folder="../web/templates", static_folder="../web/static")` และรอไฟล์ HTML ของ Camp

**อา. 29 – จ. 30 — ต่อกับคนที่ 1**
- [ ] 9. ต่อกับกล้อง — เปิด `pipeline.run` ใน thread, ใส่ `threading.Lock` กันไฟล์พังตอนกล้องกับเว็บเขียนพร้อมกัน, ทำ `/video_feed` ภาพสด → เสร็จแล้วจะเห็น: ล้มหน้ากล้องแล้วเว็บเด้ง (~3 ชม.)
  โค้ดครบแล้ว (thread, lock, `/video_feed`) และฝั่งคนที่ 1 พร้อมแล้ว เหลือลองกับกล้องจริง ถ้าไม่ทันให้ demo ด้วย `/dev/fake-fall` ไปก่อน

- [ ] 10. เก็บงาน + ส่ง PR — แก้ `requirements.txt` (มี Flask ซ้ำ 2 บรรทัด และยังมี `uvicorn`, `pydantic`, `httpx` ที่ไม่ได้ใช้), `.gitignore` (`falls.db` → `falls.json`), เอา `data/falls.json` ที่ติดอยู่ออกจาก git (`git rm --cached data/falls.json`), ล้างการล้มปลอมก่อน demo, เช็ก `README.md` แล้วเปิด PR เข้า `main` (~1 ชม.)

**จ. 30 (ก่อนส่ง)** — รวมงานทั้งทีมบน `main` ลองรัน demo ตั้งแต่ต้นจนจบ + ซ้อมตอบอาจารย์

งานที่เหลือประมาณ 2–3 ชม. คือแก้ import + template_folder, ลองข้อ 6–9 ให้ผ่าน แล้วทำข้อ 10

## ส่วนเสริม (ถ้ามีเวลา)
- [ ] `DELETE /api/events/<id>` (ลบรูปไปด้วย)
- [ ] `tests/test_api.py` เทสต์สั้น ๆ 3 ข้อด้วย `app.test_client()`

## ต้องกลับมาทบทวน
(ยังไม่มี)
