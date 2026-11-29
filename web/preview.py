from flask import Flask, render_template

app = Flask(__name__)

# เข้าหน้า "/" แล้วให้มาทำ function home
@app.route("/")
def home():
     return render_template("index.html")

@app.route("/events")
def events():
    return render_template("events.html")

@app.route("/events/<int:event_id>")
def event_detail(event_id):
    return render_template("event_detail.html", event_id=event_id)

@app.route("/stats")
def stats():
    return render_template("stats.html")
app.run(debug=True)