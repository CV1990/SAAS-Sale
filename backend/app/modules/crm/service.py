from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from fastapi import HTTPException, status
from app.modules.crm.models import Contact, Lead, Pipeline, Activity, LeadStage
from app.modules.crm.schemas import (
    ContactCreate, ContactUpdate, ContactFilter,
    LeadCreate, LeadUpdate, LeadFilter,
    PipelineCreate, PipelineUpdate, PipelineSummary, PipelineStageSummary,
    ActivityCreate, ActivityUpdate,
)


class CRMService:
    # ── Contacts ────────────────────────────────────────────────────────────────

    async def get_contacts(
        self,
        db: AsyncSession,
        tenant_id: int,
        filters: Optional[ContactFilter] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[int, List[Contact]]:
        query = select(Contact).where(Contact.tenant_id == tenant_id)
        if filters:
            if filters.type:
                query = query.where(Contact.type == filters.type)
            if filters.status:
                query = query.where(Contact.status == filters.status)
            if filters.assigned_to:
                query = query.where(Contact.assigned_to == filters.assigned_to)
            if filters.region:
                query = query.where(Contact.region == filters.region)
            if filters.search:
                term = f"%{filters.search}%"
                query = query.where(
                    or_(
                        Contact.name.ilike(term),
                        Contact.email.ilike(term),
                        Contact.company_name.ilike(term),
                    )
                )
        count_result = await db.execute(select(func.count()).select_from(query.subquery()))
        total = count_result.scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Contact.created_at.desc()))
        return total, list(result.scalars().all())

    async def get_contact(self, db: AsyncSession, contact_id: int, tenant_id: int) -> Contact:
        result = await db.execute(
            select(Contact).where(Contact.id == contact_id, Contact.tenant_id == tenant_id)
        )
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

    async def update_contact(
        self, db: AsyncSession, contact_id: int, tenant_id: int, data: ContactUpdate
    ) -> Contact:
        contact = await self.get_contact(db, contact_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(contact, field, value)
        db.add(contact)
        await db.flush()
        await db.refresh(contact)
        return contact

    async def delete_contact(self, db: AsyncSession, contact_id: int, tenant_id: int) -> None:
        contact = await self.get_contact(db, contact_id, tenant_id)
        contact.is_active = False
        db.add(contact)
        await db.flush()

    # ── Leads ───────────────────────────────────────────────────────────────────

    async def get_leads(
        self,
        db: AsyncSession,
        tenant_id: int,
        filters: Optional[LeadFilter] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[int, List[Lead]]:
        query = select(Lead).where(Lead.tenant_id == tenant_id)
        if filters:
            if filters.stage:
                query = query.where(Lead.stage == filters.stage)
            if filters.pipeline_id:
                query = query.where(Lead.pipeline_id == filters.pipeline_id)
            if filters.assigned_to:
                query = query.where(Lead.assigned_to == filters.assigned_to)
            if filters.search:
                term = f"%{filters.search}%"
                query = query.where(Lead.title.ilike(term))
        count_result = await db.execute(select(func.count()).select_from(query.subquery()))
        total = count_result.scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Lead.created_at.desc()))
        return total, list(result.scalars().all())

    async def get_lead(self, db: AsyncSession, lead_id: int, tenant_id: int) -> Lead:
        result = await db.execute(
            select(Lead).where(Lead.id == lead_id, Lead.tenant_id == tenant_id)
        )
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

    async def update_lead(
        self, db: AsyncSession, lead_id: int, tenant_id: int, data: LeadUpdate
    ) -> Lead:
        lead = await self.get_lead(db, lead_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(lead, field, value)
        db.add(lead)
        await db.flush()
        await db.refresh(lead)
        return lead

    async def delete_lead(self, db: AsyncSession, lead_id: int, tenant_id: int) -> None:
        lead = await self.get_lead(db, lead_id, tenant_id)
        lead.is_active = False
        db.add(lead)
        await db.flush()

    # ── Pipelines ────────────────────────────────────────────────────────────────

    async def get_pipelines(
        self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 50
    ) -> Tuple[int, List[Pipeline]]:
        query = select(Pipeline).where(Pipeline.tenant_id == tenant_id)
        count_result = await db.execute(select(func.count()).select_from(query.subquery()))
        total = count_result.scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return total, list(result.scalars().all())

    async def get_pipeline(self, db: AsyncSession, pipeline_id: int, tenant_id: int) -> Pipeline:
        result = await db.execute(
            select(Pipeline).where(Pipeline.id == pipeline_id, Pipeline.tenant_id == tenant_id)
        )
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

    async def update_pipeline(
        self, db: AsyncSession, pipeline_id: int, tenant_id: int, data: PipelineUpdate
    ) -> Pipeline:
        pipeline = await self.get_pipeline(db, pipeline_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(pipeline, field, value)
        db.add(pipeline)
        await db.flush()
        await db.refresh(pipeline)
        return pipeline

    async def delete_pipeline(self, db: AsyncSession, pipeline_id: int, tenant_id: int) -> None:
        pipeline = await self.get_pipeline(db, pipeline_id, tenant_id)
        pipeline.is_active = False
        db.add(pipeline)
        await db.flush()

    async def get_pipeline_summary(
        self, db: AsyncSession, tenant_id: int, pipeline_id: int
    ) -> PipelineSummary:
        pipeline = await self.get_pipeline(db, pipeline_id, tenant_id)
        result = await db.execute(
            select(
                Lead.stage,
                func.count(Lead.id).label("count"),
                func.coalesce(func.sum(Lead.expected_value), 0).label("total_value"),
            )
            .where(Lead.pipeline_id == pipeline_id, Lead.tenant_id == tenant_id)
            .group_by(Lead.stage)
        )
        rows = result.all()
        stage_summaries = [
            PipelineStageSummary(
                stage=row.stage.value if hasattr(row.stage, "value") else str(row.stage),
                count=row.count,
                total_value=Decimal(str(row.total_value)),
            )
            for row in rows
        ]
        total_leads = sum(s.count for s in stage_summaries)
        total_value = sum(s.total_value for s in stage_summaries)
        return PipelineSummary(
            pipeline_id=pipeline_id,
            pipeline_name=pipeline.name,
            stages=stage_summaries,
            total_leads=total_leads,
            total_value=total_value,
        )

    # ── Activities ───────────────────────────────────────────────────────────────

    async def get_activities(
        self,
        db: AsyncSession,
        tenant_id: int,
        contact_id: Optional[int] = None,
        lead_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[int, List[Activity]]:
        query = select(Activity).where(Activity.tenant_id == tenant_id)
        if contact_id:
            query = query.where(Activity.contact_id == contact_id)
        if lead_id:
            query = query.where(Activity.lead_id == lead_id)
        count_result = await db.execute(select(func.count()).select_from(query.subquery()))
        total = count_result.scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Activity.due_date.desc()))
        return total, list(result.scalars().all())

    async def get_activity(self, db: AsyncSession, activity_id: int, tenant_id: int) -> Activity:
        result = await db.execute(
            select(Activity).where(Activity.id == activity_id, Activity.tenant_id == tenant_id)
        )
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

    async def update_activity(
        self, db: AsyncSession, activity_id: int, tenant_id: int, data: ActivityUpdate
    ) -> Activity:
        activity = await self.get_activity(db, activity_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(activity, field, value)
        db.add(activity)
        await db.flush()
        await db.refresh(activity)
        return activity

    async def mark_activity_done(self, db: AsyncSession, activity_id: int, tenant_id: int) -> Activity:
        activity = await self.get_activity(db, activity_id, tenant_id)
        activity.done_at = datetime.now(timezone.utc)
        db.add(activity)
        await db.flush()
        await db.refresh(activity)
        return activity

    async def delete_activity(self, db: AsyncSession, activity_id: int, tenant_id: int) -> None:
        activity = await self.get_activity(db, activity_id, tenant_id)
        activity.is_active = False
        db.add(activity)
        await db.flush()


crm_service = CRMService()
