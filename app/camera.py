import json
import os
import subprocess
import sys
import time
from types import SimpleNamespace
from pathlib import Path

# Windows: ต้องตั้งก่อน import cv2 ไม่งั้น Media Foundation เปิดกล้องช้ามากหรือค้าง
os.environ["OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS"] = "0"
import cv2

# OpenCV บางตัว (เช่น 4.11 บน Mac) ไม่มี cv2.utils.logging ทำให้บรรทัดถัดไปพัง จึงเติมให้
if sys.platform in ("darwin", "win32") and not hasattr(cv2.utils, "logging"):
    cv2.utils.logging = SimpleNamespace(setLogLevel=cv2.setLogLevel, LOG_LEVEL_ERROR=2)

cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)  # ปิด warning ตอนลองเปิดกล้อง


def list_cameras():
    """คืนค่า {index: ชื่อกล้อง} จาก /sys/class/video4linux (Linux)"""
    cams = {}
    for dev in sorted(Path("/sys/class/video4linux").glob("video*")):
        cams[int(dev.name[5:])] = (dev / "name").read_text().strip()
    return cams


def try_open(index):
    """ลองเปิดกล้อง index ถ้าอ่านเฟรมได้คืน cap ไม่งั้นคืน None"""
    cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # ลดความหน่วง
        ret, _ = cap.read()
        if ret:
            return cap
    cap.release()
    return None


def open_camera():
    """เปิดกล้องตามลำดับ: Iriun Webcam -> กล้อง notebook -> Not found camera"""
    cams = list_cameras()

    # 1) หา Iriun Webcam
    for index, name in cams.items():
        if "iriun" in name.lower():
            cap = try_open(index)
            if cap is not None:
                print(f"Using {name} (/dev/video{index})")
                return cap

    # 2) ไม่มี Iriun -> ใช้กล้อง notebook (กล้องอื่นที่ไม่ใช่ Iriun)
    for index, name in cams.items():
        if "iriun" not in name.lower():
            cap = try_open(index)
            if cap is not None:
                print(f"Using {name} (/dev/video{index})")
                return cap

    # 3) ไม่มีกล้องเลย
    print("Not found camera")
    return None


# ---- macOS: ใช้ AVFoundation แทน V4L2 (Linux ยังใช้ open_camera ด้านบนเหมือนเดิม) ----
if sys.platform == "darwin":

    def list_cameras_mac():
        """คืนค่า {index: ชื่อกล้อง} เรียงตาม unique id ให้ตรงกับลำดับ index ของ OpenCV"""
        try:
            out = subprocess.run(
                ["system_profiler", "-json", "SPCameraDataType"],
                capture_output=True, text=True, timeout=15, check=True,
            ).stdout
            cams = json.loads(out).get("SPCameraDataType", [])
        except (OSError, subprocess.SubprocessError, ValueError):
            return {}
        cams.sort(key=lambda c: c.get("spcamera_unique-id", ""))
        return {i: c.get("_name", "") for i, c in enumerate(cams)}

    def try_open_mac(index):
        """ลองเปิดกล้อง index ถ้าอ่านเฟรมได้คืน cap ไม่งั้นคืน None"""
        cap = cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            for _ in range(5):  # กล้อง Mac อาจยังไม่พร้อมในเฟรมแรก
                ret, _frame = cap.read()
                if ret:
                    return cap
        cap.release()
        return None

    def open_camera():
        """เปิดกล้องบน macOS: กล้อง MacBook -> กล้องอื่น -> Not found camera"""
        cams = list_cameras_mac() or {0: "Default camera"}

        # กล้อง MacBook (รุ่นเก่าชื่อ FaceTime) มาก่อนกล้องอื่น
        def is_builtin(name):
            return "macbook" in name.lower() or "facetime" in name.lower()

        for index, name in sorted(cams.items(), key=lambda c: not is_builtin(c[1])):
            cap = try_open_mac(index)
            if cap is not None:
                print(f"Using {name} (index {index})")
                return cap

        print("Not found camera")
        print("ถ้ามีกล้อง ให้อนุญาตที่ System Settings > Privacy & Security > Camera")
        return None


# ---- Windows: ลอง DirectShow -> Media Foundation -> ให้ OpenCV เลือกเอง ----
if sys.platform == "win32":

    def try_open_windows(index, backend):
        """ลองเปิดกล้อง index ถ้าได้ภาพที่ไม่ดำสนิทคืน cap ไม่งั้นคืน None"""
        cap = cv2.VideoCapture(index, backend)
        if not cap.isOpened():
            print("  cannot open")
            return None

        # ไม่ตั้งความละเอียดเอง เพราะกล้องบางตัวตั้งแล้วอ่านภาพไม่ได้
        for _ in range(30):  # รอกล้องพร้อม ประมาณ 3 วินาที
            ret, frame = cap.read()
            if ret and frame.max() > 20:  # ภาพดำสนิท = ยังไม่พร้อม หรือโดนบล็อก
                return cap
            time.sleep(0.1)

        print("  opened but no picture (black or empty frame)")
        cap.release()
        return None

    def open_camera():
        """เปิดกล้องบน Windows: ลอง index 0-4 ตัวแรกที่ได้ภาพ -> Not found camera"""
        backends = (
            ("DirectShow", cv2.CAP_DSHOW),
            ("Media Foundation", cv2.CAP_MSMF),
            ("Auto", cv2.CAP_ANY),
        )
        for backend_name, backend in backends:
            for index in range(5):
                print(f"Try camera {index} ({backend_name})")
                cap = try_open_windows(index, backend)
                if cap is not None:
                    print(f"Using camera index {index} ({backend_name})")
                    return cap

        # ใช้ภาษาอังกฤษ เพราะ console บางเครื่องพิมพ์ไทยไม่ได้
        print("Not found camera")
        print("1) Settings > Privacy & security > Camera: turn on 'Let desktop apps access your camera'")
        print("2) Close Zoom / Teams / browser, and open the camera shutter")
        return None


# รันด้วย: python -m app.camera
if __name__ == "__main__":
    
    from app.detector import PoseDetector
    from app.fall_logic import middle_point, torso_angle, box_ratio, is_lying, check_fall
    
    cap = open_camera()
    if cap is None:
        raise SystemExit(1)

    detector = PoseDetector()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("อ่านเฟรมไม่ได้")
            break

        people, annotated = detector.detect(frame)  # YOLO pose + tracking

        for person in people:
            shoulder = middle_point(person.keypoints[5], person.keypoints[6])
            hip = middle_point(person.keypoints[11], person.keypoints[12])
            angle = torso_angle(shoulder, hip)
            ratio = box_ratio(person.box)
            lying = is_lying(angle, ratio)
            if check_fall(person.track_id, lying):
                print(f"FALL! ID {person.track_id}")

        cv2.imshow("YOLO Pose", annotated)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
