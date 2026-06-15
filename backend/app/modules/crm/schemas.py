from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Generic, TypeVar, Any
from datetime import datetime
from app.modules.crm.models import ContactType, ContactStatus, LeadStage, ActivityType

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    skip: int
    limit: int


# Contact schemas
class ContactCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    company_name: Optional[str] = None
    type: ContactType = ContactType.lead
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tags: Optional[List[str]] = []
    assigned_to: Optional[int] = None
    status: ContactStatus = ContactStatus.active
    source: Optional[str] = None
    notes: Optional[str] = None


class ContactUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    company_name: Optional[str] = None
    type: Optional[ContactType] = None
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tags: Optional[List[str]] = None
    assigned_to: Optional[int] = None
    status: Optional[ContactStatus] = None
    source: Optional[str] = None
    notes: Optional[str] = None


class ContactResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    company_name: Optional[str] = None
    type: ContactType
    region: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    tags: Optional[List[Any]] = []
    assigned_to: Optional[int] = None
    status: ContactStatus
    source: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContactFilter(BaseModel):
    type: Optional[ContactType] = None
    status: Optional[ContactStatus] = None
    assigned_to: Optional[int] = None
    search: Optional[str] = None
    region: Optional[str] = None


# Pipeline schemas
class PipelineCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    stages: Optional[List[str]] = []
    team_id: Optional[int] = None


class PipelineUpdate(BaseModel):
    name: Optional[str] = None
    stages: Optional[List[str]] = None
    team_id: Optional[int] = None


class PipelineResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    stages: Optional[List[Any]] = []
    team_id: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# Lead schemas
class LeadCreate(BaseModel):
    contact_id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    expected_value: Optional[float] = None
    probability: int = Field(default=0, ge=0, le=100)
    stage: LeadStage = LeadStage.new
    pipeline_id: Optional[int] = None
    close_date: Optional[datetime] = None
    source: Optional[str] = None
    assigned_to: Optional[int] = None
    lost_reason: Optional[str] = None
    tags: Optional[List[str]] = []


class LeadUpdate(BaseModel):
    contact_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    expected_value: Optional[float] = None
    probability: Optional[int] = Field(default=None, ge=0, le=100)
    stage: Optional[LeadStage] = None
    pipeline_id: Optional[int] = None
    close_date: Optional[datetime] = None
    source: Optional[str] = None
    assigned_to: Optional[int] = None
    lost_reason: Optional[str] = None
    tags: Optional[List[str]] = None


class LeadResponse(BaseModel):
    id: int
    tenant_id: int
    contact_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    expected_value: Optional[float] = None
    probability: int
    stage: LeadStage
    pipeline_id: Optional[int] = None
    close_date: Optional[datetime] = None
    source: Optional[str] = None
    assigned_to: Optional[int] = None
    lost_reason: Optional[str] = None
    tags: Optional[List[Any]] = []
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LeadFilter(BaseModel):
    stage: Optional[LeadStage] = None
    pipeline_id: Optional[int] = None
    assigned_to: Optional[int] = None
    search: Optional[str] = None


# Activity schemas
class ActivityCreate(BaseModel):
    type: ActivityType
    contact_id: Optional[int] = None
    lead_id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    assigned_to: Optional[int] = None
    outcome: Optional[str] = None


class ActivityUpdate(BaseModel):
    type: Optional[ActivityType] = None
    contact_id: Optional[int] = None
    lead_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    assigned_to: Optional[int] = None
    outcome: Optional[str] = None


class ActivityResponse(BaseModel):
    id: int
    tenant_id: int
    type: ActivityType
    contact_id: Optional[int] = None
    lead_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    done_at: Optional[datetime] = None
    assigned_to: Optional[int] = None
    outcome: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PipelineSummary(BaseModel):
    stage: str
    count: int
    total_value: float
    leads: List[LeadResponse]
