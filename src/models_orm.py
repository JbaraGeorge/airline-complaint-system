"""
SQLAlchemy ORM models for the airline complaint system
Combining the best of both projects
"""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import create_engine, Column, String, DateTime, Text, Float, Boolean, Integer, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.pool import StaticPool

Base = declarative_base()


class Ticket(Base):
    """Main ticket model with SQLAlchemy ORM"""
    __tablename__ = "tickets"

    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(String(50), unique=True, nullable=False, index=True)

    # Thread tracking
    thread_id = Column(String(100), nullable=False, index=True, unique=True)

    # User tracking (new field for multi-conversation support)
    user_email = Column(String(255), index=True)
    user_role = Column(String(20), default="user")  # 'admin' or 'user'

    # Passenger information
    passenger_name = Column(String(255))
    passenger_email = Column(String(255))
    passenger_phone = Column(String(50))

    # Flight information
    flight_number = Column(String(50))
    booking_reference = Column(String(50))
    travel_date = Column(String(50))  # Keeping as string for flexibility

    # Complaint details
    original_complaint = Column(Text, nullable=False)
    category = Column(String(50))
    sentiment = Column(String(50))
    priority = Column(String(50))

    # Assignment and SLA
    assigned_team = Column(String(100))
    sla_deadline = Column(DateTime)

    # Status tracking
    status = Column(String(50), default="OPEN", index=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime)

    # Note: Removed relationship to avoid compatibility issues with existing database

    # Indexes for performance
    __table_args__ = (
        Index('idx_status_priority', 'status', 'priority'),
        Index('idx_created_at', 'created_at'),
    )

    def to_dict(self):
        """Convert ticket to dictionary for API responses"""
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "thread_id": self.thread_id,
            "user_email": self.user_email,  # Include user_email
            "user_role": self.user_role,  # Include user_role
            "passenger_name": self.passenger_name,
            "passenger_email": self.passenger_email,
            "passenger_phone": self.passenger_phone,
            "flight_number": self.flight_number,
            "booking_reference": self.booking_reference,
            "travel_date": self.travel_date,
            "original_complaint": self.original_complaint,
            "category": self.category,
            "sentiment": self.sentiment,
            "priority": self.priority,
            "assigned_team": self.assigned_team,
            "sla_deadline": self.sla_deadline.isoformat() if self.sla_deadline else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }

    def __repr__(self):
        return f"<Ticket(ticket_id='{self.ticket_id}', status='{self.status}', passenger='{self.passenger_name}')>"


class ConversationHistory(Base):
    """Store conversation history for each thread"""
    __tablename__ = "conversation_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    thread_id = Column(String(100), nullable=False, index=True)  # No foreign key for compatibility
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Optional metadata
    message_type = Column(String(50))  # 'complaint', 'info_request', 'update', etc.
    extracted_data = Column(Text)  # JSON string of extracted entities

    # Note: Removed relationship to avoid foreign key issues with existing database

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": self.id,
            "thread_id": self.thread_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "message_type": self.message_type,
            "extracted_data": self.extracted_data
        }

    def __repr__(self):
        return f"<ConversationHistory(thread_id='{self.thread_id}', role='{self.role}', timestamp='{self.timestamp}')>"


class Analytics(Base):
    """Analytics and metrics table for reporting"""
    __tablename__ = "analytics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, default=datetime.utcnow, index=True)

    # Metrics
    total_tickets = Column(Integer, default=0)
    tickets_resolved = Column(Integer, default=0)
    avg_resolution_time = Column(Float)  # in hours

    # Category breakdown
    category_counts = Column(Text)  # JSON string
    priority_counts = Column(Text)  # JSON string

    # Performance
    avg_sentiment_score = Column(Float)
    sla_met_percentage = Column(Float)

    def __repr__(self):
        return f"<Analytics(date='{self.date}', total_tickets={self.total_tickets})>"