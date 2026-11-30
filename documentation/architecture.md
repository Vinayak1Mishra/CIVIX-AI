# CIVIX AI — System Architecture & Workflow Specifications

## 1. High-Level System Architecture

```mermaid
flowchart TD
    subgraph ClientLayer["Client Layer (React + Vite)"]
        CP["Citizen Portal\n(Report, Track, Feedback)"]
        AP["Admin Console\n(GIS Map, Dispatch, Approvals)"]
        WP["Worker Portal\n(Task Queue, Proof Upload)"]
    end

    subgraph APILayer["FastAPI Application Services"]
        AUTH["JWT / RBAC Middleware"]
        COMP["Complaint Service"]
        MAPS["GIS Map & Heatmap Service"]
        AI_SVC["AI Orchestration Service"]
        ROUTING["Routing & Assignment Engine"]
        NOTIF["Notification & WebSocket Engine"]
        ANALYTICS["SLA & Analytics Engine"]
    end

    subgraph AIEngine["AI & Machine Learning Engine"]
        YOLO["YOLOv8 Object Detection\n(Debris Detection & Area Bounding)"]
        CLASSIFIER["MobileNetV3 Classifier\n(Waste Categorization)"]
        VERIFY["Cleanup Verification Engine\n(Before vs After Improvement %)"]
        DBSCAN["DBSCAN Clustering\n(Recurring Hotspots)"]
        XGB["XGBoost Regressor\n(7-Day Ward-Wise Demand Forecast)"]
        ANOMALY["Z-Score Statistical Monitor\n(Surge Anomaly Detection)"]
        ORTOOLS["Google OR-Tools\n(Vehicle Routing Sequence)"]
    end

    subgraph DataLayer["Data & Persistence"]
        DB[("PostgreSQL / SQLite\n24 Relational Tables")]
        FS["File Storage\n(Before & After Proof Photos)"]
        MODELS["Trained Model Artifacts\n(.pt, .joblib)"]
    end

    ClientLayer <-->|REST API + WebSocket| APILayer
    APILayer <--> AIEngine
    APILayer <--> DataLayer
    AIEngine <--> DataLayer
```

---

## 2. Use-Case Diagram

```mermaid
flowchart LR
    subgraph CitizenUseCases["Citizen Actions"]
        C1["Submit Garbage Photo & Location"]
        C2["View AI Detection & CVX ID"]
        C3["Track Resolution Progress"]
        C4["Submit Cleanliness Feedback"]
        C5["Request Complaint Reopening"]
        C6["Interact with Civic Assistant Chatbot"]
    end

    subgraph AdminUseCases["Admin Actions"]
        A1["Inspect City GIS Map & Heatmaps"]
        A2["Review High-Urgency Complaints"]
        A3["Review Duplicate Incident Flags"]
        A4["Intelligent Worker Assignment"]
        A5["Approve/Reject Cleanup Verification"]
        A6["Generate 7-Day Forecast & Anomaly Alerts"]
        A7["Optimize Multi-Stop Worker Routes"]
    end

    subgraph WorkerUseCases["Worker Actions"]
        W1["View Allocated Tasks on Route"]
        W2["Navigate to GPS Coordinates"]
        W3["Mark Work as Started"]
        W4["Capture & Upload After-Cleaning Photo"]
        W5["Review Automated AI Improvement Score"]
    end

    Citizen --> CitizenUseCases
    Admin --> AdminUseCases
    Worker --> WorkerUseCases
```

---

## 3. Data-Flow Diagram (DFD Level 1)

```mermaid
flowchart TD
    Citizen["Citizen"] -->|1. Uploads Photo + Lat/Lon| Ingest["API Ingest Endpoint"]
    Ingest -->|2. Image Bytes| YoloMod["YOLOv8 Detection"]
    YoloMod -->|3. Debris Area & Class| SeverityEngine["Severity & Validation Gate"]
    SeverityEngine -->|4. Store Record| DB[("Database")]
    Ingest -->|5. Coordinates & Image| DupEngine["Duplicate Detection Engine"]
    DupEngine -->|6. Cosine Similarity & Haversine| Incidents["Incident Grouping"]
    
    DB -->|7. Query Unresolved Records| Admin["Admin Console"]
    Admin -->|8. Dispatch Request| AssignEngine["Worker Recommendation"]
    AssignEngine -->|9. Assign Worker| DB
    
    DB -->|10. Task Notification| Worker["Field Worker"]
    Worker -->|11. Submits After Photo| VerifyEngine["Cleanup Verification"]
    VerifyEngine -->|12. Compute Improvement %| DB
    
    DB -->|13. Verification Review| Admin
    Admin -->|14. Approve Resolution| DB
    DB -->|15. Update Status to Resolved\n(Map Turns Green)| Map["GIS Live Map"]
    DB -->|16. Resolution Alert| Citizen
```

---

## 4. Complaint Lifecycle State Transition Diagram

```mermaid
stateDiagram-v2
    [*] --> Registered: Citizen submits photo & GPS
    Registered --> Rejected: AI detects no garbage / Invalid photo
    Registered --> PendingReview: Low confidence (<40%) or flagged duplicate
    Registered --> Assigned: Validated & worker allocated
    PendingReview --> Assigned: Admin approves & assigns
    PendingReview --> Rejected: Admin rejects
    Assigned --> InProgress: Worker starts task
    InProgress --> VerificationPending: Worker uploads after-cleaning proof
    VerificationPending --> Resolved: AI Improvement >= 70% & Admin approves (Marker -> GREEN)
    VerificationPending --> InProgress: AI Improvement < 35% (Returned for re-cleaning)
    Resolved --> Reopened: Citizen submits feedback indicating remaining debris
    Reopened --> Assigned: Admin re-allocates task
    Resolved --> [*]
```

---

## 5. Activity Diagram: Closed-Loop Verification

```mermaid
flowchart TD
    Start(["Start Cleanup Verification"]) --> LoadOrig["Load Original Citizen Image & YOLO Detection"]
    LoadOrig --> LoadProof["Load Worker After-Cleaning Image"]
    LoadProof --> RunYolo["Execute YOLOv8 Detection on After Image"]
    RunYolo --> CompCov["Compute Residual Garbage Area Coverage"]
    CompCov --> CalcImp["Calculate Improvement Score:\n((Before Area - After Area) / Before Area) * 100"]
    
    CalcImp --> CheckPassed{"Improvement >= 70%\n& Residual Area <= 15%?"}
    CheckPassed -- Yes --> PassedState["Set Status: PASSED\nRecommend Admin Sign-Off"]
    CheckPassed -- No --> CheckFailed{"Improvement < 35%\nor Residual Area > 35%?"}
    
    CheckFailed -- Yes --> FailedState["Set Status: FAILED\nReturn to Worker Queue for Re-cleaning"]
    CheckFailed -- No --> ReviewState["Set Status: MANUAL REVIEW\nFlag for Visual Admin Inspection"]
    
    PassedState --> AdminDecide{"Admin Approves?"}
    ReviewState --> AdminDecide
    AdminDecide -- Yes --> Resolve["Mark Complaint: RESOLVED\nMap Marker Turns GREEN\nCitizen Notified"]
    AdminDecide -- No --> ReClean["Return Task for Re-cleaning"]
    Resolve --> End(["End"])
    FailedState --> End
    ReClean --> End
```
