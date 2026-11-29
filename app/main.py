from flask import Flask
from flask import Flask, jsonify, request
from app import database

app = Flask(__name__)  # สร้างเว็บแอป 1 ตัว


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

if __name__ == "__main__":
    app.run(debug=True)