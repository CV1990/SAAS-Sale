from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.erp.accounting.schemas import (
    AccountCreate, AccountUpdate, AccountResponse,
    JournalCreate, JournalUpdate, JournalResponse,
    JournalEntryCreate, JournalEntryUpdate, JournalEntryResponse,
    TaxCreate, TaxUpdate, TaxResponse,
    InvoiceCreate, InvoiceUpdate, InvoiceResponse,
    TrialBalanceResponse,
)
from app.modules.erp.accounting.service import accounting_service
from app.modules.crm.schemas import PaginatedResponse

router = APIRouter(prefix="/accounting", tags=["accounting"])


# ── Accounts ─────────────────────────────────────────────────────────────────

@router.get("/accounts", response_model=PaginatedResponse[AccountResponse])
async def list_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await accounting_service.get_accounts(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    data: AccountCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.create_account(db, current_user.tenant_id, data)


@router.get("/accounts/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.get_account(db, account_id, current_user.tenant_id)


@router.put("/accounts/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: int,
    data: AccountUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.update_account(db, account_id, current_user.tenant_id, data)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await accounting_service.delete_account(db, account_id, current_user.tenant_id)


# ── Journals ─────────────────────────────────────────────────────────────────

@router.get("/journals", response_model=PaginatedResponse[JournalResponse])
async def list_journals(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await accounting_service.get_journals(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/journals", response_model=JournalResponse, status_code=status.HTTP_201_CREATED)
async def create_journal(
    data: JournalCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.create_journal(db, current_user.tenant_id, data)


@router.get("/journals/{journal_id}", response_model=JournalResponse)
async def get_journal(
    journal_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.get_journal(db, journal_id, current_user.tenant_id)


@router.put("/journals/{journal_id}", response_model=JournalResponse)
async def update_journal(
    journal_id: int,
    data: JournalUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.update_journal(db, journal_id, current_user.tenant_id, data)


@router.delete("/journals/{journal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_journal(
    journal_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await accounting_service.delete_journal(db, journal_id, current_user.tenant_id)


# ── Journal Entries ───────────────────────────────────────────────────────────

@router.get("/journal-entries", response_model=PaginatedResponse[JournalEntryResponse])
async def list_journal_entries(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await accounting_service.get_journal_entries(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/journal-entries", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
async def create_journal_entry(
    data: JournalEntryCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.create_journal_entry(db, current_user.tenant_id, data)


@router.get("/journal-entries/{entry_id}", response_model=JournalEntryResponse)
async def get_journal_entry(
    entry_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.get_journal_entry(db, entry_id, current_user.tenant_id)


@router.put("/journal-entries/{entry_id}", response_model=JournalEntryResponse)
async def update_journal_entry(
    entry_id: int,
    data: JournalEntryUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.update_journal_entry(db, entry_id, current_user.tenant_id, data)


@router.post("/journal-entries/{entry_id}/post", response_model=JournalEntryResponse)
async def post_journal_entry(
    entry_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.post_journal_entry(db, entry_id, current_user.tenant_id)


# ── Taxes ─────────────────────────────────────────────────────────────────────

@router.get("/taxes", response_model=PaginatedResponse[TaxResponse])
async def list_taxes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await accounting_service.get_taxes(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/taxes", response_model=TaxResponse, status_code=status.HTTP_201_CREATED)
async def create_tax(
    data: TaxCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.create_tax(db, current_user.tenant_id, data)


@router.get("/taxes/{tax_id}", response_model=TaxResponse)
async def get_tax(
    tax_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.get_tax(db, tax_id, current_user.tenant_id)


@router.put("/taxes/{tax_id}", response_model=TaxResponse)
async def update_tax(
    tax_id: int,
    data: TaxUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.update_tax(db, tax_id, current_user.tenant_id, data)


@router.delete("/taxes/{tax_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tax(
    tax_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await accounting_service.delete_tax(db, tax_id, current_user.tenant_id)


# ── Invoices ──────────────────────────────────────────────────────────────────

@router.get("/invoices", response_model=PaginatedResponse[InvoiceResponse])
async def list_invoices(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await accounting_service.get_invoices(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/invoices", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    data: InvoiceCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.create_invoice(db, current_user.tenant_id, data)


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.get_invoice(db, invoice_id, current_user.tenant_id)


@router.put("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: int,
    data: InvoiceUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.update_invoice(db, invoice_id, current_user.tenant_id, data)


@router.post("/invoices/{invoice_id}/send", response_model=InvoiceResponse)
async def send_invoice(
    invoice_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.send_invoice(db, invoice_id, current_user.tenant_id)


@router.post("/invoices/{invoice_id}/pay", response_model=InvoiceResponse)
async def pay_invoice(
    invoice_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.pay_invoice(db, invoice_id, current_user.tenant_id)


@router.delete("/invoices/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_invoice(
    invoice_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await accounting_service.delete_invoice(db, invoice_id, current_user.tenant_id)


# ── Trial Balance ─────────────────────────────────────────────────────────────

@router.get("/trial-balance", response_model=TrialBalanceResponse)
async def trial_balance(
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accounting_service.get_trial_balance(db, current_user.tenant_id)
