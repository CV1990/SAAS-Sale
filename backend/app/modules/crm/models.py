import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, Numeric, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class ContactType(str, enum.Enum):
    lead = "lead"
    customer = "customer"
    partner = "partner"
    supplier = "supplier"


class ContactStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    blocked = "blocked"


class LeadStage(str, enum.Enum):
    new = "new"
    qualified = "qualified"
    proposal = "proposal"
    negotiation = "negotiation"
    won = "won"
    lost = "lost"


class ActivityType(str, enum.Enum):
    call = "call"
    email = "email"
    meeting = "meeting"
    task = "task"
    note = "note"


class Contact(Base, TimestampMixin):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=True)
    mobile = Column(String(50), nullable=True)
    company_name = Column(String(255), nullable=True)
    type = Column(SAEnum(ContactType), default=ContactType.lead, nullable=False)
    region = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    address = Column(Text, nullable=True)
    tags = Column(JSON, default=list)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(SAEnum(ContactStatus), default=ContactStatus.active, nullable=False)
    source = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)

    leads = relationship("Lead", back_populates="contact", foreign_keys="Lead.contact_id")
    activities = relationship("Activity", back_populates="contact", foreign_keys="Activity.contact_id")


class Pipeline(Base, TimestampMixin):
    __tablename__ = "pipelines"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    stages = Column(JSON, default=list)
    team_id = Column(Integer, nullable=True)

    leads = relationship("Lead", back_populates="pipeline")


class Lead(Base, TimestampMixin):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    expected_value = Column(Numeric(15, 2), nullable=True)
    probability = Column(Integer, default=0)
    stage = Column(SAEnum(LeadStage), default=LeadStage.new, nullable=False)
    pipeline_id = Column(Integer, ForeignKey("pipelines.id"), nullable=True)
    close_date = Column(DateTime(timezone=True), nullable=True)
    source = Column(String(100), nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    lost_reason = Column(Text, nullable=True)
    tags = Column(JSON, default=list)

    contact = relationship("Contact", back_populates="leads", foreign_keys=[contact_id])
    pipeline = relationship("Pipeline", back_populates="leads")
    activities = relationship("Activity", back_populates="lead", foreign_keys="Activity.lead_id")


class Activity(Base, TimestampMixin):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    type = Column(SAEnum(ActivityType), nullable=False)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    done_at = Column(DateTime(timezone=True), nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    outcome = Column(Text, nullable=True)

    contact = relationship("Contact", back_populates="activities", foreign_keys=[contact_id])
    lead = relationship("Lead", back_populates="activities", foreign_keys=[lead_id])
