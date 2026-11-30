# CIVIX AI — User Guide

> **Smart Municipal Waste Management Platform**
> Version 1.0 · B.Tech IoT SBMP Capstone Project

---

## Table of Contents

1. [Getting Started](#1-getting-started)
   - [System Requirements](#11-system-requirements)
   - [Accessing the Application](#12-accessing-the-application)
   - [Demo Credentials](#13-demo-credentials)
2. [Citizen Portal](#2-citizen-portal)
   - [Registration & Login](#21-registration--login)
   - [Dashboard Overview](#22-dashboard-overview)
   - [Submitting a Complaint](#23-submitting-a-complaint)
   - [Tracking Complaints](#24-tracking-complaints)
   - [Feedback & Reopening](#25-feedback--reopening)
   - [AI Chatbot](#26-ai-chatbot)
3. [Municipal Admin Portal](#3-municipal-admin-portal)
   - [Dashboard Overview](#31-dashboard-overview)
   - [Complaint Management](#32-complaint-management)
   - [Worker Management](#33-worker-management)
   - [Cleanup Verification Review](#34-cleanup-verification-review)
   - [GIS Map & Hotspot Analysis](#35-gis-map--hotspot-analysis)
   - [Analytics & Forecasting](#36-analytics--forecasting)
   - [Route Optimization](#37-route-optimization)
   - [Anomaly Alerts](#38-anomaly-alerts)
4. [Municipal Worker Portal](#4-municipal-worker-portal)
   - [Task Dashboard](#41-task-dashboard)
   - [Working a Task](#42-working-a-task)
   - [Performance Dashboard](#43-performance-dashboard)
5. [Notification System](#5-notification-system)
6. [Frequently Asked Questions](#6-frequently-asked-questions)
7. [Troubleshooting](#7-troubleshooting)

---

## 1. Getting Started

### 1.1 System Requirements

| Requirement | Minimum |
|---|---|
| **Browser** | Chrome 90+, Firefox 88+, Edge 90+, Safari 14+ |
| **Screen Resolution** | 1280 × 720 (responsive down to 360 px mobile) |
| **Network** | Stable internet connection (WebSocket support required for real-time notifications) |
| **Location Services** | Recommended — used for automatic complaint geolocation |
| **Camera / File Upload** | Required for attaching garbage photographs |

### 1.2 Accessing the Application

Once the CIVIX AI platform is running locally, access the two services at:

| Service | URL |
|---|---|
| **Frontend (React)** | [http://localhost:5173](http://localhost:5173) |
| **Backend API (FastAPI)** | [http://localhost:8000](http://localhost:8000) |
| **API Documentation** | [http://localhost:8000/docs](http://localhost:8000/docs) |

Open **http://localhost:5173** in your browser to reach the login page.

### 1.3 Demo Credentials

The login page features **1-click demo login buttons** for instant access to each portal without manual credential entry. Alternatively, use the credentials below:

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@civix.demo` | `Admin@123` |
| **Citizen** | `citizen1@civix.demo` | `Citizen@123` |
| **Worker** | `worker1@civix.demo` | `Worker@123` |

> [!TIP]
> Use the 1-click demo buttons on the login page for the fastest way to explore each portal. They automatically fill credentials and log you in.

---

## 2. Citizen Portal

The Citizen Portal empowers residents to report waste-related complaints, track their resolution in real time, and interact with an AI-powered chatbot for guidance.

```mermaid
flowchart LR
    A["🏠 Register / Login"] --> B["📊 Dashboard"]
    B --> C["📝 Submit Complaint"]
    B --> D["📋 My Complaints"]
    B --> E["🤖 AI Chatbot"]
    C --> F["🔍 AI Pre-Validation"]
    F --> G["✅ Complaint Created"]
    G --> D
    D --> H["📄 Complaint Detail"]
    H --> I["⭐ Feedback & Reopening"]
```

### 2.1 Registration & Login

#### New User Registration

1. Navigate to `/register` in your browser.
2. Fill in the required fields:
   - **Email Address** — must be unique and valid.
   - **Full Name** — your display name throughout the platform.
   - **Password** — minimum 8 characters; use a strong combination.
3. The **role** field defaults to `citizen` automatically.
4. Click **Register**.
5. Upon successful registration, a **JWT authentication token** is issued automatically and you are redirected to the Citizen Dashboard.

#### Returning User Login

1. Navigate to the login page (`/login`).
2. Enter your registered email and password.
3. Click **Login** to receive your JWT token and access the dashboard.

> [!NOTE]
> JWT tokens are stored in memory and sent with every API request. Sessions persist until you log out or the token expires.

### 2.2 Dashboard Overview

Upon login, the Citizen Dashboard provides an at-a-glance summary of your activity:

| Element | Description |
|---|---|
| **Personal Complaint Statistics** | Cards showing total complaints filed, pending, in-progress, and resolved counts |
| **Quick Action: New Complaint** | Opens the complaint submission form |
| **Quick Action: My Complaints** | Navigates to your full complaint history |
| **Notification Bell** | Displays the count of unread notifications; click to view details |

### 2.3 Submitting a Complaint

Filing a new complaint is a guided, step-by-step process enhanced by real-time AI validation.

#### Step-by-Step Procedure

1. **Open the Form** — Click **"New Complaint"** from the dashboard.

2. **Enter Details:**
   - **Title** — A short, descriptive summary (e.g., *"Overflowing dumpster near Park Road"*).
   - **Description** — A detailed account of the waste issue, including landmarks or relevant context.

3. **Select Waste Category** — Choose the most appropriate category:

   | Category | Examples |
   |---|---|
   | `household` | Kitchen waste, domestic trash bags |
   | `commercial` | Restaurant waste, shop packaging |
   | `construction` | Rubble, cement bags, broken tiles |
   | `hazardous` | Chemicals, batteries, paint cans |
   | `electronic` | Old monitors, circuit boards, cables |
   | `organic` | Garden waste, food scraps, leaves |
   | `recyclable` | Plastic bottles, cardboard, glass |
   | `mixed` | Combination of multiple waste types |

4. **Set Location** using the interactive Leaflet map:
   - **Option A:** Click **"Use My Location"** to auto-detect your GPS coordinates via the browser.
   - **Option B:** Click directly on the map to manually place a pin at the waste site.
   - The selected latitude/longitude coordinates are displayed beneath the map.

5. **Upload Photograph:**
   - Click the upload area or drag-and-drop an image.
   - **Accepted formats:** JPG, PNG, WEBP.
   - **Maximum file size:** 10 MB.
   - A preview of the uploaded image is displayed for confirmation before submission.

6. **Review AI Pre-Validation** — Once the image is uploaded, the AI engine analyzes it in real time and displays:

   | AI Field | Description |
   |---|---|
   | **Garbage Detected** | `Yes` / `No` — whether the AI identifies waste in the image |
   | **Waste Classes Identified** | List of detected waste types (e.g., plastic bags, bottles) |
   | **Confidence Score** | Percentage indicating the AI's certainty (0–100%) |
   | **Severity Estimate** | Predicted severity level: `low`, `medium`, `high`, or `critical` |

7. **Submit** — Click the submit button. Upon success, you receive a unique **Complaint ID** in the format:

   ```
   CVX-2026-XXXXX
   ```

> [!IMPORTANT]
> The AI pre-validation is advisory. Even if the AI confidence is low, an admin will manually review uncertain complaints. Always provide clear, well-lit photographs for the best results.

### 2.4 Tracking Complaints

#### My Complaints List

Navigate to the **"My Complaints"** page to view all complaints you have submitted. The list supports:

- **Status Filtering** — Filter complaints by their current status (e.g., pending, assigned, in_progress, resolved, rejected).
- **Chronological Ordering** — Most recent complaints appear first by default.

#### Complaint Detail View

Click any complaint row to open its full detail page, which includes:

| Section | Content |
|---|---|
| **Status Timeline** | A visual progression bar showing the complaint lifecycle from submission → assignment → cleaning → verification → resolution |
| **AI Analysis Results** | The garbage detection output, waste classes, confidence, and severity from initial analysis |
| **Before / After Comparison** | Side-by-side photo comparison when a worker has submitted cleanup evidence |
| **Worker Assignment Info** | Name and details of the assigned municipal worker |
| **Verification Results** | AI verification outcome (PASSED / FAILED / MANUAL REVIEW) after cleanup evidence submission |

### 2.5 Feedback & Reopening

Once a complaint reaches **Resolved** status, the citizen is invited to provide closure feedback:

1. **Rate Cleanup Quality** — Select a rating from **1 to 5 stars**:
   - ⭐ — Poor / Incomplete
   - ⭐⭐ — Below Average
   - ⭐⭐⭐ — Satisfactory
   - ⭐⭐⭐⭐ — Good
   - ⭐⭐⭐⭐⭐ — Excellent

2. **Confirm Cleanliness** — Indicate whether the area is now clean.

3. **Request Reopening** — If the issue persists, select the reopen option. The complaint is sent back into the queue for re-assignment.

4. **Additional Comments** — Provide any supplementary notes for the municipal team.

### 2.6 AI Chatbot

The AI-powered chatbot is accessible via the **chat icon** (💬) in the application interface.

#### What You Can Ask

| Topic | Example Queries |
|---|---|
| **Complaint Status** | *"What is the status of my complaint CVX-2026-00042?"* |
| **Reporting Guide** | *"How do I file a new complaint?"* |
| **Waste Categories** | *"What category should I use for old electronics?"* |
| **Reopening Process** | *"How do I reopen a resolved complaint?"* |
| **General Help** | *"What does severity 'critical' mean?"* |

> [!NOTE]
> The chatbot securely queries only **your own** complaints. It cannot access other citizens' data. All interactions are authenticated using your JWT session.

---

## 3. Municipal Admin Portal

The Admin Portal provides comprehensive oversight of all municipal waste complaints, worker management, AI-driven analytics, route optimization, and geospatial intelligence.

```mermaid
flowchart TD
    A["🔐 Admin Login"] --> B["📊 Dashboard"]
    B --> C["📋 Complaint Management"]
    B --> D["👷 Worker Management"]
    B --> E["🗺️ GIS Map & Hotspots"]
    B --> F["📈 Analytics & Forecasting"]
    B --> G["🚛 Route Optimization"]
    B --> H["⚠️ Anomaly Alerts"]
    C --> I["🔍 Review AI Analysis"]
    C --> J["✅ Approve / ❌ Reject"]
    D --> K["📊 Worker Metrics"]
    D --> L["🤖 AI Worker Recommendation"]
    E --> M["🔴 Hotspot Clusters"]
    E --> N["🌡️ Heatmap Layer"]
    F --> O["📉 Trend Charts"]
    F --> P["🔮 7-Day Forecast"]
```

### 3.1 Dashboard Overview

The Admin Dashboard is the central command center, offering real-time situational awareness.

#### KPI Cards

Eight key performance indicators are displayed as summary cards at the top of the dashboard:

| KPI Card | Description |
|---|---|
| **Total Complaints** | Cumulative count of all complaints system-wide |
| **Registered Citizens** | Number of registered citizen accounts |
| **Pending** | Complaints awaiting review or assignment |
| **Resolved** | Successfully closed complaints |
| **Rejected** | Complaints rejected after review (e.g., invalid images, duplicates) |
| **Active Workers** | Number of workers currently online or with assigned tasks |
| **Overdue** | Complaints that have exceeded their expected resolution time |
| **Verification Pending** | Cleanup evidence awaiting admin review |

#### Interactive Map

An embedded **Leaflet** map displays all complaints as color-coded markers:

| Marker Color | Status Meaning |
|---|---|
| 🔴 **Red** | Awaiting cleanup — complaint is pending or assigned but work has not started |
| 🟠 **Orange** | In progress or verification pending — worker is actively cleaning or evidence is under review |
| 🟢 **Green** | Resolved and admin-approved — cleanup verified and complaint closed |
| ⚫ **Gray** | Rejected or inactive — complaint was deemed invalid or cancelled |

Click any marker to view a summary popup with the complaint ID, title, category, and status.

#### Trend Charts

Built with **Recharts**, the dashboard includes:

- **Daily Complaint Volume** — A line/bar chart showing the number of new complaints per day over the selected period.
- **Category Distribution** — A pie chart breaking down complaints by waste category.
- **Severity Distribution** — A pie chart showing the proportion of low, medium, high, and critical complaints.

### 3.2 Complaint Management

#### Browsing & Filtering

The complaint management page lists all complaints across the municipality with powerful filtering options:

| Filter | Options |
|---|---|
| **Status** | `pending`, `assigned`, `in_progress`, `verification_pending`, `resolved`, `rejected` |
| **Category** | All eight waste categories |
| **Severity** | `low`, `medium`, `high`, `critical` |

#### AI Analysis Review

For each complaint, admins can view the complete AI analysis output:

- **Confidence Score** — How certain the AI is that garbage is present.
- **Detected Classes** — Specific waste types identified in the image.
- **Coverage Estimate** — Approximate area affected.
- **Duplicate Matches** — If the AI has flagged the complaint as a potential duplicate of an existing one, the matched complaint IDs are displayed.

#### Approve / Reject Decisions

For complaints where the AI confidence falls below the auto-approval threshold, admins must make a manual decision:

- **Approve** → Complaint enters the assignment queue for worker dispatch.
- **Reject** → Complaint is closed with a rejection reason; the citizen is notified.

### 3.3 Worker Management

#### Worker Overview

A tabular view of all active municipal workers with live performance metrics:

| Metric | Description |
|---|---|
| **Active Tasks** | Number of currently assigned open tasks |
| **Completed Tasks** | Lifetime count of successfully completed cleanups |
| **Avg. Resolution Time** | Mean time (in hours) from task assignment to evidence submission |
| **Verification Success Rate** | Percentage of submitted evidence that passed AI verification on the first attempt |

#### AI-Powered Worker Recommendation

When assigning a worker to a complaint:

1. Click **"Recommend Workers"** on the complaint detail page.
2. The AI engine generates a **scored ranking** of available workers based on:

   | Factor | Weight Consideration |
   |---|---|
   | **Proximity** | Geographic distance from the worker's current location to the complaint site |
   | **Capacity** | Number of currently active tasks (lower is better) |
   | **Pass Rate** | Historical verification success rate (higher is better) |

3. Select the recommended worker (or manually choose a different one).
4. Click **Assign** to dispatch the task.

### 3.4 Cleanup Verification Review

After a worker submits cleanup evidence, the admin reviews the AI-assisted verification results.

```mermaid
flowchart LR
    A["Worker Submits Evidence"] --> B["AI Compares Before/After"]
    B --> C{"AI Verdict"}
    C -->|"PASSED"| D["✅ Admin Approves → Resolved"]
    C -->|"FAILED"| E["❌ Admin Returns to Worker"]
    C -->|"MANUAL REVIEW"| F["👁️ Admin Decides"]
    F -->|"Approve"| D
    F -->|"Reject"| E
    D --> G["🟢 Complaint turns GREEN on map"]
    E --> H["🔄 Worker re-cleans"]
```

#### Review Workflow

1. Navigate to complaints with status **"Verification Pending"**.
2. View the **before/after photograph** comparison side by side.
3. Review the AI verification metrics:
   - **Improvement Score** — Quantitative measure of how much cleaner the area is.
   - **Before Coverage** — AI-estimated garbage coverage in the original image.
   - **After Coverage** — AI-estimated garbage coverage in the evidence image.
4. Take action:
   - **Approve Resolution** → Complaint status changes to `resolved`; marker turns 🟢 green on the map; citizen is notified.
   - **Reject** → Task is returned to the worker with instructions to re-clean; worker is notified.
   - **Reopen** → Complaint is sent back into the full assignment workflow.

### 3.5 GIS Map & Hotspot Analysis

The dedicated GIS Map page provides a full-screen geospatial view of the municipality's waste landscape.

#### Map Features

| Feature | Description |
|---|---|
| **All Complaint Markers** | Color-coded pins for every complaint (same color scheme as the dashboard map) |
| **Detail Popups** | Click any marker to see complaint ID, title, status, severity, and a quick-action link |
| **DBSCAN Hotspot Clusters** | Circular overlays identifying **chronic dumping zones** detected by the DBSCAN spatial clustering algorithm |
| **Heatmap Layer** | A toggleable heatmap layer showing **pollution density** gradients across the city |

> [!TIP]
> Use the hotspot clusters to identify areas that need permanent infrastructure solutions (e.g., additional bins, CCTV surveillance, or scheduled pickups) rather than reactive cleanup.

### 3.6 Analytics & Forecasting

#### Overview Analytics

Configurable reporting over a selectable time period:

- **Complaints by Status** — Stacked bar or grouped chart.
- **Complaints by Category** — Distribution across all eight waste categories.
- **Complaints by Severity** — Breakdown of low/medium/high/critical.
- **Daily Trend Line Chart** — Time-series visualization of daily complaint volume.

#### 7-Day Forward Forecast

A predictive chart powered by the platform's forecasting engine:

- **Forecast Line** — Predicted daily complaint count for the next 7 days.
- **Confidence Interval Bands** — Shaded upper/lower bounds showing the range of uncertainty.
- Use this forecast for **proactive resource planning** — pre-position workers in areas expecting high volume.

#### Anomaly Alerts

A dedicated sub-page highlighting statistically significant spikes:

| Field | Description |
|---|---|
| **Area / Zone** | The geographic region where the spike was detected |
| **Historical Average** | The baseline average complaint count for that area |
| **Current Count** | The observed count triggering the alert |
| **Z-Score** | Standard deviations above the mean; higher = more anomalous |
| **Alert Type** | `SPIKE` — sudden increase above threshold |

### 3.7 Route Optimization

Optimize the sequence of stops for a worker visiting multiple complaint locations.

#### Workflow

1. **Select a Worker** from the dropdown.
2. **Choose Complaint Locations** — Select multiple complaints to include in the route.
3. Click **"Generate Optimized Route"**.
4. The system uses **Google OR-Tools VRP (Vehicle Routing Problem)** solver to compute the optimal sequence.

#### Route Output

| Output | Description |
|---|---|
| **Numbered Stop Sequence** | Markers on the map labeled 1, 2, 3… in optimized visit order |
| **Route Polyline** | The recommended path drawn on the Leaflet map |
| **Total Distance** | Sum of inter-stop distances in kilometers |
| **Estimated Time** | Projected travel + cleanup time |
| **Efficiency Score** | Percentage improvement over the naive (unoptimized) route |

### 3.8 Anomaly Alerts

The Anomaly Alerts page provides a centralized view of all active and historical spike warnings.

#### Alert Lifecycle

1. **Detection** — The system's statistical engine flags an area when the current complaint count exceeds the historical baseline by a significant z-score.
2. **Display** — The alert appears on the Anomaly Alerts page with all relevant metrics.
3. **Acknowledgment** — After the admin has reviewed and dispatched resources, click **"Acknowledge"** to mark the alert as handled.

> [!WARNING]
> Unacknowledged anomaly alerts indicate areas of the municipality that may be experiencing emerging waste crises. Review and respond to these promptly to prevent escalation.

---

## 4. Municipal Worker Portal

The Worker Portal provides a streamlined interface focused on task execution, evidence submission, and personal performance tracking.

```mermaid
flowchart LR
    A["🔐 Worker Login"] --> B["📋 Task Dashboard"]
    B --> C["📄 View Task Details"]
    C --> D["▶️ Start Task"]
    D --> E["🧹 Clean the Site"]
    E --> F["📷 Upload After Photo"]
    F --> G["🤖 AI Verification"]
    G -->|"PASSED"| H["✅ Awaiting Admin Approval"]
    G -->|"FAILED"| I["🔄 Re-clean Required"]
    G -->|"MANUAL REVIEW"| J["👁️ Admin Reviews"]
```

### 4.1 Task Dashboard

Upon login, the worker sees all tasks assigned to them by the municipal admin.

#### Task Card Information

Each task card displays:

| Field | Description |
|---|---|
| **Complaint ID** | Unique identifier (e.g., `CVX-2026-00042`) |
| **Title** | Short description of the waste issue |
| **Description** | Detailed account provided by the citizen |
| **Waste Category** | Type of waste (household, hazardous, etc.) |
| **Severity** | AI-assessed severity level |
| **Original Photograph** | The citizen's uploaded image of the garbage |
| **Location Map** | Mini-map showing the exact complaint coordinates |

### 4.2 Working a Task

#### Complete Task Workflow

1. **Review the Assignment** — Open the task to see the full complaint details, including the original garbage photograph and the precise location on the embedded map.

2. **Start the Task** — Click **"Start Task"** to change the complaint status to `in_progress`. This action:
   - Notifies the citizen that cleanup has begun.
   - Starts the resolution timer.

3. **Navigate to the Location** — Use the map coordinates to reach the waste site. The map provides the latitude and longitude for use with external navigation apps.

4. **Perform the Cleanup** — Physically clean the area as thoroughly as possible.

5. **Upload After-Cleaning Photograph:**
   - Take a clear photograph of the cleaned area from a similar angle to the original.
   - Upload it through the evidence submission form.
   - **Accepted formats:** JPG, PNG, WEBP (max 10 MB).

6. **Add Cleanup Notes** — Describe the work performed (e.g., *"Removed 3 bags of household waste. Area swept clean."*).

7. **Submit Evidence** — Click submit. The AI engine automatically compares the before and after photographs.

8. **View AI Verification Result:**

   | Verdict | Meaning | Next Step |
   |---|---|---|
   | ✅ **PASSED** | AI confirms significant improvement; area appears clean | Awaiting admin final approval |
   | ❌ **FAILED** | AI detects residual waste still present | Re-clean the area and resubmit evidence |
   | 👁️ **MANUAL REVIEW** | Borderline case; AI is uncertain | Admin will make the final decision |

> [!IMPORTANT]
> For the best AI verification results, take the after photograph from the **same angle and distance** as the original citizen photograph. Ensure good lighting and that the entire affected area is visible in the frame.

### 4.3 Performance Dashboard

Workers can monitor their own performance metrics on the Performance Dashboard:

| Metric | Description |
|---|---|
| **Total Assigned Tasks** | Cumulative count of all tasks ever assigned |
| **Total Completed** | Number of tasks successfully resolved |
| **In Progress** | Currently active tasks |
| **Avg. Resolution Time** | Mean time in hours from `Start Task` to evidence submission |
| **Verification Success Rate** | Percentage of evidence submissions that received a `PASSED` verdict on the first attempt |
| **Re-cleaning Rate** | Percentage of tasks that required re-cleaning after an initial `FAILED` verdict |

> [!TIP]
> A high verification success rate and low re-cleaning rate are indicators of quality work. These metrics are visible to the municipal admin and factor into the AI's worker recommendation algorithm for future assignments.

---

## 5. Notification System

CIVIX AI features a **real-time notification system** powered by WebSocket connections, ensuring all stakeholders stay informed throughout the complaint lifecycle.

### Notification Interface

- **Bell Icon** — Located in the header bar across all portals. Displays the count of **unread notifications** as a badge.
- **Notification Panel** — Click the bell to open a dropdown listing all recent notifications.
- **Mark as Read** — Click individual notifications to mark them as read, or use **"Mark All as Read"** to clear the unread count.

### Notification Types by Role

```mermaid
sequenceDiagram
    participant C as 👤 Citizen
    participant S as 🖥️ System
    participant A as 🏛️ Admin
    participant W as 👷 Worker

    C->>S: Submits Complaint
    S->>C: complaint_submitted
    S->>A: complaint_received

    A->>S: Assigns Worker
    S->>W: task_assigned
    S->>C: worker_assigned

    W->>S: Starts Task
    S->>C: cleaning_started

    W->>S: Submits Evidence
    S->>A: evidence_submitted
    S->>A: verification_pending

    A->>S: Approves Resolution
    S->>C: complaint_resolved

    Note over A,S: Or rejects...
    A->>S: Rejects Resolution
    S->>C: complaint_rejected

    C->>S: Requests Reopen
    S->>A: reopen_requested
```

#### Full Notification Reference

| Notification Type | Recipient | Trigger |
|---|---|---|
| `complaint_submitted` | Citizen | Confirmation that the complaint was successfully filed |
| `complaint_received` | Admin | A new complaint has been submitted and requires attention |
| `task_assigned` | Worker | A new cleanup task has been assigned to the worker |
| `worker_assigned` | Citizen | A worker has been assigned to handle the citizen's complaint |
| `cleaning_started` | Citizen | The assigned worker has begun cleanup at the site |
| `verification_pending` | Admin | Worker evidence has been submitted and awaits admin review |
| `evidence_submitted` | Admin | Cleanup evidence photograph has been uploaded by the worker |
| `complaint_resolved` | Citizen | The complaint has been verified, approved, and closed |
| `complaint_rejected` | Citizen | The complaint has been rejected (with reason) |
| `reopen_requested` | Admin | A citizen has requested that a resolved complaint be reopened |

---

## 6. Frequently Asked Questions

### General

**Q: Can I use CIVIX AI on my mobile phone?**
A: Yes. The frontend is fully responsive and works on mobile browsers. There is no separate mobile app — simply open `http://localhost:5173` in your mobile browser when connected to the same network.

**Q: Is my data secure?**
A: All API requests are authenticated via JWT tokens. Citizens can only view their own complaints. Workers can only view their assigned tasks. Role-based access control (RBAC) is enforced on every endpoint.

### Citizen

**Q: What if the AI says "Garbage Not Detected" but there is clearly waste?**
A: Submit the complaint anyway. Low-confidence complaints are flagged for manual review by an admin, who can approve them based on the photograph and description.

**Q: Can I edit a complaint after submission?**
A: Complaints cannot be edited after submission. If you need to provide additional information, use the AI chatbot or wait for the resolution phase to add comments.

**Q: How do I know when my complaint is being worked on?**
A: You will receive real-time notifications at each stage — when a worker is assigned, when cleaning starts, and when the complaint is resolved.

### Admin

**Q: How does the AI recommend workers?**
A: The recommendation engine scores workers based on three factors: geographic proximity to the complaint, current task capacity (fewer active tasks = higher score), and historical verification pass rate.

**Q: What is a DBSCAN hotspot cluster?**
A: DBSCAN (Density-Based Spatial Clustering of Applications with Noise) identifies areas with a high density of waste complaints. These clusters appear as circles on the GIS map, highlighting chronic dumping zones that may need long-term infrastructure solutions.

### Worker

**Q: What happens if my evidence fails AI verification?**
A: You will be asked to return to the site, perform additional cleaning, and submit a new after-photograph. The task remains in your active queue until successfully verified.

**Q: Does my performance score affect task assignments?**
A: Yes. The AI worker recommendation algorithm considers your verification success rate when ranking candidates for new assignments. Consistently high-quality work leads to prioritized assignments.

---

## 7. Troubleshooting

| Issue | Possible Cause | Solution |
|---|---|---|
| Cannot log in | Incorrect credentials | Verify email and password; use demo login buttons for testing |
| Map not loading | Browser blocking location services | Enable location permissions in browser settings; map still works without GPS (manual pin placement) |
| Image upload fails | File too large or wrong format | Ensure image is JPG, PNG, or WEBP and under 10 MB |
| No notifications appearing | WebSocket connection failed | Refresh the page; check that the backend server is running on port 8000 |
| AI analysis not showing | Backend ML service unavailable | Verify the backend is running; check server logs at the terminal |
| "Use My Location" not working | HTTPS required for geolocation in some browsers | Use Chrome on localhost (which allows geolocation over HTTP) or manually place the pin on the map |

> [!NOTE]
> For persistent issues, check the browser developer console (`F12` → Console tab) for error messages, and verify that both the frontend (`localhost:5173`) and backend (`localhost:8000`) servers are running.

---

<div align="center">

**CIVIX AI** — Intelligent Waste Management for Smarter Cities

*B.Tech IoT SBMP Capstone Project*

</div>
