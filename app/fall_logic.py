import math
import time as t

ANGLE_LIMIT = 60
RATIO_LIMIT = 1.0
LYING_SECONDS = 2
lying_start_time = {}

def middle_point(left_point, right_point):
    x = (left_point[0] + right_point[0]) / 2
    y = (left_point[1] + right_point[1]) / 2
    return (x, y)

def torso_angle(shoulder, hip):
    dx = abs(shoulder[0] - hip[0])
    dy = abs(shoulder[1] - hip[1])
    angle = math.degrees(math.atan2(dx, dy)) # คำนวณมุมระหว่างแกน y กับเส้นเชื่อม shoulder-hip
    return angle

def box_ratio(box):
    x1, y1, x2, y2 = box
    width = x2 - x1
    height = y2 - y1
    return width / height

def is_lying(angle, ratio):
    
    if angle > ANGLE_LIMIT and ratio > RATIO_LIMIT:
        return True
    return False

def check_fall(track_id, lying, now=None):
    if now is None:  # ไม่ได้ส่งเวลามา = ใช้เวลาจริง (กล้องสด)
        now = t.time()

    if not lying:
        if track_id in lying_start_time:
            del lying_start_time[track_id]
        return False

    if track_id not in lying_start_time:
        lying_start_time[track_id] = now

    lying_time = now - lying_start_time[track_id]
    if lying_time >= LYING_SECONDS:
        return True

    return False
