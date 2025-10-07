# tomorrow

**Tomorrow** is a web-based activity recommendation service that suggests things to do tomorrow based on user preferences and location. Results stream live to the frontend as they're discovered.

## 🧭 Overview

- Users search by location and date.
- The backend builds a "circuit" to stream suggestions.
- Results appear live via WebSocket.
- Mock data now powers the flow; real sources coming soon.

---

## 🌎 Project Structure

project-root/
├── backend/ # Flask + Celery + Redis + Socket.IO
│ ├── app.py
│ ├── server.py
│ ├── run.py
│ ├── config.py
│ ├── cli.py
│ ├── celery_app.py
│ ├── circuit.py
│ ├── circuit_io.py
│ ├── circuit_service.py
│ ├── redis_client.py
│ ├── log_config.py
│ ├── routes.py
│ ├── ws.py
│ ├── tasks/
│ └── tests/
│
├── frontend/ # Vite + React + Tailwind (PWA-ready)
│ ├── src/
│ ├── locales/
│ ├── package.json
│ └── vite.config.js
└── README.md

---

## 🚀 Getting Started

### Backend (API server + WebSocket + workers)

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
FLASK_APP=app python run.py run

In a separate terminal:

```
# Start Celery worker
PYTHONPATH=backend celery -A celery_app.celery worker -Q tomorrow -l INFO
```

### Frontend

```
cd frontend
npm install
npm run dev
```

### 🌐 API
POST /search

Request JSON:

```
{
  "lat": 42.36,
  "lng": -71.06,
  "date": "2025-10-10"
}
```


Response:

```
{
  "circuit_id": "abc123..."
}
```

Use circuit_id to connect via WebSocket: /circuit/<circuit_id>

## ⚙️ Environment Variables

### Backend

```
FLASK_APP=app
DEBUG=1
VERBOSE=1 (optional logging)
```

### Frontend (in .env)

VITE_FIREBASE_API_KEY, etc. (if using Firebase)

📦 Deployment

You can deploy to Railway or your preferred host.

Build backend Docker image or use gunicorn -k eventlet.

Deploy frontend with npm run build.

🛠 Dev Notes

Circuit results stream via Redis Stream → Celery → Socket.IO.

CircuitEmitter abstracts all circuit output.

Logging is context-aware (cli, server, debug).

Unit tests use MockEmitter to simulate real flows.

Redis used for streaming, control blocks, and task coordination.

🧠 TODO

  * Replace mock data with live Places, Events, Weather integrations.

  * Enhance scoring based on user preferences.

  * Cache common searches for speed.

  * Add authentication and profiles.

  * Improve UI for real-time updates and mobile usability.

👥 Inspiration / Competitors

  * Google Maps

  * Tripadvisor

  * Atlas Obscura

  * Eventbrite

  * LikeALocal

