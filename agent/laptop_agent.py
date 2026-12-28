import os
import socket
import time
import uuid

import requests
from dotenv import load_dotenv

load_dotenv()
SERVER = os.getenv("LAPTRACK_SERVER_URL", "http://127.0.0.1:5000").rstrip("/")
TOKEN = os.getenv("AGENT_API_TOKEN", "")


def mac_address():
    number = uuid.getnode()
    return ":".join(f"{(number >> shift) & 255:02X}" for shift in range(40, -1, -8))


def send(event):
    payload = {
        "system_name": socket.gethostname(),
        "mac_address": mac_address(),
        "event": event,
    }
    response = requests.post(
        SERVER + "/api/agent/event",
        json=payload,
        headers={"X-Agent-Token": TOKEN},
        timeout=10,
    )
    if response.status_code == 409:
        data = response.json()
        if data.get("message") == "Already marked IN" and event == "IN":
            print("Laptop is already marked IN; agent will continue.")
            return
    response.raise_for_status()
    print(response.json().get("message", "Event sent"))


def main():
    if not TOKEN:
        raise SystemExit("Configure AGENT_API_TOKEN before starting the agent")
    try:
        send("IN")
        print("Agent running. Press Ctrl+C for graceful OUT event.")
        while True:
            time.sleep(30)
    except KeyboardInterrupt:
        try:
            send("OUT")
        except requests.RequestException as exc:
            print("OUT event delivery failed; staff must verify:", exc)
    except requests.RequestException as exc:
        raise SystemExit("Server connection failed: " + str(exc))


if __name__ == "__main__":
    main()
