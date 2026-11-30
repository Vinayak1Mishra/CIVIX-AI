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

- 🔍 **AI Garbage Detection** — YOLOv8 object detection with waste classification
- 📸 **Before/After Verification** — AI compares cleanup evidence photographs
- 🗺️ **GIS Mapping** — Interactive Leaflet maps with color-coded complaint markers and heatmaps
- 🔁 **Duplicate Detection** — Image embeddings + geographic + temporal proximity analysis
- 📊 **Predictive Forecasting** — XGBoost 7-day complaint volume prediction
- 🎯 **Hotspot Detection** — DBSCAN geographic clustering of recurring dumping zones
- ⚡ **Anomaly Detection** — Statistical z-score spike monitoring
- 🚛 **Route Optimization** — Google OR-Tools VRP solver for cleaning routes
- 🤖 **AI Chatbot** — Intent-based civic assistant with complaint status lookup
- 🔔 **Real-time Notifications** — WebSocket-based instant updates
- 👥 **Role-Based Access** — Citizen, Admin, and Worker portals with JWT auth

---

## Complaint Lifecycle

```
Registered → Pending Review → Assigned → In Progress → Verification Pending → Resolved
                  ↓                                              ↓
               Rejected                                    [Failed] → Re-clean
                                                          Resolved → Reopened
```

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
| Python 3.13 | Core language |
| FastAPI | REST API framework |
| SQLAlchemy 2.0 | ORM |
| SQLite (WAL) / PostgreSQL | Database |
| JWT (python-jose) | Authentication |
| Pydantic v2 | Data validation |
| Alembic | Database migrations |
| WebSockets | Real-time notifications |

### Frontend

| Technology | Purpose |
|---|---|
| React 18 | UI framework |
| Vite 5 | Build tool |
| Tailwind CSS | Styling |
| React Router v6 | Navigation |
| Axios | HTTP client |
| Leaflet / React-Leaflet | Interactive maps |
| Recharts | Data visualization |
| Lucide React | Icons |

### AI/ML

| Technology | Purpose |
|---|---|
| Ultralytics YOLOv8 | Garbage detection |
| MobileNetV3 (torchvision) | Image embeddings & classification |
| XGBoost | Time-series forecasting |
| scikit-learn DBSCAN | Hotspot clustering |
| OpenCV | Image processing |
| Google OR-Tools | Route optimization |
| NumPy, Pandas | Data processing |

---

## Project Structure

```
CIVIX-AI/
├── backend/
│   ├── app/
│   │   ├── authentication/     # JWT auth & RBAC
│   │   ├── database/           # SQLAlchemy connection
│   │   ├── models/             # 21 database models
│   │   ├── routes/             # 10 API routers
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/           # Business logic services
│   │   └── websocket/          # WebSocket manager
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/              # 19+ page components
│   │   ├── components/         # Reusable UI components
│   │   ├── services/           # API service layer
│   │   └── context/            # Auth context
│   └── package.json
├── ai_engine/
│   ├── garbage_detection/      # YOLOv8 pipeline
│   ├── waste_classification/   # MobileNetV3
│   ├── duplicate_detection/    # Cosine similarity
│   ├── cleanup_verification/   # Before/after comparison
│   ├── hotspot_detection/      # DBSCAN clustering
│   ├── forecasting/            # XGBoost pipeline
│   └── anomaly_detection/      # Z-score monitoring
├── optimization/
│   ├── route_optimizer.py      # OR-Tools VRP
│   └── worker_assignment.py    # Multi-factor scoring
├── chatbot/
│   └── assistant.py            # Intent-based chatbot
├── scripts/
│   ├── seed_database.py        # Demo data seeding
│   └── generate_synthetic_data.py  # Historical data
├── datasets/
│   └── synthetic_data/         # 6,200 historical records
├── tests/
│   └── backend/                # 14 acceptance tests
├── documentation/              # Project documentation
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.11+ (recommended: Miniforge/Conda)
- Node.js 18+ and npm
- Git

### 1. Clone & Setup Environment

```bash
git clone <repository-url>
cd CIVIX-AI
cp .env.example .env
```

### 2. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
cd ..
```

### 3. Seed the Database

```bash
python scripts/seed_database.py
```

This creates the SQLite database with demo data: 3 citizens, 4 workers, 1 admin, 50 complaints, hotspots, anomaly alerts, and SLA records.

### 4. Start Backend Server

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs) (Swagger UI)

### 5. Install & Start Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend: [http://localhost:5173](http://localhost:5173)

### Demo Credentials

| Role | Email | Password |
|---|---|---|
| Admin | admin@civix.demo | Admin@123 |
| Citizen | citizen1@civix.demo | Citizen@123 |
| Worker | worker1@civix.demo | Worker@123 |

> [!TIP]
> The login page also provides **1-click demo login buttons** for quick access to each role's portal.

---

## API Documentation

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Full Reference:** [documentation/api_documentation.md](documentation/api_documentation.md)

---

## AI Model Training (Optional)

```bash
# Generate synthetic historical data
python scripts/generate_synthetic_data.py

# Train XGBoost forecasting model
python scripts/train_models.py

# Evaluate trained models
python scripts/evaluate_models.py
```

---

## Running Tests

```bash
python tests/backend/test_all_scenarios.py
```

All 14 functional acceptance tests should pass.

---

## Documentation

| Document | Description |
|---|---|
| [Architecture](documentation/architecture.md) | System architecture and component design |
| [Database Design](documentation/database_design.md) | Schema, ER diagrams, and model relationships |
| [API Reference](documentation/api_documentation.md) | Complete REST API endpoint documentation |
| [AI/ML Models](documentation/model_documentation.md) | Model architectures, training, and evaluation |
| [Testing Report](documentation/testing_report.md) | Test strategy, results, and coverage |
| [User Guide](documentation/user_guide.md) | End-user walkthrough for all roles |

---

## Docker Deployment

```bash
docker-compose up --build
```

---

## Environment Variables

See [.env.example](.env.example) for all configurable variables:

| Variable | Description |
|---|---|
| `DATABASE_URL` | Database connection string |
| `SECRET_KEY` | JWT signing key |
| `AI_MODE` | `"demo"` or `"production"` |
| `UPLOAD_DIR` | Image storage path |
| `CORS_ORIGINS` | Allowed frontend origins |

---

## License

Academic project — not for commercial use.

## Authors

B.Tech IoT, 7th Semester — Skill-Based Mini Project (SBMP)
