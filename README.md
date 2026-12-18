# CIVIX AI

**AI-Powered Smart Garbage Complaint, Predictive Monitoring and Intelligent Municipal Resolution System**

> Report Garbage. Track Action. Verify Cleanliness. Improve.

---

## Project Overview

CIVIX AI is a full-stack smart city municipal waste management platform that enables citizens to report garbage dumping through photographs and geographic locations. The system uses computer vision (YOLOv8) to validate complaints, detects duplicates, assigns workers, verifies cleanup through AI before/after comparison, and provides predictive analytics with geographic intelligence.

**Academic Context:** 7th-Semester B.Tech Internet of Things (IoT) Skill-Based Mini Project (SBMP)

> [!IMPORTANT]
> This is a **SOFTWARE-ONLY** project. No Arduino, ESP32, Raspberry Pi, physical sensors, or IoT hardware is used. All data comes from citizen-uploaded images, geographic coordinates, and clearly labeled synthetic datasets.

---

## Key Features

**Citizens**
- Report garbage with a photo and a map pin; the AI checks the photo before it is sent
- Follow each complaint: progress, deadline, timeline, before/after photos with the AI's boxes drawn on them
- Rate the cleaning, or reopen a complaint with a reason and a new photo
- Ask the civic assistant ("track my complaints", "what does verification pending mean")

**Administrators**
- Complaint queue with server-side search, filters, sorting, pages and CSV export
- Worker recommendations based on real distance, open tasks and past approvals
- Approve a cleaning or send it back for re-cleaning, with the AI comparison next to it
- Possible duplicate reports, matched by photo, distance and time
- Map with pins, DBSCAN hotspots and a heatmap; surge alerts per ward
- Route planning that also assigns the stops and appears in the worker's portal
- Analytics: on-time rate, average time, ratings, wards, categories and a 7-day forecast
- Create and deactivate staff accounts

**Workers**
- Tasks with deadlines and the administrator's instructions
- The planned route, opened in Google Maps with one tap
- Instant AI feedback on the cleaning photo

**Everyone:** live notifications, and a layout that works on phones.

---

## Live Demo and Mock Test

Open `/demo` (no login needed):

- **Guided demo:** one complaint from report to resolved, in five steps. The visitor plays the citizen, admin and worker, and can send an uncleaned photo to see the AI catch it.
- **Mock test:** 15 checks of the main features, run live on the server with mock data.

Both use the same AI engine and rules as the real portals. They work in a temporary database, so real complaints are never touched.

---

## Complaint Lifecycle

```text
Registered → Approved → Assigned → In Progress → Verification Pending → Resolved
     ↓                                  ↑                  ↓                ↓
  Rejected                              └──── Re-clean ────┘             Reopened → Assigned again
```

The server refuses any other jump, for example resolving a complaint that nobody has cleaned.

**Map Marker Colors:**

| Color | Meaning |
|-------|---------|
| 🔴 **RED** | Valid complaint awaiting cleanup |
| 🟠 **ORANGE** | Cleaning in progress / verification pending |
| 🟢 **GREEN** | Resolved and admin-approved |
| ⚫ **GRAY** | Rejected or inactive |

---

## Technology Stack

### Backend

| Technology | Purpose |
|---|---|
| Python 3.11 to 3.13 | Core language |
| FastAPI | REST API framework |
| SQLAlchemy 2.0 | ORM |
| SQLite (WAL) / PostgreSQL | Database |
| JWT (python-jose) | Authentication |
| Pydantic v2 | Data validation |
| WebSockets | Real-time notifications |

### Frontend

| Technology | Purpose |
|---|---|
| React 18 | UI framework |
| Vite 7 | Build tool |
| Tailwind CSS | Styling |
| React Router v7 | Navigation |
| Axios | HTTP client |
| Leaflet / React-Leaflet | Interactive maps |
| Recharts | Data visualization |
| Lucide React | Icons |

### AI/ML

| Technology | Purpose |
|---|---|
| YOLOv8 (fine-tuned, 6 waste types) + YOLOv8n (COCO) | Garbage detection and cleanup comparison |
| YOLOv8n backbone features | Matching duplicate photos |
| XGBoost | 7-day complaint forecast |
| ONNX Runtime | Runs all of the above without PyTorch |
| DBSCAN (own implementation, tested against scikit-learn) | Hotspot clustering |
| Google OR-Tools, or our own local search on Vercel | Route optimization |

---

## Project Structure

```text
CIVIX-AI/
├── backend/app/            # FastAPI: routes, services, models, login, WebSocket, sample data
├── frontend/src/           # React: pages per role, shared components
├── ai_engine/              # Detection, cleanup check, duplicates, hotspots, surges, forecast
│   └── trained_models/     # yolov8_garbage.onnx, yolov8n.onnx
├── optimization/           # Route optimizer, worker scoring
├── chatbot/                # Civic assistant
├── datasets/
│   ├── synthetic_data/     # 6,200 simulated records used by the forecast
│   └── sample_evidence/    # Before/after photos for trying the app
├── scripts/                # Seeding, training, ONNX export
├── tests/backend/          # Automated tests
├── api/, vercel.json, pyproject.toml  # Vercel deployment
├── Dockerfile, render.yaml # One-service deployment
└── docker-compose.yml      # Local Postgres setup
```

---

## Quick Start

You need **Python 3.11 to 3.13** and **Node.js 20.19 or newer**. Use two terminals.

**Terminal 1: backend**

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On the first start an empty database is filled with sample data. This takes about 10 seconds.

**Terminal 2: frontend**

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. No `.env` file is needed for local use.

### Demo Credentials

| Role | Email | Password |
|---|---|---|
| Admin | admin@civix.demo | Admin@123 |
| Citizen | citizen1@civix.demo | Citizen@123 |
| Worker | worker1@civix.demo | Worker@123 |

> [!TIP]
> The login page has **1-click demo login buttons**. To try the full flow, use the photos in `datasets/sample_evidence`: report `can_before.jpg` as the citizen, assign it as the admin, then submit `can_after.jpg` as the worker. (The "after" photos are the same pictures with the garbage edited out.)

---

## API Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Full Reference:** [documentation/api_documentation.md](documentation/api_documentation.md)

---

## Deploy on Vercel (recommended)

The website, API and AI run as one Vercel project. It does not go to sleep for minutes like free servers do.

1. Push this project to GitHub.
2. On [vercel.com/new](https://vercel.com/new) import the repository. Root Directory `./`, change nothing else, press **Deploy**.
3. In the project open **Storage**, create a **Neon** (Postgres) database in the region **Washington, D.C. (iad1)**, and connect it to this project.
4. Open **Deployments**, and choose **Redeploy** on the newest one.

The first sign-in takes a little longer because the sample data is created then. Complaints and photos are kept in the database.

How it fits: Vercel allows about 225 MB without extra installation steps, so the AI weights are stored as 16-bit numbers (`scripts/shrink_onnx.py`), image handling uses NumPy and Pillow instead of OpenCV, and `pyproject.toml` leaves out OR-Tools. `route_optimizer.py` then uses its own local search, which the tests compare with OR-Tools. The site asks for new notifications every 12 seconds there instead of using a WebSocket.

## Deploy on Render

The `Dockerfile` builds everything as **one service** too.

1. On [render.com](https://render.com) choose **New > Blueprint** and select the repository. `render.yaml` fills in the settings.
2. `DATABASE_URL`: leave empty for a demo that resets itself, or paste a Postgres address to keep data.
3. Press **Apply** and open the address Render gives you.

On the free plan the app sleeps after 15 minutes without visitors, and photo checks are slow.

### Docker Compose (local, with Postgres)

```bash
docker compose up --build      # website: http://localhost:3000
```

---

## AI Model Training (Optional)

```bash
pip install -r backend/requirements-ml.txt
python scripts/generate_synthetic_data.py   # new simulated history
python scripts/train_models.py              # train the XGBoost forecast
python scripts/export_onnx.py               # convert the models for the app
python scripts/shrink_onnx.py               # halve their size
```

---

## Running Tests

```bash
pip install -r backend/requirements-dev.txt
python -m pytest
```

47 automated tests cover the whole workflow with real photos. They use a temporary database.

---

## Good to Know

- The forecast learned from **simulated** records, so it demonstrates the method; it does not predict the real city.
- The improvement score compares how much of each photo is covered by detected garbage. It does not measure weight or volume, and an administrator always makes the final decision.
- Route distances are straight lines between stops.

---

## Documentation

| Document | Description |
|---|---|
| [Architecture](documentation/architecture.md) | System architecture and component design |
| [Database Design](documentation/database_design.md) | Schema, ER diagrams, and model relationships |
| [API Reference](documentation/api_documentation.md) | Complete REST API endpoint documentation |
| [AI/ML Models](documentation/model_documentation.md) | Model architectures, training, and evaluation |
| [Testing Report](documentation/testing_report.md) | Version 1 test report (kept for reference) |
| [User Guide](documentation/user_guide.md) | End-user walkthrough for all roles |

---

## Environment Variables

All are optional for local use. See [.env.example](.env.example).

| Variable | Description |
|---|---|
| `DATABASE_URL` | Empty = local SQLite file; or a Postgres address. Vercel fills it in when you connect a database |
| `SECRET_KEY` | Signs login tokens. With Postgres a key is made from the database address if this is empty |
| `STAFF_ACCESS_CODE` | Lets workers and admins register with a code. Empty = only admins create staff |
| `SEED_DEMO_DATA` | `true` fills an empty database with sample data and demo logins |
| `ENVIRONMENT` | `production` turns on stricter defaults |
| `UPLOAD_DIR` | Photo folder (SQLite setup only) |
| `CITY_UTC_OFFSET_MINUTES` | Time zone for daily charts, default 330 (India) |

For a real municipality, set `SEED_DEMO_DATA=false` so that no demo accounts exist.

---

## License

Academic project — not for commercial use.

## Authors

B.Tech IoT, 7th Semester — Skill-Based Mini Project (SBMP)
