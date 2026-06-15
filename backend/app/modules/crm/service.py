from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from fastapi import HTTPException, status

from app.modules.crm.models import Contact, Lead, Pipeline, Activity, LeadStage
from app.modules.crm.schemas import (
    ContactCreate, ContactUpdate, ContactFilter,
    LeadCreate, LeadUpdate, LeadFilter,
    PipelineCreate, PipelineUpdate,
    ActivityCreate, ActivityUpdate,
    PipelineSummary, LeadResponse,
)


class CRMService:

    # --- Contacts ---
    async def get_contacts(
        self, db: AsyncSession, tenant_id: int,
        filters: Optional[ContactFilter] = None,
        skip: int = 0, limit: int = 100
    ) -> tuple[List[Contact], int]:
        q = select(Contact).where(Contact.tenant_id == tenant_id)
        if filters:
            if filters.type:
                q = q.where(Contact.type == filters.type)
            if filters.status:
                q = q.where(Contact.status == filters.status)
            if filters.assigned_to:
                q = q.where(Contact.assigned_to == filters.assigned_to)
            if filters.region:
                q = q.where(Contact.region == filters.region)
            if filters.search:
                search = f"%{filters.search}%"
                q = q.where(or_(
                    Contact.name.ilike(search),
                    Contact.email.ilike(search),
                    Contact.company_name.ilike(search),
                ))
        count_q = select(func.count()).select_from(q.subquery())
        total_result = await db.execute(count_q)
        total = total_result.scalar_one()
        q = q.offset(skip).limit(limit)
        result = await db.execute(q)
        return result.scalars().all(), total

    async def get_contact(self, db: AsyncSession, tenant_id: int, contact_id: int) -> Contact:
        result = await db.execute(select(Contact).where(Contact.id == contact_id, Contact.tenant_id == tenant_id))
        contact = result.scalar_one_or_none()
        if not contact:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
        return contact

    async def create_contact(self, db: AsyncSession, tenant_id: int, data: ContactCreate) -> Contact:
        contact = Contact(tenant_id=tenant_id, **data.model_dump())
        db.add(contact)
        await db.flush()
        await db.refresh(contact)
        return contact

    async def update_contact(self, db: AsyncSession, tenant_id: int, contact_id: int, data: ContactUpdate) -> Contact:
        contact = await self.get_contact(db, tenant_id, contact_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(contact, k, v)
        await db.flush()
        await db.refresh(contact)
        return contact

    async def delete_contact(self, db: AsyncSession, tenant_id: int, contact_id: int) -> None:
        contact = await self.get_contact(db, tenant_id, contact_id)
        contact.is_active = False
        await db.flush()

    # --- Leads ---
    async def get_leads(
        self, db: AsyncSession, tenant_id: int,
        filters: Optional[LeadFilter] = None,
        skip: int = 0, limit: int = 100
    ) -> tuple[List[Lead], int]:
        q = select(Lead).where(Lead.tenant_id == tenant_id)
        if filters:
            if filters.stage:
                q = q.where(Lead.stage == filters.stage)
            if filters.pipeline_id:
                q = q.where(Lead.pipeline_id == filters.pipeline_id)
            if filters.assigned_to:
                q = q.where(Lead.assigned_to == filters.assigned_to)
            if filters.search:
                search = f"%{filters.search}%"
                q = q.where(Lead.title.ilike(search))
        count_q = select(func.count()).select_from(q.subquery())
        total_result = await db.execute(count_q)
        total = total_result.scalar_one()
        q = q.offset(skip).limit(limit)
        result = await db.execute(q)
        return result.scalars().all(), total

    async def get_lead(self, db: AsyncSession, tenant_id: int, lead_id: int) -> Lead:
        result = await db.execute(select(Lead).where(Lead.id == lead_id, Lead.tenant_id == tenant_id))
        lead = result.scalar_one_or_none()
        if not lead:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
        return lead

    async def create_lead(self, db: AsyncSession, tenant_id: int, data: LeadCreate) -> Lead:
        lead = Lead(tenant_id=tenant_id, **data.model_dump())
        db.add(lead)
        await db.flush()
        await db.refresh(lead)
        return lead

    async def update_lead(self, db: AsyncSession, tenant_id: int, lead_id: int, data: LeadUpdate) -> Lead:
        lead = await self.get_lead(db, tenant_id, lead_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(lead, k, v)
        await db.flush()
        await db.refresh(lead)
        return lead

    async def delete_lead(self, db: AsyncSession, tenant_id: int, lead_id: int) -> None:
        lead = await self.get_lead(db, tenant_id, lead_id)
        lead.is_active = False
        await db.flush()

    async def get_lead_activities(self, db: AsyncSession, tenant_id: int, lead_id: int) -> List[Activity]:
        result = await db.execute(
            select(Activity).where(Activity.lead_id == lead_id, Activity.tenant_id == tenant_id)
        )
        return result.scalars().all()

    # --- Pipelines ---
    async def get_pipelines(self, db: AsyncSession, tenant_id: int) -> List[Pipeline]:
        result = await db.execute(select(Pipeline).where(Pipeline.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_pipeline(self, db: AsyncSession, tenant_id: int, pipeline_id: int) -> Pipeline:
        result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id, Pipeline.tenant_id == tenant_id))
        pipeline = result.scalar_one_or_none()
        if not pipeline:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pipeline not found")
        return pipeline

    async def create_pipeline(self, db: AsyncSession, tenant_id: int, data: PipelineCreate) -> Pipeline:
        pipeline = Pipeline(tenant_id=tenant_id, **data.model_dump())
        db.add(pipeline)
        await db.flush()
        await db.refresh(pipeline)
        return pipeline

    async def update_pipeline(self, db: AsyncSession, tenant_id: int, pipeline_id: int, data: PipelineUpdate) -> Pipeline:
        pipeline = await self.get_pipeline(db, tenant_id, pipeline_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(pipeline, k, v)
        await db.flush()
        await db.refresh(pipeline)
        return pipeline

    async def delete_pipeline(self, db: AsyncSession, tenant_id: int, pipeline_id: int) -> None:
        pipeline = await self.get_pipeline(db, tenant_id, pipeline_id)
        pipeline.is_active = False
        await db.flush()

    async def get_pipeline_summary(self, db: AsyncSession, tenant_id: int, pipeline_id: int) -> List[Dict[str, Any]]:
        pipeline = await self.get_pipeline(db, tenant_id, pipeline_id)
        stages = [s.value for s in LeadStage]
        summary = []
        for stage_name in stages:
            result = await db.execute(
                select(Lead).where(
                    Lead.pipeline_id == pipeline_id,
                    Lead.tenant_id == tenant_id,
                    Lead.stage == stage_name,
                )
            )
            leads = result.scalars().all()
            total_value = sum(float(l.expected_value or 0) for l in leads)
            summary.append({
                "stage": stage_name,
                "count": len(leads),
                "total_value": total_value,
                "leads": [LeadResponse.model_validate(l) for l in leads],
            })
        return summary

    # --- Activities ---
    async def get_activities(
        self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100
    ) -> tuple[List[Activity], int]:
        q = select(Activity).where(Activity.tenant_id == tenant_id)
        count_q = select(func.count()).select_from(q.subquery())
        total = (await db.execute(count_q)).scalar_one()
        result = await db.execute(q.offset(skip).limit(limit))
        return result.scalars().all(), total

    async def get_activity(self, db: AsyncSession, tenant_id: int, activity_id: int) -> Activity:
        result = await db.execute(select(Activity).where(Activity.id == activity_id, Activity.tenant_id == tenant_id))
        activity = result.scalar_one_or_none()
        if not activity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
        return activity

    async def create_activity(self, db: AsyncSession, tenant_id: int, data: ActivityCreate) -> Activity:
        activity = Activity(tenant_id=tenant_id, **data.model_dump())
        db.add(activity)
        await db.flush()
        await db.refresh(activity)
        return activity

    async def update_activity(self, db: AsyncSession, tenant_id: int, activity_id: int, data: ActivityUpdate) -> Activity:
        activity = await self.get_activity(db, tenant_id, activity_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(activity, k, v)
        await db.flush()
        await db.refresh(activity)
        return activity

    async def delete_activity(self, db: AsyncSession, tenant_id: int, activity_id: int) -> None:
        activity = await self.get_activity(db, tenant_id, activity_id)
        activity.is_active = False
        await db.flush()

    async def mark_activity_done(self, db: AsyncSession, tenant_id: int, activity_id: int) -> Activity:
        activity = await self.get_activity(db, tenant_id, activity_id)
        activity.done_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(activity)
        return activity


crm_service = CRMService()
