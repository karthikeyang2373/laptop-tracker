import os
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from pymongo.errors import DuplicateKeyError, PyMongoError

from db import get_database
from email_service import send_pending_alert

load_dotenv()
app = Flask(__name__, template_folder="../templates", static_folder="../static")
TZ = ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata"))
TOKEN = os.getenv("AGENT_API_TOKEN", "")


def now_local():
    return datetime.now(TZ).replace(microsecond=0)


def to_local_iso(value):
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=ZoneInfo("UTC"))
    return value.astimezone(TZ).isoformat(timespec="seconds")


def to_utc(value):
    return value.astimezone(ZoneInfo("UTC"))


def serialize_device(device, open_entry=None):
    return {
        "id": str(device["_id"]),
        "system_name": device["system_name"],
        "mac_address": device["mac_address"],
        "open_entry_id": str(open_entry["_id"]) if open_entry else None,
        "in_time": to_local_iso(open_entry.get("in_time")) if open_entry else None,
    }


def register(name, mac):
    database = get_database()
    key = mac.replace(":", "").replace("-", "").lower()
    now = to_utc(now_local())
    database.devices.update_one(
        {"device_key": key},
        {
            "$set": {
                "system_name": name[:120],
                "mac_address": mac[:32],
                "is_active": True,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now, "device_key": key},
        },
        upsert=True,
    )
    device = database.devices.find_one({"device_key": key})
    return device["_id"]


def move(ident, event, source):
    database = get_database()
    now = to_utc(now_local())

    if event == "IN":
        if database.entries.find_one({"device_id": ident, "out_time": None}):
            return False, "Already marked IN"
        try:
            database.entries.insert_one({
                "device_id": ident,
                "in_time": now,
                "out_time": None,
                "in_source": source,
                "out_source": None,
            })
        except DuplicateKeyError:
            return False, "Already marked IN"
    else:
        result = database.entries.find_one_and_update(
            {"device_id": ident, "out_time": None},
            {"$set": {"out_time": now, "out_source": source}},
            sort=[("in_time", -1)],
            return_document=True,
        )
        if not result:
            return False, "No open IN entry"

    return True, "Laptop checked " + event + " successfully"


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    try:
        get_database().command("ping")
        return jsonify(status="ok", project="LAPTRACK", database="MongoDB", timezone=str(TZ))
    except PyMongoError:
        app.logger.exception("MongoDB health check failed")
        return jsonify(status="error", message="MongoDB connection unavailable"), 503


@app.get("/api/devices")
def devices():
    database = get_database()
    result = []
    for device in database.devices.find({"is_active": True}).sort("system_name", 1):
        opened = database.entries.find_one(
            {"device_id": device["_id"], "out_time": None},
            sort=[("in_time", -1)],
        )
        result.append(serialize_device(device, opened))
    return jsonify(result)


@app.get("/api/summary")
def summary():
    database = get_database()
    today = now_local().date()
    start = to_utc(datetime.combine(today, time.min, tzinfo=TZ))
    end = to_utc(datetime.combine(today + timedelta(days=1), time.min, tzinfo=TZ))
    return jsonify(
        total=database.devices.count_documents({"is_active": True}),
        inside=database.entries.count_documents({"out_time": None}),
        exited_today=database.entries.count_documents({
            "out_time": {"$ne": None},
            "in_time": {"$gte": start, "$lt": end},
        }),
    )


@app.get("/api/history")
def history():
    database = get_database()
    rows = database.entries.find().sort("in_time", -1).limit(200)
    result = []
    for entry in rows:
        device = database.devices.find_one({"_id": entry["device_id"]})
        if not device:
            continue
        result.append({
            "id": str(entry["_id"]),
            "system_name": device["system_name"],
            "mac_address": device["mac_address"],
            "in_time": to_local_iso(entry.get("in_time")),
            "out_time": to_local_iso(entry.get("out_time")),
            "in_source": entry.get("in_source"),
            "out_source": entry.get("out_source"),
        })
    return jsonify(result)


@app.post("/api/web/<event>/<ident>")
def web_move(event, ident):
    event = event.upper()
    if event not in ("IN", "OUT"):
        return jsonify(success=False, message="Invalid event"), 400
    try:
        device_id = ObjectId(ident)
    except (InvalidId, TypeError):
        return jsonify(success=False, message="Device not found"), 404
    if not get_database().devices.find_one({"_id": device_id, "is_active": True}):
        return jsonify(success=False, message="Device not found"), 404
    ok, message = move(device_id, event, "web")
    return jsonify(success=ok, message=message), (200 if ok else 409)


@app.post("/api/agent/event")
def agent_event():
    if not TOKEN or request.headers.get("X-Agent-Token", "") != TOKEN:
        return jsonify(success=False, message="Unauthorized agent"), 401
    data = request.get_json(silent=True) or {}
    name = str(data.get("system_name", "")).strip()
    mac = str(data.get("mac_address", "")).strip()
    event = data.get("event")
    if not name or not mac or event not in ("IN", "OUT"):
        return jsonify(success=False, message="Invalid device event"), 400
    ident = register(name, mac)
    ok, message = move(ident, event, "agent")
    return jsonify(success=ok, message=message, device_id=str(ident)), (200 if ok else 409)


def alert_job():
    recipient = os.getenv("ALERT_EMAIL_TO", "").strip()
    if recipient:
        send_pending_alert(recipient, get_database(), now_local)


scheduler = BackgroundScheduler(timezone=str(TZ))
scheduler.add_job(
    alert_job,
    "cron",
    hour=int(os.getenv("ALERT_HOUR", "16")),
    minute=int(os.getenv("ALERT_MINUTE", "30")),
    id="daily-pending-alert",
    replace_existing=True,
)

if __name__ == "__main__":
    scheduler.start()
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        use_reloader=False,
    )
