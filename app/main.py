import os
import time
from flask import Flask, jsonify, request, send_from_directory, render_template, Response
import threading
from app import config, database, pipeline
app = Flask(__name__, template_folder="../web/templates", static_folder="../web/static")  # สร้างเว็บแอป 1 ตัว


@app.route("/api/health")
def health():
    return jsonify({"ok": True})

@app.route("/api/events")
def api_list_events():
    status = request.args.get("status")            # ?status=new
    limit = int(request.args.get("limit", 50))     # ?limit=10 ไม่ส่งมา = 50
    events = database.list_events(status, limit)
    return jsonify(events)


@app.route("/api/events/<int:event_id>")
def api_get_event(event_id):
    event = database.get_event(event_id)
    if event is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(event)


@app.route("/api/stats")
def api_stats():
    stats = database.get_stats()
    return jsonify(stats)

@app.route("/snapshots/<filename>")
def snapshot_file(filename):
    folder = os.path.join("..", config.SNAPSHOT_DIR)
    return send_from_directory(folder, filename)

@app.route("/")
def index_page():
    return render_template("index.html")


@app.route("/events")
def events_page():
    return render_template("events.html")

@app.route("/events/<int:event_id>")
def event_detail_page(event_id):
    return render_template("event_detail.html", event_id=event_id)

@app.route("/stats")
def stats_page():
    return render_template("stats.html")

@app.route("/api/alerts")
def api_alerts():
    after_id = request.args.get("after_id", 0, type=int)
    alerts = database.list_alerts(after_id)
    return jsonify(alerts)

@app.route("/dev/fake-fall")
def dev_fake_fall():
    event = database.add_event(99, 80.0, 1.5)
    return jsonify(event)

@app.route("/api/events/<int:event_id>", methods=["PATCH"])
def api_update_event(event_id):
    data = request.get_json()
    new_status = data["status"]
    event = database.update_status(event_id, new_status)
    if event is None:
        return jsonify({"error": "not found or invalid status"}), 404
    return jsonify(event)

def make_video_stream():
    while True:
        jpeg = pipeline.get_latest_jpeg()
        if jpeg is not None:
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
        time.sleep(0.05)


@app.route("/video_feed")
def video_feed():
    return Response(make_video_stream(), mimetype="multipart/x-mixed-replace; boundary=frame")

if __name__ == "__main__":
    stop_event = threading.Event()
    camera_thread = threading.Thread(target=pipeline.run, args=(stop_event,), daemon=True)
    camera_thread.start()
    app.run(debug=False)
    stop_event.set()