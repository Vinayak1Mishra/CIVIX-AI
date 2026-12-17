import uuid
from datetime import datetime, date
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr, Field, field_validator


# ─────────────────────── AUTH ───────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    role: str = Field(default="citizen")
    staff_code: Optional[str] = None

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        if v not in ("citizen", "admin", "worker"):
            raise ValueError("Role must be citizen, admin, or worker")
        return v


    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v):
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Please enter your full name")
        return v


class StaffCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    role: str = Field(default="worker", pattern="^(worker|admin)$")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ─────────────────────── COMPLAINT IMAGES & AI ANALYSIS ───────────────────────

class ComplaintImageResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    image_type: str
    file_path: str
    file_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AIAnalysisResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    model_mode: str
    garbage_detected: bool
    waste_classes: Optional[Any]
    confidence_score: Optional[float]
    severity_estimate: Optional[str]
    bounding_boxes: Optional[Any]
    coverage_percentage: Optional[float]
    validation_status: str
    ai_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── COMPLAINTS ───────────────────────

class ComplaintCreate(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    description: str = Field(min_length=10)
    waste_category: str
    latitude: float
    longitude: float
    address: Optional[str] = None

    @field_validator("waste_category")
    @classmethod
    def validate_category(cls, v):
        valid = {"household", "commercial", "construction", "hazardous", "electronic", "organic", "recyclable", "mixed"}
        if v not in valid:
            raise ValueError(f"waste_category must be one of {valid}")
        return v


class ComplaintResponse(BaseModel):
    id: uuid.UUID
    complaint_id: str
    citizen_id: uuid.UUID
    title: str
    description: str
    waste_category: str
    status: str
    severity: str
    latitude: float
    longitude: float
    address: Optional[str]
    created_at: datetime
    updated_at: datetime
    citizen: Optional[UserResponse] = None
    images: List[ComplaintImageResponse] = []
    ai_analysis: Optional[AIAnalysisResponse] = None

    model_config = {"from_attributes": True}


class HistoryItem(BaseModel):
    old_status: Optional[str]
    new_status: Optional[str]
    notes: Optional[str]
    changed_at: datetime
    by: str


class SLAInfo(BaseModel):
    priority: Optional[str]
    deadline_hours: Optional[int]
    deadline_at: Optional[datetime]
    resolved_at: Optional[datetime]
    is_overdue: bool


class FeedbackInfo(BaseModel):
    rating: int
    message: Optional[str]
    cleanliness_confirmed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class VerificationInfo(BaseModel):
    verification_status: str
    improvement_score: Optional[float]
    before_garbage_area: Optional[float]
    after_garbage_area: Optional[float]
    ai_recommendation: Optional[str]
    admin_decision: Optional[str]
    admin_notes: Optional[str]
    verified_at: datetime

    model_config = {"from_attributes": True}


class ComplaintDetailResponse(ComplaintResponse):
    """Everything the complaint page shows: timeline, deadline, worker, cleanup check and feedback."""
    history: List[HistoryItem] = []
    sla: Optional[SLAInfo] = None
    assigned_worker: Optional[str] = None
    assignment_notes: Optional[str] = None
    verification: Optional[VerificationInfo] = None
    feedback: Optional[FeedbackInfo] = None


class ComplaintListResponse(BaseModel):
    items: List[ComplaintResponse]
    total: int
    counts: dict = {}
    skip: int = 0
    limit: int = 20


# ─────────────────────── ASSIGNMENTS ───────────────────────

class AssignmentCreate(BaseModel):
    complaint_id: uuid.UUID
    worker_id: uuid.UUID
    notes: Optional[str] = None


class AssignmentResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    worker_id: uuid.UUID
    assigned_by: uuid.UUID
    status: str
    notes: Optional[str]
    assigned_at: datetime
    accepted_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ─────────────────────── VERIFICATION ───────────────────────

class VerificationResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    before_garbage_area: Optional[float]
    after_garbage_area: Optional[float]
    improvement_score: Optional[float]
    verification_status: str
    ai_recommendation: Optional[str]
    admin_decision: Optional[str]
    admin_notes: Optional[str]
    verified_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── NOTIFICATIONS ───────────────────────

class NotificationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    message: str
    notification_type: Optional[str]
    complaint_id: Optional[uuid.UUID]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── WORKER ───────────────────────

class WorkerTaskResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    complaint: ComplaintResponse
    status: str
    notes: Optional[str]
    assigned_at: datetime
    accepted_at: Optional[datetime]
    started_at: Optional[datetime]

    model_config = {"from_attributes": True}


class WorkerPerformanceResponse(BaseModel):
    worker_id: uuid.UUID
    worker_name: str
    total_assigned: int
    total_completed: int
    total_overdue: int
    avg_resolution_hours: float
    recleaning_rate: float
    verification_success_rate: float
    last_updated: Optional[datetime]

    model_config = {"from_attributes": True}


# ─────────────────────── HOTSPOTS ───────────────────────

class HotspotResponse(BaseModel):
    id: uuid.UUID
    hotspot_code: str
    area_name: Optional[str]
    center_latitude: Optional[float]
    center_longitude: Optional[float]
    radius_meters: Optional[float]
    complaint_count: int
    recurrence_frequency: Optional[float]
    avg_severity: Optional[float]
    risk_score: Optional[float]
    waste_categories: Optional[Any]
    is_active: bool
    detected_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── FORECASTS ───────────────────────

class ForecastResponse(BaseModel):
    id: uuid.UUID
    area_name: Optional[str]
    forecast_date: date
    predicted_complaints: int
    actual_complaints: Optional[int]
    confidence_interval_low: Optional[float]
    confidence_interval_high: Optional[float]
    model_version: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── ANOMALY ALERTS ───────────────────────

class AnomalyAlertResponse(BaseModel):
    id: uuid.UUID
    area_name: Optional[str]
    alert_type: Optional[str]
    historical_avg: Optional[float]
    current_count: Optional[int]
    anomaly_score: Optional[float]
    alert_message: Optional[str]
    recommended_action: Optional[str]
    is_acknowledged: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── CHATBOT ───────────────────────

class ChatMessageCreate(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[uuid.UUID] = None


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    intent: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── FEEDBACK ───────────────────────

class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    message: Optional[str] = None
    cleanliness_confirmed: bool = False
    reopen_requested: bool = False


class FeedbackResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    citizen_id: uuid.UUID
    rating: int
    message: Optional[str]
    cleanliness_confirmed: bool
    reopen_requested: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────── ROUTES ───────────────────────

class RouteOptimizeRequest(BaseModel):
    worker_id: uuid.UUID
    complaint_ids: List[uuid.UUID]
    start_latitude: Optional[float] = None
    start_longitude: Optional[float] = None


class RouteStopResponse(BaseModel):
    id: uuid.UUID
    complaint_id: uuid.UUID
    stop_order: int
    latitude: float
    longitude: float
    status: str

    model_config = {"from_attributes": True}


class RouteResponse(BaseModel):
    id: uuid.UUID
    worker_id: uuid.UUID
    total_distance_km: Optional[float]
    estimated_minutes: Optional[int]
    num_stops: Optional[int]
    efficiency_score: Optional[float]
    status: str
    route_data: Optional[Any]
    created_at: datetime
    stops: List[RouteStopResponse] = []

    model_config = {"from_attributes": True}


# ─────────────────────── DASHBOARD ───────────────────────

class DashboardStats(BaseModel):
    total_complaints: int
    pending_review: int
    assigned: int
    in_progress: int
    resolved: int
    rejected: int
    reopened: int
    critical_count: int
    high_count: int
    today_count: int
    this_week_count: int
    resolution_rate: float
    avg_resolution_hours: Optional[float]
    active_workers: int
    active_hotspots: int
