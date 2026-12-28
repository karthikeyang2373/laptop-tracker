# LAPTRACK
Laptop Entry & Exit Management for an authorized college computer lab.

## Features
- Flask dashboard with staff IN/OUT actions
- Windows agent registers hostname and MAC address, checks IN at startup and attempts OUT on graceful Ctrl+C
- MongoDB Atlas device and entry history
- Daily 4:30 PM Asia/Kolkata pending-OUT email alert

## MongoDB Atlas setup
1. Create a MongoDB Atlas cluster and a database user with read/write access.
2. Add the IP address of the computer running the Flask backend in Atlas Network Access. If the backend is hosted elsewhere, allow that server's outbound IP instead.
3. In Atlas, open the cluster, choose Connect -> Drivers -> Python, and copy the connection URI.
4. Set `MONGODB_URI` in your local `.env` file. Include the database name or set `MONGODB_DATABASE=laptrack_db`.
5. Keep the URI private. Never commit `.env` or paste database passwords into issues or chat.

## Local setup (Windows PowerShell)
1. Create a virtual environment: `python -m venv .venv`
2. Activate it: `.venv\Scripts\Activate.ps1`
3. Install packages: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and configure MongoDB Atlas, agent token and SMTP credentials.
5. Create MongoDB indexes: `python database/init_mongo.py`
6. Start the app: `python backend/app.py`
7. Open http://127.0.0.1:5000 and check http://127.0.0.1:5000/api/health.

## Windows agent
Set `LAPTRACK_SERVER_URL` and the same `AGENT_API_TOKEN` in the agent's environment, then run `python agent/laptop_agent.py` on each authorized lab laptop. The agent sends IN on startup and attempts OUT on graceful Ctrl+C. Forced shutdown, power loss or network failure may prevent OUT; such records remain pending for staff verification.

## Data collections
- `devices`: registered laptop details
- `entries`: IN/OUT events
- `alert_log`: daily pending-exit alert history

## Important
Use only with lab authorization and notice. MAC addresses can be randomized and are not secure identity. Keep `.env` private. Do not expose the development server publicly. Add staff authentication, HTTPS and per-device credentials before production deployment. Email alerts require valid SMTP settings.
