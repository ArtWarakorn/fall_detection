from datetime import date
import json
import os
import threading

from app import config
from app import schemas
file_lock = threading.Lock()


def load_events():
    # ยังไม่มีไฟล์ = ยังไม่เคยมีใครล้ม
    if not os.path.exists(config.EVENTS_FILE):
        return []
    with open(config.EVENTS_FILE, "r", encoding="utf-8") as f:
        events = json.load(f)
    return events


def save_events(events):
    os.makedirs("data", exist_ok=True)  # ไม่มีโฟลเดอร์ data ก็สร้างให้
    with open(config.EVENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(events, f, indent=2)


def add_event(track_id, torso_angle=None, box_ratio=None, snapshot=None):
    with file_lock:
        events = load_events()
        if len(events) == 0:
            new_id = 1
        else:
            new_id = events[-1]["id"] + 1
        event = schemas.make_event(new_id, track_id, torso_angle, box_ratio, snapshot)
        events.append(event)
        save_events(events)
        return event


def get_event(event_id):
    events = load_events()
    for event in events:
        if event["id"] == event_id:
            return event
    return None  # วนจนหมดแล้วไม่เจอ


def list_events(status=None, limit=50):
    events = load_events()
    result = []
    for event in reversed(events):  # วนจากตัวท้าย = ใหม่สุดก่อน
        if status is None or event["status"] == status:
            result.append(event)
        if len(result) >= limit:
            break
    return result

def list_alerts(after_id=0):
    events = load_events()
    result = []
    for event in events:
        if event["id"] > after_id and event["status"] == "new":
            result.append(event)
    return result

def update_status(event_id, new_status):
    if new_status not in schemas.STATUSES:
        return None
    with file_lock:
        events = load_events()
        for event in events:
            if event["id"] == event_id:
                event["status"] = new_status
                save_events(events)
                return event
    return None


def get_stats():
    events = load_events()
    today = date.today().isoformat()  # เช่น "2026-11-29"
    stats = {"total": len(events), "new": 0, "confirmed": 0, "false_alarm": 0, "today": 0}
    for event in events:
        stats[event["status"]] += 1
        if event["timestamp"].startswith(today):
            stats["today"] += 1
    return stats


if __name__ == "__main__":
    print(update_status(1, "confirmed"))
    print(get_stats())