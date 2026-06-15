from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.crm.models import ContactType, ContactStatus, LeadStage
from app.modules.crm.schemas import (
    ContactCreate, ContactUpdate, ContactResponse, ContactFilter, PaginatedResponse,
    LeadCreate, LeadUpdate, LeadResponse, LeadFilter,
    PipelineCreate, PipelineUpdate, PipelineResponse, PipelineSummary,
    ActivityCreate, ActivityUpdate, ActivityResponse,
)
from app.modules.crm.service import crm_service

router = APIRouter(prefix="/crm", tags=["crm"])


# ── Contacts ─────────────────────────────────────────────────────────────────

@router.get("/contacts", response_model=PaginatedResponse[ContactResponse])
async def list_contacts(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    search: Optional[str] = Query(None),
    type: Optional[ContactType] = Query(None),
    status: Optional[ContactStatus] = Query(None),
    assigned_to: Optional[int] = Query(None),
    region: Optional[str] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    filters = ContactFilter(type=type, status=status, assigned_to=assigned_to, search=search, region=region)
    total, items = await crm_service.get_contacts(db, current_user.tenant_id, filters, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/contacts", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(
    data: ContactCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.create_contact(db, current_user.tenant_id, data)


@router.get("/contacts/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.get_contact(db, contact_id, current_user.tenant_id)


@router.put("/contacts/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: int,
    data: ContactUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.update_contact(db, contact_id, current_user.tenant_id, data)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await crm_service.delete_contact(db, contact_id, current_user.tenant_id)


# ── Leads ─────────────────────────────────────────────────────────────────────

@router.get("/leads", response_model=PaginatedResponse[LeadResponse])
async def list_leads(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    search: Optional[str] = Query(None),
    stage: Optional[LeadStage] = Query(None),
    pipeline_id: Optional[int] = Query(None),
    assigned_to: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    filters = LeadFilter(stage=stage, pipeline_id=pipeline_id, assigned_to=assigned_to, search=search)
    total, items = await crm_service.get_leads(db, current_user.tenant_id, filters, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/leads", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(
    data: LeadCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.create_lead(db, current_user.tenant_id, data)


@router.get("/leads/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.get_lead(db, lead_id, current_user.tenant_id)


@router.put("/leads/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: int,
    data: LeadUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.update_lead(db, lead_id, current_user.tenant_id, data)


@router.delete("/leads/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(
    lead_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await crm_service.delete_lead(db, lead_id, current_user.tenant_id)


@router.get("/leads/{lead_id}/activities", response_model=PaginatedResponse[ActivityResponse])
async def list_lead_activities(
    lead_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await crm_service.get_activities(db, current_user.tenant_id, lead_id=lead_id, skip=skip, limit=limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


# ── Pipelines ─────────────────────────────────────────────────────────────────

@router.get("/pipelines", response_model=PaginatedResponse[PipelineResponse])
async def list_pipelines(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await crm_service.get_pipelines(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/pipelines", response_model=PipelineResponse, status_code=status.HTTP_201_CREATED)
async def create_pipeline(
    data: PipelineCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.create_pipeline(db, current_user.tenant_id, data)


@router.get("/pipelines/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(
    pipeline_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.get_pipeline(db, pipeline_id, current_user.tenant_id)


@router.put("/pipelines/{pipeline_id}", response_model=PipelineResponse)
async def update_pipeline(
    pipeline_id: int,
    data: PipelineUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.update_pipeline(db, pipeline_id, current_user.tenant_id, data)


@router.delete("/pipelines/{pipeline_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pipeline(
    pipeline_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await crm_service.delete_pipeline(db, pipeline_id, current_user.tenant_id)


@router.get("/pipelines/{pipeline_id}/summary", response_model=PipelineSummary)
async def pipeline_summary(
    pipeline_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.get_pipeline_summary(db, current_user.tenant_id, pipeline_id)


# ── Activities ────────────────────────────────────────────────────────────────

@router.get("/activities", response_model=PaginatedResponse[ActivityResponse])
async def list_activities(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    contact_id: Optional[int] = Query(None),
    lead_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await crm_service.get_activities(db, current_user.tenant_id, contact_id=contact_id, lead_id=lead_id, skip=skip, limit=limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/activities", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
async def create_activity(
    data: ActivityCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.create_activity(db, current_user.tenant_id, data)


@router.get("/activities/{activity_id}", response_model=ActivityResponse)
async def get_activity(
    activity_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.get_activity(db, activity_id, current_user.tenant_id)


@router.put("/activities/{activity_id}", response_model=ActivityResponse)
async def update_activity(
    activity_id: int,
    data: ActivityUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.update_activity(db, activity_id, current_user.tenant_id, data)


@router.delete("/activities/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_activity(
    activity_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await crm_service.delete_activity(db, activity_id, current_user.tenant_id)


@router.put("/activities/{activity_id}/done", response_model=ActivityResponse)
async def mark_activity_done(
    activity_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await crm_service.mark_activity_done(db, activity_id, current_user.tenant_id)
