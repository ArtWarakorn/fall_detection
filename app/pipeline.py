import os
import threading
from datetime import datetime

from app.camera import open_camera
from app import config, database
import cv2  # ต้องอยู่หลัง app.camera เพราะ camera.py ต้องตั้งค่าก่อน import cv2
from app.detector import PoseDetector
from app.fall_logic import middle_point, torso_angle, box_ratio, is_lying, check_fall, lying_start_time

latest_jpeg = None  # ภาพล่าสุด (ยังไม่มีภาพ = None)


def get_latest_jpeg():
    return latest_jpeg


def save_fall(track_id, angle, ratio, image):
    os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"fall_{now}_id{track_id}.jpg"
    cv2.imwrite(os.path.join(config.SNAPSHOT_DIR, filename), image)
    # ratio เป็นตัวเลขแบบ numpy ต้องแปลงเป็น float ก่อน ไม่งั้นบันทึก JSON ไม่ได้
    database.add_event(track_id, round(float(angle), 1), round(float(ratio), 2), filename)


def measure(person):
    # หามุมลำตัว กับ สัดส่วนกรอบ ของคน 1 คน
    shoulder = middle_point(person.keypoints[5], person.keypoints[6])
    hip = middle_point(person.keypoints[11], person.keypoints[12])
    angle = torso_angle(shoulder, hip)
    ratio = box_ratio(person.box)
    return angle, ratio


def run(stop_event):
    global latest_jpeg
    # loop หลัก: อ่านกล้อง -> หาคน -> เช็กว่าล้มไหม จนกว่าจะสั่งหยุด
    cap = open_camera()
    if cap is None:
        return

    detector = PoseDetector()
    fallen_ids = []  # ID ของคนที่เตือนไปแล้ว

    while not stop_event.is_set():
        ret, frame = cap.read()
        if not ret:
            print("อ่านเฟรมไม่ได้")
            break

        people, annotated = detector.detect(frame)

        ok, buffer = cv2.imencode(".jpg", annotated)  # แปลงภาพเป็น JPEG
        if ok:
            latest_jpeg = buffer.tobytes()

        for person in people:
            angle, ratio = measure(person)
            lying = is_lying(angle, ratio)
            if check_fall(person.track_id, lying):
                if person.track_id not in fallen_ids:  # ยังไม่เคยเตือน
                    print(f"FALL! ID {person.track_id}")
                    save_fall(person.track_id, angle, ratio, annotated)
                    fallen_ids.append(person.track_id)
            elif person.track_id in fallen_ids:  # ไม่ล้มแล้ว ลบออก จะได้เตือนใหม่ได้
                fallen_ids.remove(person.track_id)

    cap.release()


def process_video(path):
    # ใส่คลิป -> เจอล้ม True, ไม่เจอ False, เปิดคลิปไม่ได้ None
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print(f"เปิดคลิปไม่ได้: {path}")
        return None

    fps = cap.get(cv2.CAP_PROP_FPS)  # 1 วินาทีมีกี่เฟรม
    detector = PoseDetector()
    lying_start_time.clear()  # ล้างเวลาที่ค้างจากคลิปก่อน
    frame_number = 0
    found_fall = False

    while True:
        ret, frame = cap.read()
        if not ret:  # หมดคลิป
            break
        frame_number = frame_number + 1
        video_time = frame_number / fps  # ตอนนี้อยู่วินาทีที่เท่าไหร่ของคลิป

        people, annotated = detector.detect(frame)

        for person in people:
            angle, ratio = measure(person)
            lying = is_lying(angle, ratio)
            if check_fall(person.track_id, lying, video_time):
                found_fall = True

    cap.release()
    return found_fall


# ทดสอบเดี่ยว ๆ: python -m app.pipeline  (กด Ctrl+C เพื่อหยุด)
if __name__ == "__main__":
    stop_event = threading.Event()
    try:
        run(stop_event)
    except KeyboardInterrupt:
        stop_event.set()
