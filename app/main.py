from flask import Flask, jsonify

app = Flask(__name__)  # สร้างเว็บแอป 1 ตัว


@app.route("/api/health")
def health():
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True)