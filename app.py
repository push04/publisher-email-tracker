import sqlite3, os, json, logging
from flask import Flask, request, send_file, jsonify
from datetime import datetime

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

DATABASE = "publisher_tracking.db"
MAPPING_FILE = "tracking_mapping.json"

PIXEL = bytes.fromhex(
    "47494638396101000100800000ffffff00000021f9040400000000002c"
    "00000000010001000002024401003b"
)


def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""CREATE TABLE IF NOT EXISTS opens
        (id INTEGER PRIMARY KEY AUTOINCREMENT,
         tracking_id TEXT NOT NULL,
         email TEXT,
         recipient TEXT,
         opened_at TIMESTAMP,
         ip_address TEXT,
         user_agent TEXT,
         referrer TEXT)""")
    conn.commit()
    conn.close()


def get_client_ip():
    xff = request.headers.get("X-Forwarded-For", "")
    if xff:
        return xff.split(",")[0].strip()
    xri = request.headers.get("X-Real-IP", "")
    if xri:
        return xri.strip()
    cf = request.headers.get("CF-Connecting-IP", "")
    if cf:
        return cf.strip()
    return request.remote_addr or "unknown"


def log_open(tracking_id):
    info = lookup_tracking_id(tracking_id)
    email = info.get("email", "unknown") if info else "unknown"
    recipient = info.get("recipient", "unknown") if info else "unknown"
    conn = sqlite3.connect(DATABASE)
    conn.execute(
        "INSERT INTO opens (tracking_id, email, recipient, opened_at, ip_address, user_agent, referrer) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            tracking_id,
            email,
            recipient,
            datetime.utcnow().isoformat(),
            get_client_ip(),
            request.headers.get("User-Agent", ""),
            request.headers.get("Referer", ""),
        ),
    )
    conn.commit()
    conn.close()


def lookup_tracking_id(tid):
    if os.path.exists(MAPPING_FILE):
        with open(MAPPING_FILE) as f:
            mapping = json.load(f)
        return mapping.get(tid, {})
    return {}


@app.route("/track/<tracking_id>.png")
@app.route("/track/<tracking_id>.gif")
def track(tracking_id):
    log_open(tracking_id)
    resp = send_file(PIXEL, mimetype="image/gif")
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp


@app.route("/stats")
def stats():
    conn = sqlite3.connect(DATABASE)
    rows = conn.execute("SELECT * FROM opens ORDER BY opened_at DESC").fetchall()
    conn.close()
    html = "<h2>Email Open Tracking</h2><table border=1><tr><th>ID<th>Tracking ID<th>Email<th>Recipient<th>Opened At<th>IP<th>UA</tr>"
    for r in rows:
        html += f"<tr><td>{r[0]}<td>{r[1]}<td>{r[2]}<td>{r[3]}<td>{r[4]}<td>{r[5]}<td>{r[6][:50]}</tr>"
    html += "</table>"
    return html


@app.route("/stats.json")
def stats_json():
    conn = sqlite3.connect(DATABASE)
    rows = conn.execute("SELECT * FROM opens ORDER BY opened_at DESC").fetchall()
    conn.close()
    return jsonify(
        [
            {
                "id": r[0],
                "tracking_id": r[1],
                "email": r[2],
                "recipient": r[3],
                "opened_at": r[4],
                "ip": r[5],
                "user_agent": r[6],
            }
            for r in rows
        ]
    )


@app.route("/debug/headers")
def debug_headers():
    headers = dict(request.headers)
    info = {
        "remote_addr": request.remote_addr,
        "access_route": list(request.access_route),
        "headers": {k: v for k, v in sorted(headers.items())},
        "x_forwarded_for": request.headers.get("X-Forwarded-For", "NOT SET"),
        "x_real_ip": request.headers.get("X-Real-IP", "NOT SET"),
        "cf_connecting_ip": request.headers.get("CF-Connecting-IP", "NOT SET"),
    }
    return jsonify(info)


@app.route("/")
def index():
    conn = sqlite3.connect(DATABASE)
    total = conn.execute("SELECT COUNT(*) FROM opens").fetchone()[0]
    unique = conn.execute("SELECT COUNT(DISTINCT email) FROM opens").fetchone()[0]
    conn.close()
    return f"<h2>Pixel Tracking Server Active</h2><p>Total opens logged: {total}<br>Unique recipients: {unique}</p><p><a href='/stats'>View Stats</a> | <a href='/stats.json'>JSON API</a></p>"


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
