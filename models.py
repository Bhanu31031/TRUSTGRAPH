"""
Database models for fraud detection system
"""
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()


class User(Base):
    """User/Buyer model"""
    __tablename__ = 'users'
    
    id = Column(String(50), primary_key=True)
    email = Column(String(120), unique=True, index=True)
    phone = Column(String(20))
    name = Column(String(120))
    account_created = Column(DateTime, default=datetime.utcnow)
    is_verified = Column(Boolean, default=False)
    verification_date = Column(DateTime, nullable=True)
    trust_score = Column(Float, default=0.5)
    fraud_risk_score = Column(Float, default=0.0)
    total_transactions = Column(Integer, default=0)
    total_fraud_cases = Column(Integer, default=0)
    account_status = Column(String(20), default='active')  # active, suspended, banned
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<User {self.id}>'


class Seller(Base):
    """Seller model"""
    __tablename__ = 'sellers'
    
    id = Column(String(50), primary_key=True)
    email = Column(String(120), unique=True, index=True)
    phone = Column(String(20))
    business_name = Column(String(120))
    gst_number = Column(String(50), nullable=True)
    account_created = Column(DateTime, default=datetime.utcnow)
    is_verified = Column(Boolean, default=False)
    verification_date = Column(DateTime, nullable=True)
    trust_score = Column(Float, default=0.5)
    fraud_risk_score = Column(Float, default=0.0)
    total_transactions = Column(Integer, default=0)
    total_fraud_cases = Column(Integer, default=0)
    account_status = Column(String(20), default='active')  # active, suspended, banned
    rating = Column(Float, default=0.0)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Seller {self.id}>'


class Transaction(Base):
    """Transaction model"""
    __tablename__ = 'transactions'
    
    id = Column(String(50), primary_key=True)
    buyer_id = Column(String(50), index=True)
    seller_id = Column(String(50), index=True)
    amount = Column(Float)
    delivery_partner_id = Column(String(50), nullable=True)
    device_id = Column(String(100), nullable=True)
    device_fingerprint = Column(String(200), nullable=True)
    ip_address = Column(String(45), nullable=True)
    location_data = Column(JSON, nullable=True)
    
    # Transaction details
    order_details = Column(JSON)  # Product info, quantity, etc.
    payment_method = Column(String(50))
    transaction_status = Column(String(20), default='completed')  # completed, failed, refunded
    
    # Fraud scoring
    risk_score = Column(Float, default=0.0)
    fraud_decision = Column(String(50), default='allow')  # allow, verify, hold, suspend
    evidence = Column(JSON, default=[])
    
    # Timeline
    transaction_date = Column(DateTime, index=True)
    delivery_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Transaction {self.id}>'


class FraudCase(Base):
    """Fraud case model"""
    __tablename__ = 'fraud_cases'
    
    id = Column(String(50), primary_key=True)
    transaction_id = Column(String(50), index=True)
    buyer_id = Column(String(50), index=True)
    seller_id = Column(String(50), index=True)
    
    # Case details
    case_type = Column(String(50))  # counterfeit, non-delivery, return_abuse, etc.
    severity = Column(String(20), default='medium')  # low, medium, high
    status = Column(String(20), default='open')  # open, investigating, resolved, dismissed
    
    # Investigation
    investigation_notes = Column(Text)
    evidence_items = Column(JSON, default=[])
    case_owner = Column(String(50))  # Investigator ID
    
    # Resolution
    resolution = Column(String(500), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    appealed = Column(Boolean, default=False)
    appeal_status = Column(String(20), nullable=True)
    
    # Timeline
    reported_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<FraudCase {self.id}>'


class Appeal(Base):
    """Appeal model for fraud decisions"""
    __tablename__ = 'appeals'
    
    id = Column(String(50), primary_key=True)
    transaction_id = Column(String(50), index=True)
    fraud_case_id = Column(String(50), nullable=True)
    appellant_id = Column(String(50), index=True)  # User or Seller
    
    # Appeal details
    appeal_reason = Column(Text)
    supporting_documents = Column(JSON, default=[])
    status = Column(String(20), default='pending')  # pending, under_review, approved, rejected
    
    # Review
    reviewer_id = Column(String(50), nullable=True)
    review_notes = Column(Text, nullable=True)
    decision_reasoning = Column(Text, nullable=True)
    
    # Timeline
    appeal_date = Column(DateTime, default=datetime.utcnow)
    review_deadline = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Appeal {self.id}>'


class Device(Base):
    """Device tracking model"""
    __tablename__ = 'devices'
    
    id = Column(String(100), primary_key=True)
    device_type = Column(String(50))  # mobile, web, app
    os = Column(String(50))
    os_version = Column(String(20))
    device_model = Column(String(100))
    browser = Column(String(50), nullable=True)
    
    # Fingerprinting
    device_fingerprint = Column(String(200), unique=True)
    
    # Risk assessment
    is_suspicious = Column(Boolean, default=False)
    risk_level = Column(String(20), default='low')
    
    # Usage
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    total_transactions = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Device {self.id}>'


class AuditLog(Base):
    """Audit trail for all actions"""
    __tablename__ = 'audit_logs'
    
    id = Column(String(50), primary_key=True)
    action = Column(String(100), index=True)
    actor_id = Column(String(50), nullable=True)
    actor_type = Column(String(50))  # system, user, investigator
    
    # Subject
    subject_type = Column(String(50))  # transaction, user, seller, fraud_case
    subject_id = Column(String(50), index=True)
    
    # Details
    details = Column(JSON)
    changes = Column(JSON, nullable=True)  # Before/after values
    
    # IP and device
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<AuditLog {self.id}>'
