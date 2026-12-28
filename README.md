# LAPTRACK
Laptop Entry & Exit Management for an authorized college computer lab.

## Features
- Flask dashboard with staff IN/OUT actions
- Windows agent registers hostname and MAC address, checks IN at startup and attempts OUT on graceful Ctrl+C
- MySQL entry history
- Daily 4:30 PM Asia/Kolkata pending-OUT email alert

## Setup
1. Run database/schema.sql in MySQL Workbench.
2. Create venv: `python -m venv .venv`
3. Activate: `.venv\\Scripts\\Activate.ps1`
4. Install: `pip install -r requirements.txt`
5. Copy .env.example to .env and configure database, agent token and SMTP credentials.
6. Start: `python backend/app.py`
7. Open http://127.0.0.1:5000

## Agent
Set LAPTRACK_SERVER_URL and AGENT_API_TOKEN, then run `python agent/laptop_agent.py` on each authorized lab laptop. It sends IN on startup and attempts OUT on graceful Ctrl+C. Forced shutdown, power loss or network failure may prevent OUT; such records remain pending for staff verification.

## Important
Use only with lab authorization and notice. MAC addresses are not secure identity and may be randomized. Keep .env private. Do not expose the development server publicly. Add staff authentication, HTTPS and per-device credentials before production deployment.
