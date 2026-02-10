"""SQLAlchemy models for tickets and clusters."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, JSON
from database import Base


class Ticket(Base):
    """Support ticket model."""
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    system_name = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)
    category = Column(String(100), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "system_name": self.system_name,
            "severity": self.severity,
            "category": self.category
        }


class Cluster(Base):
    """Incident cluster model."""
    __tablename__ = "clusters"

    id = Column(Integer, primary_key=True, index=True)
    ticket_ids = Column(JSON, nullable=False)
    root_cause = Column(Text, nullable=True)
    resolution = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    category = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ticket_ids": self.ticket_ids,
            "root_cause": self.root_cause,
            "resolution": self.resolution,
            "confidence": self.confidence,
            "category": self.category,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
