import threading

from app.camera import open_camera
from app.detector import PoseDetector
from app.fall_logic import middle_point, torso_angle, box_ratio, is_lying, check_fall


def run(stop_event):
    # loop หลัก: อ่านกล้อง -> หาคน -> เช็กว่าล้มไหม จนกว่าจะสั่งหยุด
    cap = open_camera()
    if cap is None:
        return

    detector = PoseDetector()

    while not stop_event.is_set():
        ret, frame = cap.read()
        if not ret:
            print("อ่านเฟรมไม่ได้")
            break

        people, annotated = detector.detect(frame)

        for person in people:
            shoulder = middle_point(person.keypoints[5], person.keypoints[6])
            hip = middle_point(person.keypoints[11], person.keypoints[12])
            angle = torso_angle(shoulder, hip)
            ratio = box_ratio(person.box)
            lying = is_lying(angle, ratio)
            if check_fall(person.track_id, lying):
                print(f"FALL! ID {person.track_id}")

    cap.release()


# ทดสอบเดี่ยว ๆ: python -m app.pipeline  (กด Ctrl+C เพื่อหยุด)
if __name__ == "__main__":
    stop_event = threading.Event()
    try:
        run(stop_event)
    except KeyboardInterrupt:
        stop_event.set()
