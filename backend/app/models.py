from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="USER", nullable=False)  # "USER" or "ADMIN"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class RegulatoryDoc(Base):
    __tablename__ = "regulatory_docs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    source = Column(String, nullable=False)  # e.g., "DPDP Act", "RBI KYC"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ChangeAlert(Base):
    __tablename__ = "change_alerts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    summary = Column(Text, nullable=False)
    risk_level = Column(String, default="MEDIUM")  # "LOW", "MEDIUM", "HIGH"
    status = Column(String, default="PENDING")     # "PENDING", "APPROVED", "REJECTED"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    alert_id = Column(Integer, ForeignKey("change_alerts.id"), nullable=False)
    action = Column(String, nullable=False)  # "APPROVED", "REJECTED", "EDITED"
    note = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
