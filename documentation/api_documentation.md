# CIVIX AI — Comprehensive REST & WebSocket API Specification

**Project:** CIVIX AI — AI-Powered Smart Garbage Complaint, Predictive Monitoring and Intelligent Municipal Resolution System  
**Framework:** FastAPI 0.115.0 (ASGI / Uvicorn)  
**Base URL:** `http://localhost:8000`  
**Authentication Scheme:** HTTP Bearer JSON Web Token (JWT / HS256)  
**Standard Header:** `Authorization: Bearer <access_token>`  

---

> [!IMPORTANT]
> **Changes in version 2.** The live, always correct reference is `/docs` on the running server. Where the sections below differ, this list is right:
>
> | Area | Change |
> |---|---|
> | Register | Worker/admin sign-up needs `staff_code`, or is done by an admin: `POST /api/admin/staff` |
> | Status changes | A change that makes no sense returns **409** (for example resolving an uncleaned complaint) |
> | Photos | Checked to be real images, shrunk to 1600 px and saved as JPEG; otherwise **400** or **413** |
> | Categories | `plastic`, `paper` and `metal` are accepted as well |
> | `GET /api/complaints/{id}` | Also returns `history`, `sla`, `assigned_worker`, `verification`, `feedback`; a worker sees only own tasks |
> | `POST /api/complaints/{id}/reopen` | Optional form fields `reason` and `image` |
> | `GET /api/admin/complaints` | New: `search`, `overdue`, `open_only`, `sort` |
> | New admin calls | `GET complaints/export`, `POST send-back`, `POST anomaly-scan`, `PATCH workers/{id}/active` |
> | `POST /api/map/hotspots/refresh` | Replaces `?refresh=true`; admin only |
> | `GET /api/analytics/forecast` | Decimal values with an 80% range; accuracy at `/forecast/model`; **503** instead of invented numbers if the model is missing |
> | `POST /api/routes/optimize` | Optional `assign: true`; the worker reads it at `GET /api/worker/route` |
> | WebSocket | Connect to `/ws/notifications` and send `{"token": "..."}` as the first message |

## 1. Global Response Standards & Error Codes

All REST endpoints follow standard HTTP semantics:
- `200 OK`: Request succeeded; returns resource data.
- `201 Created`: Resource successfully created (complaints, accounts, feedback).
- `400 Bad Request`: Validation failure or schema violation.
- `401 Unauthorized`: Missing, invalid, or expired JWT token.
- `403 Forbidden`: Insufficient role permissions (RBAC restriction).
- `404 Not Found`: Target resource does not exist.

### Standard Error Response Format
```json
{
  "detail": "Descriptive explanation of the error condition."
}
```

---

## 2. Authentication Router (`/api/auth`)

### 2.1. Register Account
- **Method / Path:** `POST /api/auth/register`
- **Access Level:** Public
- **Request Body (`application/json`):**
```json
{
  "email": "citizen2@civix.demo",
  "password": "Password@123",
  "full_name": "Aarav Sharma",
  "role": "citizen"
}
```
*Validation:* `role` must be one of `citizen`, `admin`, `worker`. Password minimum 6 characters.
- **Success Response (`201 Created`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
  "token_type": "bearer",
  "user": {
    "id": "e2a0b1cb-9a84-47de-8b21-432fa2d48851",
    "email": "citizen2@civix.demo",
    "full_name": "Aarav Sharma",
    "role": "citizen",
    "is_active": true,
    "created_at": "2026-11-16T00:15:00"
  }
}
```

### 2.2. User Login
- **Method / Path:** `POST /api/auth/login`
- **Access Level:** Public
- **Request Body (`application/json`):**
```json
{
  "email": "admin@civix.demo",
  "password": "Admin@123"
}
```
- **Success Response (`200 OK`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
  "token_type": "bearer",
  "user": {
    "id": "8c599fb4-c4ef-4b48-8eb1-6a2c2df9df10",
    "email": "admin@civix.demo",
    "full_name": "Municipal Commissioner",
    "role": "admin",
    "is_active": true,
    "created_at": "2026-11-15T23:56:00"
  }
}
```

### 2.3. Get Authenticated User Profile
- **Method / Path:** `GET /api/auth/me`
- **Access Level:** Authenticated (`citizen`, `admin`, `worker`)
- **Success Response (`200 OK`):** Returns the `UserResponse` object of the current session bearer.

---

## 3. Citizen Complaints Router (`/api/complaints`)

### 3.1. Submit Garbage Complaint
- **Method / Path:** `POST /api/complaints/`
- **Access Level:** `citizen` only
- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `title` (string, required): e.g. "Severe dumping near park gate"
  - `description` (string, required): Detailed description
  - `waste_category` (string, required): e.g. "plastic", "organic", "mixed"
  - `latitude` (float, required): WGS 84 latitude
  - `longitude` (float, required): WGS 84 longitude
  - `address` (string, optional): Physical landmark or street address
  - `image` (binary file, required): Photographic evidence (.jpg, .png, .webp, max 10MB)
- **Automated Side-Effects Triggered:**
  1. Image stored to disk under `./storage/complaint_images/original/`.
  2. YOLOv8 object detection inference executed.
  3. Waste coverage and severity rating calculated.
  4. Multi-signal duplicate detection run against nearby unresolved complaints.
  5. SLA compliance clock initialized.
  6. Asynchronous WebSocket notifications pushed to admins and the citizen.
- **Success Response (`201 Created`):**
```json
{
  "id": "76dfaa39-2ea1-4566-a36c-94191338521e",
  "complaint_id": "CVX-2026-00051",
  "citizen_id": "90eb3e1e-ea13-43b9-a419-74f85e49cf97",
  "title": "Severe dumping near park gate",
  "description": "Continuous accumulation of plastic waste obstructing pedestrian walkway.",
  "waste_category": "plastic",
  "status": "registered",
  "severity": "high",
  "latitude": 12.9352,
  "longitude": 77.6245,
  "address": "Koramangala 4th Block, Bengaluru",
  "created_at": "2026-11-16T00:20:00",
  "updated_at": "2026-11-16T00:20:00"
}
```

### 3.2. List Personal Complaints
- **Method / Path:** `GET /api/complaints/my`
- **Access Level:** `citizen` only
- **Query Parameters:** `skip` (int, default 0), `limit` (int, default 20), `status` (string, optional)
- **Success Response (`200 OK`):**
```json
{
  "total": 3,
  "items": [
    {
      "id": "76dfaa39-2ea1-4566-a36c-94191338521e",
      "complaint_id": "CVX-2026-00051",
      "title": "Severe dumping near park gate",
      "waste_category": "plastic",
      "status": "registered",
      "severity": "high",
      "latitude": 12.9352,
      "longitude": 77.6245,
      "created_at": "2026-11-16T00:20:00"
    }
  ]
}
```

### 3.3. Get Complaint Detail
- **Method / Path:** `GET /api/complaints/{complaint_id}`
- **Access Level:** Any authenticated user. Citizens can only inspect their own complaints; Admins and Workers have global read privileges.
- **Parameters:** `complaint_id` (UUID or code string e.g. `CVX-2026-00051`)
- **Success Response (`200 OK`):** Returns full complaint entity with citizen attribution and image links.

### 3.4. Submit Citizen Feedback
- **Method / Path:** `POST /api/complaints/{complaint_id}/feedback`
- **Access Level:** `citizen` only (owner of complaint)
- **Request Body (`application/json`):**
```json
{
  "rating": 5,
  "message": "Excellent and rapid cleanup by the municipal staff!",
  "cleanliness_confirmed": true,
  "reopen_requested": false
}
```
- **Success Response (`201 Created`):** Returns created `FeedbackResponse`.

### 3.5. Citizen Reopen Request
- **Method / Path:** `POST /api/complaints/{complaint_id}/reopen`
- **Access Level:** `citizen` only (owner of complaint)
- **Precondition:** Complaint status must currently be `resolved`.
- **Success Response (`200 OK`):**
```json
{
  "message": "Reopen request submitted",
  "complaint_id": "CVX-2026-00051"
}
```

---

## 4. Administrative Control Router (`/api/admin`)

### 4.1. Administrative Dashboard Statistics
- **Method / Path:** `GET /api/admin/dashboard`
- **Access Level:** `admin` only
- **Success Response (`200 OK`):**
```json
{
  "total_complaints": 51,
  "registered": 12,
  "pending": 24,
  "resolved": 19,
  "rejected": 3,
  "active_workers": 4,
  "overdue_complaints": 5,
  "verification_pending": 4
}
```

### 4.2. Filter and Search Complaints
- **Method / Path:** `GET /api/admin/complaints`
- **Access Level:** `admin` only
- **Query Parameters:** `skip`, `limit`, `status`, `category`, `severity`
- **Success Response (`200 OK`):** Returns paginated list of complaints enriched with AI confidence scores, detection booleans, and assigned worker names.

### 4.3. Review Uncertain Complaint
- **Method / Path:** `POST /api/admin/complaints/{complaint_id}/review`
- **Access Level:** `admin` only
- **Request Body:**
```json
{
  "action": "approve",
  "notes": "Verified visually by supervisor; valid waste accumulation."
}
```
*Note:* Action can be `"approve"` (advances to `pending_review`) or `"reject"` (marks `rejected`).

### 4.4. Dispatch Worker to Complaint
- **Method / Path:** `POST /api/admin/assign`
- **Access Level:** `admin` only
- **Request Body:**
```json
{
  "complaint_id": "CVX-2026-00051",
  "worker_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "notes": "Urgent cleanup required before evening school traffic."
}
```
- **Success Response (`200 OK`):** Returns confirmation and triggers task assignment notifications.

### 4.5. Recommend Optimal Workers (AI Optimization)
- **Method / Path:** `GET /api/admin/recommend-workers?complaint_id=...`
- **Access Level:** `admin` only
- **Success Response (`200 OK`):** Returns top-5 ranked workers scored dynamically across geographic proximity, active task workload, verification pass rate, and priority urgency.

### 4.6. Approve Cleanup Verification
- **Method / Path:** `POST /api/admin/approve-resolution`
- **Access Level:** `admin` only
- **Request Body:**
```json
{
  "complaint_id": "CVX-2026-00051",
  "notes": "Inspected after-cleaning photo; site restored cleanly."
}
```
- **Effect:** Sets complaint status to `resolved`, updates worker metrics, triggers citizen notification, and switches map marker from Orange to Green.

---

## 5. Municipal Worker Router (`/api/worker`)

### 5.1. List Assigned Cleaning Tasks
- **Method / Path:** `GET /api/worker/tasks`
- **Access Level:** `worker` only
- **Success Response (`200 OK`):** Returns all active and pending assignments for the authenticated worker, including coordinates, original citizen photographs, and priority flags.

### 5.2. Mark Cleaning Started
- **Method / Path:** `POST /api/worker/tasks/{complaint_id}/start`
- **Access Level:** `worker` only (assigned worker)
- **Success Response (`200 OK`):**
```json
{
  "message": "Task started"
}
```

### 5.3. Submit Cleanup Photographic Evidence
- **Method / Path:** `POST /api/worker/tasks/{complaint_id}/upload-proof`
- **Access Level:** `worker` only (assigned worker)
- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `image` (binary file, required): After-cleaning photograph
  - `notes` (string, optional): Field observations
- **Automated AI Verification:** Automatically executes the Before-vs-After YOLO detection pipeline, computes area reduction percentage, and saves verification audit.
- **Success Response (`200 OK`):**
```json
{
  "message": "Evidence submitted successfully",
  "verification_status": "passed",
  "improvement_score": 91.5,
  "ai_recommendation": "Evidence verified: 91.5% cleanliness improvement. Recommended for administrative resolution approval."
}
```

### 5.4. Worker Performance Metrics
- **Method / Path:** `GET /api/worker/performance`
- **Access Level:** `worker` only
- **Success Response (`200 OK`):** Returns resolution hours, task completion count, verification pass rate, and recleaning percentage.

---

## 6. Geospatial & Map Router (`/api/map`)

### 6.1. Complaint Map Markers
- **Method / Path:** `GET /api/map/complaints`
- **Access Level:** Any authenticated user
- **Query Parameters:** `status`, `category`, `severity`
- **Success Response (`200 OK`):**
```json
[
  {
    "id": "76dfaa39-2ea1-4566-a36c-94191338521e",
    "complaint_id": "CVX-2026-00051",
    "lat": 12.9352,
    "lon": 77.6245,
    "status": "in_progress",
    "color": "orange",
    "severity": "high",
    "waste_category": "plastic",
    "title": "Severe dumping near park gate",
    "address": "Koramangala 4th Block",
    "created_at": "2026-11-16T00:20:00"
  }
]
```
*Marker Color Protocol:*
- `red`: Valid complaint awaiting cleaning (`registered`, `assigned`)
- `orange`: Cleaning in progress or verification pending (`in_progress`, `verification_pending`)
- `green`: Admin-approved cleanup (`resolved`)
- `gray`: Rejected or inactive (`rejected`)

### 6.2. DBSCAN Recurring Hotspots
- **Method / Path:** `GET /api/map/hotspots`
- **Success Response (`200 OK`):** Returns active hotspot cluster geometries, radius circles, complaint counts, recurrence frequencies, and risk scores.

### 6.3. Pollution Density Heatmap
- **Method / Path:** `GET /api/map/heatmap`
- **Success Response (`200 OK`):** Returns Leaflet Heat weighted points `[{"lat": 12.935, "lng": 77.624, "intensity": 0.85}, ...]`.

---

## 7. Predictive Analytics Router (`/api/analytics`)

### 7.1. Aggregated Operational Overview
- **Method / Path:** `GET /api/analytics/overview?days=30`
- **Access Level:** `admin` only
- **Success Response (`200 OK`):** Returns distribution by status, waste category, severity, and daily chronological time-series.

### 7.2. 7-Day Forward Demand Forecast (XGBoost)
- **Method / Path:** `GET /api/analytics/forecast?days_ahead=7`
- **Access Level:** `admin` only
- **Success Response (`200 OK`):**
```json
[
  {
    "area_name": "Koramangala",
    "forecast_date": "2026-11-17",
    "predicted_complaints": 9,
    "actual_complaints": null,
    "confidence_interval_low": 6.3,
    "confidence_interval_high": 11.7,
    "model_version": "XGBoost-v1.0"
  }
]
```

### 7.3. Area Anomaly Spikes (Z-Score)
- **Method / Path:** `GET /api/analytics/anomalies`
- **Access Level:** `admin` only
- **Success Response (`200 OK`):** Returns statistical spike alerts with baseline comparison and recommended actions.

---

## 8. Route Optimization Router (`/api/routes`)

### 8.1. Optimize Sanitation Route (OR-Tools VRP)
- **Method / Path:** `POST /api/routes/optimize`
- **Access Level:** `admin` only
- **Request Body:**
```json
{
  "worker_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "complaint_ids": ["CVX-2026-00001", "CVX-2026-00002", "CVX-2026-00003"]
}
```
- **Success Response (`200 OK`):**
```json
{
  "route_id": "3b29c910-1845-42b7-84bc-257a4192a014",
  "route": [
    {"stop_order": 1, "complaint_id": "CVX-2026-00003", "lat": 12.9360, "lon": 77.6260},
    {"stop_order": 2, "complaint_id": "CVX-2026-00001", "lat": 12.9390, "lon": 77.6290},
    {"stop_order": 3, "complaint_id": "CVX-2026-00002", "lat": 12.9420, "lon": 77.6320}
  ],
  "total_distance_km": 3.84,
  "estimated_minutes": 82,
  "num_stops": 3,
  "efficiency_score": 88.5,
  "method": "ortools_vrp"
}
```

---

## 9. AI Civic Assistant Chatbot (`/api/chatbot`)

### 9.1. Send Conversational Message
- **Method / Path:** `POST /api/chatbot/message`
- **Access Level:** Any authenticated user
- **Request Body:**
```json
{
  "message": "What is the status of my complaint CVX-2026-00051?"
}
```
- **Success Response (`200 OK`):**
```json
{
  "response": "Your complaint CVX-2026-00051 (Plastic waste) is currently In Progress. A municipal worker has been dispatched and started cleaning.",
  "intent": "status_check",
  "conversation_id": "9f3a12bb-1874-4b55-89cd-59701192eab8"
}
```

### 9.2. Retrieve Conversation History
- **Method / Path:** `GET /api/chatbot/history`
- **Access Level:** Any authenticated user

---

## 10. Real-Time WebSockets (`/ws`)

### 10.1. User Notification Stream
- **Path:** `ws://localhost:8000/ws/notifications/{user_id}`
- **Protocol:** WebSocket
- **Payload Format:** JSON
- **Sample Event:**
```json
{
  "type": "notification",
  "data": {
    "title": "Evidence Submitted - Review Required",
    "message": "Worker Rajesh Kumar submitted cleanup evidence for CVX-2026-00051. AI result: passed.",
    "complaint_id": "76dfaa39-2ea1-4566-a36c-94191338521e",
    "timestamp": "2026-11-16T00:25:00"
  }
}
```
