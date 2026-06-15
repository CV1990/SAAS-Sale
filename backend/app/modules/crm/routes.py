from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.crm.schemas import (
    ContactCreate, ContactUpdate, ContactResponse, ContactFilter,
    LeadCreate, LeadUpdate, LeadResponse, LeadFilter,
    PipelineCreate, PipelineUpdate, PipelineResponse,
    ActivityCreate, ActivityUpdate, ActivityResponse,
    PaginatedResponse, PipelineSummary,
)
from app.modules.crm.service import crm_service
from app.modules.crm.models import ContactType, ContactStatus, LeadStage

router = APIRouter(prefix="/crm", tags=["CRM"])


# --- Contacts ---
@router.get("/contacts", response_model=PaginatedResponse[ContactResponse])
async def list_contacts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    type: Optional[ContactType] = Query(None),
    status: Optional[ContactStatus] = Query(None),
    assigned_to: Optional[int] = Query(None),
    region: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    filters = ContactFilter(type=type, status=status, assigned_to=assigned_to, search=search, region=region)
    items, total = await crm_service.get_contacts(db, current_user.tenant_id, filters, skip, limit)
    return PaginatedResponse(items=[ContactResponse.model_validate(i) for i in items], total=total, skip=skip, limit=limit)


@router.post("/contacts", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(
    data: ContactCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    contact = await crm_service.create_contact(db, current_user.tenant_id, data)
    return ContactResponse.model_validate(contact)


@router.get("/contacts/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    contact = await crm_service.get_contact(db, current_user.tenant_id, contact_id)
    return ContactResponse.model_validate(contact)


@router.put("/contacts/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: int,
    data: ContactUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    contact = await crm_service.update_contact(db, current_user.tenant_id, contact_id, data)
    return ContactResponse.model_validate(contact)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    await crm_service.delete_contact(db, current_user.tenant_id, contact_id)


# --- Leads ---
@router.get("/leads", response_model=PaginatedResponse[LeadResponse])
async def list_leads(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    stage: Optional[LeadStage] = Query(None),
    pipeline_id: Optional[int] = Query(None),
    assigned_to: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    filters = LeadFilter(stage=stage, pipeline_id=pipeline_id, assigned_to=assigned_to, search=search)
    items, total = await crm_service.get_leads(db, current_user.tenant_id, filters, skip, limit)
    return PaginatedResponse(items=[LeadResponse.model_validate(i) for i in items], total=total, skip=skip, limit=limit)


@router.post("/leads", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(
    data: LeadCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    lead = await crm_service.create_lead(db, current_user.tenant_id, data)
    return LeadResponse.model_validate(lead)


@router.get("/leads/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    lead = await crm_service.get_lead(db, current_user.tenant_id, lead_id)
    return LeadResponse.model_validate(lead)


@router.put("/leads/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: int,
    data: LeadUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    lead = await crm_service.update_lead(db, current_user.tenant_id, lead_id, data)
    return LeadResponse.model_validate(lead)


@router.delete("/leads/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(
    lead_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    await crm_service.delete_lead(db, current_user.tenant_id, lead_id)


@router.get("/leads/{lead_id}/activities", response_model=List[ActivityResponse])
async def get_lead_activities(
    lead_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    activities = await crm_service.get_lead_activities(db, current_user.tenant_id, lead_id)
    return [ActivityResponse.model_validate(a) for a in activities]


# --- Pipelines ---
@router.get("/pipelines", response_model=List[PipelineResponse])
async def list_pipelines(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    pipelines = await crm_service.get_pipelines(db, current_user.tenant_id)
    return [PipelineResponse.model_validate(p) for p in pipelines]


@router.post("/pipelines", response_model=PipelineResponse, status_code=status.HTTP_201_CREATED)
async def create_pipeline(
    data: PipelineCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    pipeline = await crm_service.create_pipeline(db, current_user.tenant_id, data)
    return PipelineResponse.model_validate(pipeline)


@router.get("/pipelines/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(
    pipeline_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    pipeline = await crm_service.get_pipeline(db, current_user.tenant_id, pipeline_id)
    return PipelineResponse.model_validate(pipeline)


@router.put("/pipelines/{pipeline_id}", response_model=PipelineResponse)
async def update_pipeline(
    pipeline_id: int,
    data: PipelineUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    pipeline = await crm_service.update_pipeline(db, current_user.tenant_id, pipeline_id, data)
    return PipelineResponse.model_validate(pipeline)


@router.delete("/pipelines/{pipeline_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pipeline(
    pipeline_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    await crm_service.delete_pipeline(db, current_user.tenant_id, pipeline_id)


@router.get("/pipelines/{pipeline_id}/summary")
async def get_pipeline_summary(
    pipeline_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    return await crm_service.get_pipeline_summary(db, current_user.tenant_id, pipeline_id)


# --- Activities ---
@router.get("/activities", response_model=PaginatedResponse[ActivityResponse])
async def list_activities(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    items, total = await crm_service.get_activities(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(items=[ActivityResponse.model_validate(i) for i in items], total=total, skip=skip, limit=limit)


@router.post("/activities", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_activity(
    data: ActivityCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    activity = await crm_service.create_activity(db, current_user.tenant_id, data)
    return ActivityResponse.model_validate(activity)


@router.get("/activities/{activity_id}", response_model=ActivityResponse)
async def get_activity(
    activity_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    activity = await crm_service.get_activity(db, current_user.tenant_id, activity_id)
    return ActivityResponse.model_validate(activity)


@router.put("/activities/{activity_id}", response_model=ActivityResponse)
async def update_activity(
    activity_id: int,
    data: ActivityUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    activity = await crm_service.update_activity(db, current_user.tenant_id, activity_id, data)
    return ActivityResponse.model_validate(activity)


@router.delete("/activities/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_activity(
    activity_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    await crm_service.delete_activity(db, current_user.tenant_id, activity_id)


@router.put("/activities/{activity_id}/done", response_model=ActivityResponse)
async def mark_done(
    activity_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    activity = await crm_service.mark_activity_done(db, current_user.tenant_id, activity_id)
    return ActivityResponse.model_validate(activity)
