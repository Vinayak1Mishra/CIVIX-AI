import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, Float, Integer, Text, DateTime, Date,
    ForeignKey, Enum as SAEnum, JSON, Index, LargeBinary, TypeDecorator
)
from sqlalchemy.orm import relationship
from app.database.connection import Base


def utcnow() -> datetime:
    """Current UTC time without tzinfo, which is how every column in this database is stored."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Use String(36) for UUID columns to support both PostgreSQL and SQLite
class GUID(TypeDecorator):
    """Platform-independent UUID type. Uses String(36) to work with SQLite."""
    impl = String(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            return str(value)
        return value

    def process_result_value(self, value, dialect):
        return value


# ─────────────────────────── ENUMS ───────────────────────────

class UserRole(str, enum.Enum):
    citizen = "citizen"
    admin = "admin"
    worker = "worker"


class WasteCategory(str, enum.Enum):
    plastic = "plastic"
    paper = "paper"
    metal = "metal"
    household = "household"
    commercial = "commercial"
    construction = "construction"
    hazardous = "hazardous"
    electronic = "electronic"
    organic = "organic"
    recyclable = "recyclable"
    mixed = "mixed"


class ComplaintStatus(str, enum.Enum):
    registered = "registered"
    pending_review = "pending_review"
    assigned = "assigned"
    in_progress = "in_progress"
    verification_pending = "verification_pending"
    resolved = "resolved"
    rejected = "rejected"
    reopened = "reopened"


class SeverityLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class ImageType(str, enum.Enum):
    original = "original"
    after_cleaning = "after_cleaning"
    reopen_evidence = "reopen_evidence"


class AIModelMode(str, enum.Enum):
    real = "real"
    demo = "demo"


class ValidationStatus(str, enum.Enum):
    valid = "valid"
    invalid = "invalid"
    review = "review"


class AssignmentStatus(str, enum.Enum):
    assigned = "assigned"
    accepted = "accepted"
    in_progress = "in_progress"
    completed = "completed"
    reassigned = "reassigned"


class VerificationStatus(str, enum.Enum):
    passed = "passed"
    failed = "failed"
    manual_review = "manual_review"


class AdminDecision(str, enum.Enum):
    approved = "approved"
    rejected = "rejected"


class RouteStatus(str, enum.Enum):
    planned = "planned"
    active = "active"
    completed = "completed"


class StopStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"


class ChatRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


# ─────────────────────────── MODELS ───────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default=UserRole.citizen)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    complaints = relationship("Complaint", back_populates="citizen", foreign_keys="Complaint.citizen_id")
    notifications = relationship("Notification", back_populates="user", foreign_keys="Notification.user_id")
    assignments_as_worker = relationship("Assignment", back_populates="worker", foreign_keys="Assignment.worker_id")
    assignments_as_assigner = relationship("Assignment", back_populates="assigned_by_user", foreign_keys="Assignment.assigned_by")
    worker_metrics = relationship("WorkerMetrics", back_populates="worker", uselist=False)
    routes = relationship("Route", back_populates="worker", foreign_keys="Route.worker_id")
    chatbot_conversations = relationship("ChatbotConversation", back_populates="user")
    feedback_given = relationship("Feedback", back_populates="citizen", foreign_keys="Feedback.citizen_id")


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    incident_code = Column(String(50), unique=True, nullable=False, index=True)
    primary_complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=True)
    complaint_count = Column(Integer, default=1)
    area_name = Column(String(255))
    latitude = Column(Float)
    longitude = Column(Float)
    status = Column(String(50), default="active")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    primary_complaint = relationship("Complaint", foreign_keys=[primary_complaint_id])
    incident_reports = relationship("IncidentReport", back_populates="incident")


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(String(20), unique=True, nullable=False, index=True)
    citizen_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    waste_category = Column(String(50), nullable=False)
    status = Column(String(50), default=ComplaintStatus.registered, nullable=False)
    severity = Column(String(50), default=SeverityLevel.medium)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(Text)
    incident_id = Column(GUID, ForeignKey("incidents.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_complaints_status", "status"),
        Index("ix_complaints_citizen_id", "citizen_id"),
        Index("ix_complaints_location", "latitude", "longitude"),
    )

    citizen = relationship("User", back_populates="complaints", foreign_keys=[citizen_id])
    incident = relationship("Incident", foreign_keys=[incident_id])
    images = relationship("ComplaintImage", back_populates="complaint", foreign_keys="ComplaintImage.complaint_id",
                          order_by="ComplaintImage.created_at")
    ai_analysis = relationship("AIAnalysis", back_populates="complaint", uselist=False)
    duplicate_matches = relationship("DuplicateMatch", back_populates="complaint", foreign_keys="DuplicateMatch.complaint_id")
    assignment = relationship("Assignment", back_populates="complaint", uselist=False)
    verifications = relationship("Verification", back_populates="complaint", order_by="Verification.verified_at")
    notifications = relationship("Notification", back_populates="complaint")
    history = relationship("ComplaintHistory", back_populates="complaint", order_by="ComplaintHistory.changed_at")
    feedback = relationship("Feedback", back_populates="complaint", order_by="Feedback.created_at")
    sla_record = relationship("SLARecord", back_populates="complaint", uselist=False)
    route_stops = relationship("RouteStop", back_populates="complaint")


class ComplaintImage(Base):
    __tablename__ = "complaint_images"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    image_type = Column(String(50), nullable=False)
    file_path = Column(Text, nullable=False)
    file_name = Column(String(255), nullable=False)
    uploaded_by = Column(GUID, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="images", foreign_keys=[complaint_id])
    uploader = relationship("User", foreign_keys=[uploaded_by])


class StoredPhoto(Base):
    """Photo contents. Used with Postgres, because most free hosts delete files on every restart."""
    __tablename__ = "stored_photos"

    path = Column(String(255), primary_key=True)
    data = Column(LargeBinary, nullable=False)


class AIAnalysis(Base):
    __tablename__ = "ai_analysis"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), unique=True, nullable=False)
    model_mode = Column(String(50), nullable=False, default=AIModelMode.demo)
    garbage_detected = Column(Boolean, default=False)
    waste_classes = Column(JSON)
    confidence_score = Column(Float)
    severity_estimate = Column(String(50))
    bounding_boxes = Column(JSON)
    coverage_percentage = Column(Float)
    validation_status = Column(String(50), default=ValidationStatus.valid)
    ai_message = Column(Text)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="ai_analysis")


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    matched_complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    similarity_score = Column(Float)
    distance_meters = Column(Float)
    time_diff_hours = Column(Float)
    duplicate_probability = Column(Float)
    flagged_at = Column(DateTime, default=utcnow)

    complaint = relationship("Complaint", back_populates="duplicate_matches", foreign_keys=[complaint_id])
    matched_complaint = relationship("Complaint", foreign_keys=[matched_complaint_id])


class IncidentReport(Base):
    __tablename__ = "incident_reports"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    incident_id = Column(GUID, ForeignKey("incidents.id"), nullable=False)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    incident = relationship("Incident", back_populates="incident_reports")
    complaint = relationship("Complaint")


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), unique=True, nullable=False)
    worker_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    assigned_by = Column(GUID, ForeignKey("users.id"), nullable=False)
    status = Column(String(50), default=AssignmentStatus.assigned, nullable=False)
    notes = Column(Text)
    assigned_at = Column(DateTime, default=utcnow)
    accepted_at = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    complaint = relationship("Complaint", back_populates="assignment")
    worker = relationship("User", back_populates="assignments_as_worker", foreign_keys=[worker_id])
    assigned_by_user = relationship("User", back_populates="assignments_as_assigner", foreign_keys=[assigned_by])


class Verification(Base):
    __tablename__ = "verifications"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    before_image_id = Column(GUID, ForeignKey("complaint_images.id"), nullable=True)
    after_image_id = Column(GUID, ForeignKey("complaint_images.id"), nullable=True)
    before_garbage_area = Column(Float)
    after_garbage_area = Column(Float)
    improvement_score = Column(Float)
    verification_status = Column(String(50), default=VerificationStatus.manual_review)
    ai_recommendation = Column(Text)
    admin_decision = Column(String(50), nullable=True)
    admin_notes = Column(Text, nullable=True)
    verified_at = Column(DateTime, default=utcnow)
    admin_approved_at = Column(DateTime, nullable=True)

    complaint = relationship("Complaint", back_populates="verifications")
    before_image = relationship("ComplaintImage", foreign_keys=[before_image_id])
    after_image = relationship("ComplaintImage", foreign_keys=[after_image_id])


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(100))
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications", foreign_keys=[user_id])
    complaint = relationship("Complaint", back_populates="notifications")


class ComplaintHistory(Base):
    __tablename__ = "complaint_history"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    changed_by = Column(GUID, ForeignKey("users.id"), nullable=False)
    old_status = Column(String(50))
    new_status = Column(String(50))
    notes = Column(Text)
    changed_at = Column(DateTime, default=utcnow)

    complaint = relationship("Complaint", back_populates="history")
    changer = relationship("User", foreign_keys=[changed_by])


class Hotspot(Base):
    __tablename__ = "hotspots"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    hotspot_code = Column(String(50), unique=True, nullable=False, index=True)
    area_name = Column(String(255))
    center_latitude = Column(Float)
    center_longitude = Column(Float)
    radius_meters = Column(Float)
    complaint_count = Column(Integer, default=0)
    recurrence_frequency = Column(Float)
    avg_severity = Column(Float)
    risk_score = Column(Float)
    waste_categories = Column(JSON)
    last_reported_at = Column(DateTime)
    detected_at = Column(DateTime, default=utcnow)
    is_active = Column(Boolean, default=True)


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    area_name = Column(String(255))
    forecast_date = Column(Date)
    predicted_complaints = Column(Integer)
    actual_complaints = Column(Integer, nullable=True)
    confidence_interval_low = Column(Float)
    confidence_interval_high = Column(Float)
    model_version = Column(String(50))
    created_at = Column(DateTime, default=utcnow)


class Route(Base):
    __tablename__ = "routes"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    worker_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    created_by = Column(GUID, ForeignKey("users.id"), nullable=False)
    total_distance_km = Column(Float)
    estimated_minutes = Column(Integer)
    num_stops = Column(Integer)
    efficiency_score = Column(Float)
    status = Column(String(50), default=RouteStatus.planned)
    route_data = Column(JSON)
    created_at = Column(DateTime, default=utcnow)

    worker = relationship("User", back_populates="routes", foreign_keys=[worker_id])
    creator = relationship("User", foreign_keys=[created_by])
    stops = relationship("RouteStop", back_populates="route", order_by="RouteStop.stop_order")


class RouteStop(Base):
    __tablename__ = "route_stops"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    route_id = Column(GUID, ForeignKey("routes.id"), nullable=False)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    stop_order = Column(Integer, nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)
    estimated_arrival = Column(DateTime, nullable=True)
    status = Column(String(50), default=StopStatus.pending)

    route = relationship("Route", back_populates="stops")
    complaint = relationship("Complaint", back_populates="route_stops")


class WorkerMetrics(Base):
    __tablename__ = "worker_metrics"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    worker_id = Column(GUID, ForeignKey("users.id"), unique=True, nullable=False)
    total_assigned = Column(Integer, default=0)
    total_completed = Column(Integer, default=0)
    total_overdue = Column(Integer, default=0)
    avg_resolution_hours = Column(Float, default=0.0)
    recleaning_rate = Column(Float, default=0.0)
    verification_success_rate = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=utcnow)

    worker = relationship("User", back_populates="worker_metrics")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False)
    citizen_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    rating = Column(Integer, nullable=False)
    message = Column(Text)
    cleanliness_confirmed = Column(Boolean, default=False)
    reopen_requested = Column(Boolean, default=False)
    new_evidence_path = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    complaint = relationship("Complaint", back_populates="feedback")
    citizen = relationship("User", back_populates="feedback_given", foreign_keys=[citizen_id])


class SLARecord(Base):
    __tablename__ = "sla_records"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    complaint_id = Column(GUID, ForeignKey("complaints.id"), nullable=False, unique=True)
    priority = Column(String(50))
    deadline_hours = Column(Integer)
    assigned_at = Column(DateTime)
    deadline_at = Column(DateTime)
    resolved_at = Column(DateTime, nullable=True)
    is_overdue = Column(Boolean, default=False)
    escalated_at = Column(DateTime, nullable=True)

    complaint = relationship("Complaint", back_populates="sla_record")


class AnomalyAlert(Base):
    __tablename__ = "anomaly_alerts"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    area_name = Column(String(255))
    alert_type = Column(String(100))
    historical_avg = Column(Float)
    current_count = Column(Integer)
    anomaly_score = Column(Float)
    alert_message = Column(Text)
    recommended_action = Column(Text)
    is_acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)


class ChatbotConversation(Base):
    __tablename__ = "chatbot_conversations"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, default=utcnow)
    last_message_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="chatbot_conversations")
    messages = relationship("ChatbotMessage", back_populates="conversation", order_by="ChatbotMessage.created_at")


class ChatbotMessage(Base):
    __tablename__ = "chatbot_messages"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID, ForeignKey("chatbot_conversations.id"), nullable=False)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    intent = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    conversation = relationship("ChatbotConversation", back_populates="messages")
