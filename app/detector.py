from dataclasses import dataclass

import numpy as np
from ultralytics import YOLO

KEYPOINT_NAMES = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle",
]


@dataclass
class Person:
    track_id: int
    box: np.ndarray
    confidence: float
    keypoints: np.ndarray
    kp_conf: np.ndarray


class PoseDetector:
    def __init__(self, model_path="yolo11n-pose.pt", conf=0.5):
        
        self.model = YOLO(model_path)
        self.conf = conf

    def detect(self, frame):
        """รับ frame (BGR) คืนค่า (list ของ Person, ภาพที่วาดผลแล้ว)"""
        results = self.model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            conf=self.conf,
            classes=[0],
            verbose=False,
        )
        r = results[0]

        people = []
        if r.boxes is not None and r.boxes.id is not None and r.keypoints is not None:
            ids = r.boxes.id.int().cpu().numpy()
            boxes = r.boxes.xyxy.cpu().numpy()
            confs = r.boxes.conf.cpu().numpy()
            kps = r.keypoints.xy.cpu().numpy()
            kp_confs = r.keypoints.conf.cpu().numpy()

            for i in range(len(ids)):
                people.append(Person(
                    track_id=int(ids[i]),
                    box=boxes[i],
                    confidence=float(confs[i]),
                    keypoints=kps[i],
                    kp_conf=kp_confs[i],
                ))

        annotated = r.plot()
        return people, annotated
