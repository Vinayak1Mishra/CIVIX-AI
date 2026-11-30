# CIVIX AI — Relational Database Architecture & Schema Specification

**Project:** CIVIX AI — AI-Powered Smart Garbage Complaint, Predictive Monitoring and Intelligent Municipal Resolution System  
**Document Version:** 1.0.0  
**Target Environment:** SQLite WAL (Local / Testing) & PostgreSQL 15+ with PostGIS Extension (Production)  
**ORM Framework:** SQLAlchemy 2.0 with Declarative Base & Pydantic v2 Serialization  

---

## 1. Architectural Overview & Dialect Portability

CIVIX AI employs a hybrid, dialect-agnostic relational schema. To ensure seamless transitions between local development/evaluation environments (SQLite with Write-Ahead Logging `WAL` mode) and enterprise municipal production clusters (PostgreSQL with PostGIS spatial indices), the schema abstracts UUID and spatial handling:

1. **Platform-Independent UUID (`GUID` TypeDecorator):**  
   SQLite lacks a native UUID binary column. The custom `GUID` decorator serializes Python `uuid.UUID` objects to `CHAR(36)` strings upon insert/update and deserializes them cleanly upon retrieval. On PostgreSQL, this transparently maps to native `UUID`.
2. **Geographical Coordinates:**  
   Locations are stored as high-precision 64-bit floating point numbers (`latitude`, `longitude` in WGS 84 / EPSG:4326) in SQLite, backed by compound composite indexes (`ix_complaints_location`), with direct migration compatibility to PostGIS `geography(Point, 4326)` columns and `GIST` spatial indexes.
3. **Structured Analytical Payloads:**  
   Polymorphic and analytical structures (YOLO bounding boxes, multi-class distribution dictionaries, VRP routing route stops, and XGBoost confidence boundaries) are stored in standard `JSON` columns, supporting PostgreSQL `JSONB` binary indexing.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ complaints : "files"
    users ||--o{ assignments : "assigned_worker"
    users ||--o{ assignments : "assigned_by_admin"
    users ||--o{ notifications : "receives"
    users ||--o| worker_metrics : "performance"
    users ||--o{ routes : "executes"
    users ||--o{ chatbot_conversations : "participates"
    users ||--o{ feedback : "submits"
    
    incidents ||--o{ complaints : "groups"
    incidents ||--o{ incident_reports : "aggregates"
    
    complaints ||--o{ complaint_images : "contains"
    complaints ||--o| ai_analysis : "evaluated_by"
    complaints ||--o{ duplicate_matches : "matched_with"
    complaints ||--o| assignments : "allocated_to"
    complaints ||--o{ verifications : "verified_via"
    complaints ||--o{ notifications : "triggers"
    complaints ||--o{ complaint_history : "tracks_audit"
    complaints ||--o{ feedback : "evaluated_by"
    complaints ||--o| sla_records : "monitored_by"
    complaints ||--o{ route_stops : "visited_by"

    routes ||--o{ route_stops : "contains"
    chatbot_conversations ||--o{ chatbot_messages : "records"

    users {
        string id PK
        string email UK
        string hashed_password
        string full_name
        string role
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    complaints {
        string id PK
        string complaint_id UK
        string citizen_id FK
        string title
        string description
        string waste_category
        string status
        string severity
        float latitude
        float longitude
        string address
        string incident_id FK
        datetime created_at
        datetime updated_at
    }

    ai_analysis {
        string id PK
        string complaint_id FK
        string model_mode
        boolean garbage_detected
        json waste_classes
        float confidence_score
        string severity_estimate
        json bounding_boxes
        float coverage_percentage
        string validation_status
        string ai_message
        datetime created_at
    }

    verifications {
        string id PK
        string complaint_id FK
        string before_image_id FK
        string after_image_id FK
        float before_garbage_area
        float after_garbage_area
        float improvement_score
        string verification_status
        string ai_recommendation
        string admin_decision
        string admin_notes
        datetime verified_at
        datetime admin_approved_at
    }

    assignments {
        string id PK
        string complaint_id FK
        string worker_id FK
        string assigned_by FK
        string status
        string notes
        datetime assigned_at
        datetime accepted_at
        datetime started_at
        datetime completed_at
    }

    sla_records {
        string id PK
        string complaint_id FK
        string priority
        int deadline_hours
        datetime assigned_at
        datetime deadline_at
        datetime resolved_at
        boolean is_overdue
        datetime escalated_at
    }

    hotspots {
        string id PK
        string hotspot_code UK
        string area_name
        float center_latitude
        float center_longitude
        float radius_meters
        int complaint_count
        float recurrence_frequency
        float avg_severity
        float risk_score
        json waste_categories
        datetime last_reported_at
        datetime detected_at
        boolean is_active
    }
```

---

## 3. Enumeration Master Reference

| Enum Type | Values | Description |
|---|---|---|
| `UserRole` | `citizen`, `admin`, `worker` | Role-based authorization boundaries |
| `WasteCategory` | `household`, `commercial`, `construction`, `hazardous`, `electronic`, `organic`, `recyclable`, `mixed` | Municipal waste categorization streams |
| `ComplaintStatus` | `registered`, `pending_review`, `assigned`, `in_progress`, `verification_pending`, `resolved`, `rejected`, `reopened` | State machine nodes for complaint lifecycle |
| `SeverityLevel` | `low`, `medium`, `high`, `critical` | AI-inferred triage priority based on bounding area |
| `ImageType` | `original`, `after_cleaning` | Classification of photographic evidence |
| `AIModelMode` | `real`, `demo` | Distinguishes YOLO weights vs deterministic simulation |
| `ValidationStatus` | `valid`, `invalid`, `review` | Automated CV triage verdict |
| `AssignmentStatus` | `assigned`, `accepted`, `in_progress`, `completed`, `reassigned` | Worker dispatch workflow states |
| `VerificationStatus` | `passed`, `failed`, `manual_review` | Before/after cleanliness comparison verdict |
| `AdminDecision` | `approved`, `rejected` | Final human-in-the-loop audit verdict |
| `RouteStatus` | `planned`, `active`, `completed` | Status of OR-Tools VRP sequence |
| `StopStatus` | `pending`, `completed` | Waypoint status along worker cleaning route |
| `ChatRole` | `user`, `assistant` | Conversational message attribution |

---

## 4. Comprehensive Table Specifications

### 4.1. `users`
Stores identity, credentials, roles, and administrative flags.
- **`id`** (`GUID` / `CHAR(36)`, Primary Key, default UUIDv4)
- **`email`** (`VARCHAR(255)`, Unique, Not Null, Index: `ix_users_email`)
- **`hashed_password`** (`VARCHAR(255)`, Not Null, bcrypt salted hash truncated to 72 bytes)
- **`full_name`** (`VARCHAR(255)`, Not Null)
- **`role`** (`VARCHAR(50)`, Not Null, default: `'citizen'`)
- **`is_active`** (`BOOLEAN`, Not Null, default: `True`)
- **`created_at`** (`DATETIME`, Not Null, default: `utcnow`)
- **`updated_at`** (`DATETIME`, Not Null, default: `utcnow`, onupdate: `utcnow`)

### 4.2. `complaints`
Central business entity capturing citizen waste reports and geospatial metadata.
- **`id`** (`GUID`, Primary Key, default UUIDv4)
- **`complaint_id`** (`VARCHAR(20)`, Unique, Not Null, Index: `ix_complaints_complaint_id`, e.g. `CVX-2026-00042`)
- **`citizen_id`** (`GUID`, Foreign Key `users.id`, Not Null, Index: `ix_complaints_citizen_id`)
- **`title`** (`VARCHAR(500)`, Not Null)
- **`description`** (`TEXT`, Not Null)
- **`waste_category`** (`VARCHAR(50)`, Not Null)
- **`status`** (`VARCHAR(50)`, Not Null, default: `'registered'`, Index: `ix_complaints_status`)
- **`severity`** (`VARCHAR(50)`, default: `'medium'`)
- **`latitude`** (`FLOAT`, Not Null)
- **`longitude`** (`FLOAT`, Not Null)
- **`address`** (`TEXT`, Nullable)
- **`incident_id`** (`GUID`, Foreign Key `incidents.id`, Nullable)
- **`created_at`** (`DATETIME`, Not Null, default: `utcnow`, Index: `ix_complaints_created_at`)
- **`updated_at`** (`DATETIME`, Not Null, default: `utcnow`)
- **Composite Index:** `ix_complaints_location (latitude, longitude)`

### 4.3. `complaint_images`
Maintains binary storage pointers and metadata for photographic evidence.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Not Null)
- **`image_type`** (`VARCHAR(50)`, Not Null: `'original'` or `'after_cleaning'`)
- **`file_path`** (`TEXT`, Not Null, relative static route e.g. `/storage/complaint_images/original/uuid.jpg`)
- **`file_name`** (`VARCHAR(255)`, Not Null, original client upload filename)
- **`uploaded_by`** (`GUID`, Foreign Key `users.id`, Not Null)
- **`created_at`** (`DATETIME`, default: `utcnow`)

### 4.4. `ai_analysis`
Captures raw and structured computer vision inferences for citizen submissions.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Unique, Not Null)
- **`model_mode`** (`VARCHAR(50)`, Not Null: `'real'` or `'demo'`)
- **`garbage_detected`** (`BOOLEAN`, default: `False`)
- **`waste_classes`** (`JSON`, e.g. `["Plastic", "Paper", "Organic"]`)
- **`confidence_score`** (`FLOAT`, range `0.0 - 1.0`)
- **`severity_estimate`** (`VARCHAR(50)`, `'low'`, `'medium'`, `'high'`, `'critical'`)
- **`bounding_boxes`** (`JSON`, normalized `[[x1, y1, x2, y2], ...]`)
- **`coverage_percentage`** (`FLOAT`, ratio of pixel area covered by waste)
- **`validation_status`** (`VARCHAR(50)`, `'valid'`, `'invalid'`, `'review'`)
- **`ai_message`** (`TEXT`, human-readable explanation of inference)
- **`created_at`** (`DATETIME`, default: `utcnow`)

### 4.5. `duplicate_matches`
Tracks multi-criteria proximity matches between unresolved complaints.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Not Null)
- **`matched_complaint_id`** (`GUID`, Foreign Key `complaints.id`, Not Null)
- **`similarity_score`** (`FLOAT`, cosine similarity between image embeddings)
- **`distance_meters`** (`FLOAT`, Haversine distance in meters)
- **`time_diff_hours`** (`FLOAT`, absolute delta between submission timestamps)
- **`duplicate_probability`** (`FLOAT`, fused multi-signal probability score `0.0 - 1.0`)
- **`flagged_at`** (`DATETIME`, default: `utcnow`)

### 4.6. `incidents` & `incident_reports`
Groups localized duplicate reports into a unified municipal incident.
- **`incidents`**: `id`, `incident_code` (Unique), `primary_complaint_id` (FK `complaints.id`), `complaint_count` (int), `area_name`, `latitude`, `longitude`, `status`, `created_at`, `updated_at`.
- **`incident_reports`**: `id`, `incident_id` (FK `incidents.id`), `complaint_id` (FK `complaints.id`), `created_at`.

### 4.7. `assignments`
Maintains dispatch allocation between municipal sanitation staff and complaints.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Unique, Not Null)
- **`worker_id`** (`GUID`, Foreign Key `users.id`, Not Null)
- **`assigned_by`** (`GUID`, Foreign Key `users.id`, Not Null)
- **`status`** (`VARCHAR(50)`, default: `'assigned'`)
- **`notes`** (`TEXT`, Nullable dispatch notes)
- **`assigned_at`** (`DATETIME`, default: `utcnow`)
- **`accepted_at`** (`DATETIME`, Nullable)
- **`started_at`** (`DATETIME`, Nullable)
- **`completed_at`** (`DATETIME`, Nullable)

### 4.8. `verifications`
Persists closed-loop automated and administrative verification audits.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Not Null)
- **`before_image_id`** (`GUID`, Foreign Key `complaint_images.id`, Nullable)
- **`after_image_id`** (`GUID`, Foreign Key `complaint_images.id`, Nullable)
- **`before_garbage_area`** (`FLOAT`, coverage percentage prior to cleaning)
- **`after_garbage_area`** (`FLOAT`, residual coverage percentage)
- **`improvement_score`** (`FLOAT`, cleanliness gain percentage `0.0 - 100.0%`)
- **`verification_status`** (`VARCHAR(50)`, `'passed'`, `'failed'`, `'manual_review'`)
- **`ai_recommendation`** (`TEXT`, automated recommendation)
- **`admin_decision`** (`VARCHAR(50)`, Nullable: `'approved'`, `'rejected'`)
- **`admin_notes`** (`TEXT`, Nullable administrative audit observations)
- **`verified_at`** (`DATETIME`, default: `utcnow`)
- **`admin_approved_at`** (`DATETIME`, Nullable)

### 4.9. `sla_records`
Enforces time-to-resolution deadlines and tracks SLA compliance.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Unique, Not Null)
- **`priority`** (`VARCHAR(50)`, e.g. `'critical'`, `'high'`, `'medium'`, `'low'`)
- **`deadline_hours`** (`INTEGER`, e.g. 12, 24, 48, 72 hours)
- **`assigned_at`** (`DATETIME`, start of SLA clock)
- **`deadline_at`** (`DATETIME`, calculated deadline timestamp)
- **`resolved_at`** (`DATETIME`, Nullable completion timestamp)
- **`is_overdue`** (`BOOLEAN`, default: `False`)
- **`escalated_at`** (`DATETIME`, Nullable escalation timestamp)

### 4.10. `hotspots`
Persistent records of chronic dumping zones detected via DBSCAN clustering.
- **`id`** (`GUID`, Primary Key)
- **`hotspot_code`** (`VARCHAR(50)`, Unique, e.g. `HS-001`)
- **`area_name`** (`VARCHAR(255)`)
- **`center_latitude`** (`FLOAT`), **`center_longitude`** (`FLOAT`)
- **`radius_meters`** (`FLOAT`, cluster buffer radius)
- **`complaint_count`** (`INTEGER`, total incidents in cluster)
- **`recurrence_frequency`** (`FLOAT`, complaints per week)
- **`avg_severity`** (`FLOAT`, weighted cluster severity)
- **`risk_score`** (`FLOAT`, composite risk index `0.0 - 10.0`)
- **`waste_categories`** (`JSON`, breakdown of waste streams)
- **`last_reported_at`** (`DATETIME`), **`detected_at`** (`DATETIME`)
- **`is_active`** (`BOOLEAN`, default: `True`)

### 4.11. `forecasts`
Machine learning time-series predictions generated by XGBoost.
- **`id`** (`GUID`, Primary Key)
- **`area_name`** (`VARCHAR(255)`)
- **`forecast_date`** (`DATE`, target prediction date)
- **`predicted_complaints`** (`INTEGER`, forecasted volume)
- **`actual_complaints`** (`INTEGER`, ground truth filled post-hoc)
- **`confidence_interval_low`** (`FLOAT`, 10th percentile bound)
- **`confidence_interval_high`** (`FLOAT`, 90th percentile bound)
- **`model_version`** (`VARCHAR(50)`, e.g. `XGBoost-v1.0`)
- **`created_at`** (`DATETIME`, default: `utcnow`)

### 4.12. `routes` & `route_stops`
Optimized Vehicle Routing Problem (VRP) paths generated by Google OR-Tools.
- **`routes`**: `id`, `worker_id` (FK `users.id`), `created_by` (FK `users.id`), `total_distance_km` (float), `estimated_minutes` (int), `num_stops` (int), `efficiency_score` (float), `status`, `route_data` (JSON), `created_at`.
- **`route_stops`**: `id`, `route_id` (FK `routes.id`), `complaint_id` (FK `complaints.id`), `stop_order` (int), `latitude` (float), `longitude` (float), `estimated_arrival` (datetime), `status` (`'pending'`, `'completed'`).

### 4.13. `worker_metrics`
Dynamic performance counters and quality metrics for sanitation workers.
- **`id`** (`GUID`, Primary Key)
- **`worker_id`** (`GUID`, Foreign Key `users.id`, Unique, Not Null)
- **`total_assigned`** (`INTEGER`, default: 0)
- **`total_completed`** (`INTEGER`, default: 0)
- **`total_overdue`** (`INTEGER`, default: 0)
- **`avg_resolution_hours`** (`FLOAT`, default: 0.0)
- **`recleaning_rate`** (`FLOAT`, percentage of jobs returned for re-cleaning)
- **`verification_success_rate`** (`FLOAT`, percentage of first-pass verification approvals)
- **`last_updated`** (`DATETIME`, default: `utcnow`)

### 4.14. `anomaly_alerts`
Statistical surge alerts generated when area complaint volume exceeds baseline.
- **`id`** (`GUID`, Primary Key)
- **`area_name`** (`VARCHAR(255)`)
- **`alert_type`** (`VARCHAR(100)`, e.g. `'SPIKE'`)
- **`historical_avg`** (`FLOAT`, baseline complaints per day)
- **`current_count`** (`INTEGER`, observed volume in evaluation window)
- **`anomaly_score`** (`FLOAT`, normalized statistical z-score)
- **`alert_message`** (`TEXT`, detailed alert narrative)
- **`recommended_action`** (`TEXT`, operational mitigation guidelines)
- **`is_acknowledged`** (`BOOLEAN`, default: `False`)
- **`created_at`** (`DATETIME`, default: `utcnow`)

### 4.15. `notifications` & `complaint_history`
Auditability and asynchronous event delivery.
- **`notifications`**: `id`, `user_id` (FK `users.id`), `title`, `message`, `notification_type`, `complaint_id` (FK `complaints.id`), `is_read`, `created_at`.
- **`complaint_history`**: `id`, `complaint_id` (FK `complaints.id`), `changed_by` (FK `users.id`), `old_status`, `new_status`, `notes`, `changed_at`.

### 4.16. `feedback`
Citizen quality ratings and formal reopening requests.
- **`id`** (`GUID`, Primary Key)
- **`complaint_id`** (`GUID`, Foreign Key `complaints.id`, Not Null)
- **`citizen_id`** (`GUID`, Foreign Key `users.id`, Not Null)
- **`rating`** (`INTEGER`, 1 to 5 scale)
- **`message`** (`TEXT`, feedback narrative)
- **`cleanliness_confirmed`** (`BOOLEAN`, citizen acknowledgement of resolution)
- **`reopen_requested`** (`BOOLEAN`, trigger for dispute escalation)
- **`new_evidence_path`** (`TEXT`, optional photographic proof of residual waste)
- **`created_at`** (`DATETIME`, default: `utcnow`)

### 4.17. `chatbot_conversations` & `chatbot_messages`
Conversational audit logs for the civic AI assistant.
- **`chatbot_conversations`**: `id`, `user_id` (FK `users.id`), `started_at`, `last_message_at`.
- **`chatbot_messages`**: `id`, `conversation_id` (FK `chatbot_conversations.id`), `role` (`'user'`, `'assistant'`), `content` (text), `intent` (e.g. `'status_check'`, `'reporting_guide'`), `created_at`.

---

## 5. Indexes, Constraints and Performance Tuning

1. **Composite Geographic Index:**  
   `CREATE INDEX ix_complaints_location ON complaints (latitude, longitude);`  
   Accelerates bounding box queries, radius filters, and DBSCAN clustering ingestion.
2. **State & Ownership Lookup Indexes:**  
   `CREATE INDEX ix_complaints_status ON complaints (status);`  
   `CREATE INDEX ix_complaints_citizen_id ON complaints (citizen_id);`  
   `CREATE INDEX ix_complaints_created_at ON complaints (created_at DESC);`  
   Powers paginated citizen history and administrative triage queries with minimal disk I/O.
3. **SQLite WAL Pragma Ingestion:**  
   Enforced at engine connection level (`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA foreign_keys=ON;`) ensuring concurrent non-blocking reads during background AI analysis writes.
