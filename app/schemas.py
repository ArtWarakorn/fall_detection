from datetime import datetime

STATUSES = ["new", "confirmed", "false_alarm"]


def make_event(event_id, track_id, torso_angle=None, box_ratio=None, snapshot=None):
    event = {
        "id": event_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "track_id": track_id,
        "torso_angle": torso_angle,
        "box_ratio": box_ratio,
        "snapshot": snapshot,
        "status": "new",
    }
    return event


if __name__ == "__main__":
    print(make_event(1, 3, 78.5, 1.42))