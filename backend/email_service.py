import os
import smtplib
from datetime import ZoneInfo
from email.message import EmailMessage

from pymongo.errors import DuplicateKeyError


def send_pending_alert(recipient, database, now_func):
    today = now_func().date()
    today_key = today.isoformat()

    pending = []
    for entry in database.entries.find({"out_time": None}).sort("in_time", 1):
        device = database.devices.find_one({"_id": entry["device_id"]})
        if device:
            entry_time = entry.get("in_time")
            if entry_time and entry_time.tzinfo is None:
                entry_time = entry_time.replace(tzinfo=ZoneInfo("UTC"))
            local_entry_time = entry_time.astimezone(now_func().tzinfo) if entry_time else None
            pending.append({
                "system_name": device["system_name"],
                "mac_address": device["mac_address"],
                "in_time": local_entry_time.isoformat(timespec="seconds") if local_entry_time else "Unknown",
            })

    if not pending:
        return {"sent": False, "pending": 0}

    if database.alert_log.find_one({"alert_date": today_key, "recipient": recipient}):
        return {"sent": False, "pending": len(pending), "reason": "Already sent today"}

    host = os.getenv("SMTP_HOST", "")
    user = os.getenv("SMTP_USERNAME", "")
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", "") or user
    if not all([host, user, password, sender]):
        raise RuntimeError("SMTP settings are incomplete")

    lines = [
        "LAPTRACK - Pending Laptop Exit Alert",
        "Date: " + str(today),
        "",
        "The following laptop(s) are still marked IN:",
        "",
    ]
    for item in pending:
        lines.extend([
            "System name: " + item["system_name"],
            "MAC address: " + item["mac_address"],
            "Entry time: " + item["in_time"],
            "Status: NOT CHECKED OUT",
            "",
        ])

    message = EmailMessage()
    message["Subject"] = f"LAPTRACK: {len(pending)} laptop(s) pending OUT"
    message["From"] = sender
    message["To"] = recipient
    message.set_content("\n".join(lines))

    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587"))) as smtp:
        smtp.starttls()
        smtp.login(user, password)
        smtp.send_message(message)

    try:
        database.alert_log.insert_one({
            "alert_date": today_key,
            "recipient": recipient,
            "pending_count": len(pending),
            "sent_at": now_func(),
        })
    except DuplicateKeyError:
        return {"sent": True, "pending": len(pending), "note": "Alert log already recorded"}

    return {"sent": True, "pending": len(pending)}
