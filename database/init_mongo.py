import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
load_dotenv(ROOT / ".env")

uri = os.getenv("MONGODB_URI", "").strip()
if not uri or "<db_username>" in uri or "<db_password>" in uri:
    raise SystemExit("Configure a valid MONGODB_URI in the project-root .env file.")

client = MongoClient(uri, serverSelectionTimeoutMS=8000, tz_aware=True, appname="LAPTRACK-index-setup")
try:
    client.admin.command("ping")
    database = client[os.getenv("MONGODB_DATABASE", "laptrack_db")]

    database.devices.create_index("device_key", unique=True, name="uq_devices_device_key")
    database.entries.create_index(
        [("device_id", ASCENDING), ("in_time", DESCENDING)],
        name="idx_entries_device_time",
    )
    database.entries.create_index(
        [("in_time", DESCENDING)],
        name="idx_entries_time",
    )
    database.entries.create_index(
        [("device_id", ASCENDING)],
        unique=True,
        partialFilterExpression={"out_time": {"$type": "null"}},
        name="uq_entries_one_open_per_device",
    )
    database.alert_log.create_index(
        [("alert_date", ASCENDING), ("recipient", ASCENDING)],
        unique=True,
        name="uq_alert_day_recipient",
    )
    print("LAPTRACK MongoDB connection: OK")
    print("Database:", database.name)
    print("Collections and indexes: ready")
finally:
    client.close()
