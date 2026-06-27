from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Email(Base):
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    gmail_message_id = Column(String(255), unique=True, index=True, nullable=False)
    thread_id = Column(String(255), nullable=False)
    subject = Column(String(500), nullable=True)
    sender = Column(String(255), nullable=True)
    date_received = Column(DateTime, nullable=True)
    status = Column(String(50), default="UNPROCESSED")  # UNPROCESSED, PROCESSED, ERROR
    processed_at = Column(DateTime, nullable=True)

    applicant = relationship("Applicant", back_populates="email_ref", uselist=False)

class Applicant(Base):
    __tablename__ = "applicants"

    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(Integer, ForeignKey("emails.id"), nullable=False)
    
    # Extracted Details
    name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    education = Column(String(255), nullable=True)
    graduation_year = Column(String(20), nullable=True)
    cgpa = Column(Float, nullable=True)
    skills = Column(Text, nullable=True)
    projects = Column(Text, nullable=True)
    resume_text = Column(Text, nullable=True)
    
    # Final Decision
    decision_status = Column(String(50), default="PENDING") # ACCEPT, REJECT, SHORTLIST, PENDING

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    email_ref = relationship("Email", back_populates="applicant")
    decision_details = relationship("Decision", back_populates="applicant", uselist=False)
    reply = relationship("Reply", back_populates="applicant", uselist=False)

class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    applicant_id = Column(Integer, ForeignKey("applicants.id"), nullable=False)
    gemini_reasoning = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    applicant = relationship("Applicant", back_populates="decision_details")

class Reply(Base):
    __tablename__ = "replies"

    id = Column(Integer, primary_key=True, index=True)
    applicant_id = Column(Integer, ForeignKey("applicants.id"), nullable=False)
    reply_body = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow)

    applicant = relationship("Applicant", back_populates="reply")
