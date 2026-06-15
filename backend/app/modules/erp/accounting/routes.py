from typing import List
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
    TrialBalanceLine,
)
from app.modules.erp.accounting.service import accounting_service

router = APIRouter(prefix="/accounting", tags=["Accounting"])


# --- Accounts ---
@router.get("/accounts", response_model=List[AccountResponse])
async def list_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    return await accounting_service.get_accounts(db, current_user.tenant_id, skip, limit)


@router.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(data: AccountCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.create_account(db, current_user.tenant_id, data)


@router.get("/accounts/{account_id}", response_model=AccountResponse)
async def get_account(account_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.get_account(db, current_user.tenant_id, account_id)


@router.put("/accounts/{account_id}", response_model=AccountResponse)
async def update_account(account_id: int, data: AccountUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.update_account(db, current_user.tenant_id, account_id, data)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(account_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await accounting_service.delete_account(db, current_user.tenant_id, account_id)


# --- Journals ---
@router.get("/journals", response_model=List[JournalResponse])
async def list_journals(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.get_journals(db, current_user.tenant_id)


@router.post("/journals", response_model=JournalResponse, status_code=status.HTTP_201_CREATED)
async def create_journal(data: JournalCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.create_journal(db, current_user.tenant_id, data)


@router.get("/journals/{journal_id}", response_model=JournalResponse)
async def get_journal(journal_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.get_journal(db, current_user.tenant_id, journal_id)


@router.put("/journals/{journal_id}", response_model=JournalResponse)
async def update_journal(journal_id: int, data: JournalUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.update_journal(db, current_user.tenant_id, journal_id, data)


@router.delete("/journals/{journal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_journal(journal_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await accounting_service.delete_journal(db, current_user.tenant_id, journal_id)


# --- Journal Entries ---
@router.get("/journal-entries", response_model=List[JournalEntryResponse])
async def list_journal_entries(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    entries = await accounting_service.get_journal_entries(db, current_user.tenant_id, skip, limit)
    return [JournalEntryResponse.model_validate(e) for e in entries]


@router.post("/journal-entries", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
async def create_journal_entry(data: JournalEntryCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    entry = await accounting_service.create_journal_entry(db, current_user.tenant_id, data)
    return JournalEntryResponse.model_validate(entry)


@router.get("/journal-entries/{entry_id}", response_model=JournalEntryResponse)
async def get_journal_entry(entry_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    entry = await accounting_service.get_journal_entry(db, current_user.tenant_id, entry_id)
    return JournalEntryResponse.model_validate(entry)


@router.put("/journal-entries/{entry_id}", response_model=JournalEntryResponse)
async def update_journal_entry(entry_id: int, data: JournalEntryUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    entry = await accounting_service.update_journal_entry(db, current_user.tenant_id, entry_id, data)
    return JournalEntryResponse.model_validate(entry)


@router.post("/journal-entries/{entry_id}/post", response_model=JournalEntryResponse)
async def post_journal_entry(entry_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    entry = await accounting_service.post_journal_entry(db, current_user.tenant_id, entry_id)
    return JournalEntryResponse.model_validate(entry)


# --- Taxes ---
@router.get("/taxes", response_model=List[TaxResponse])
async def list_taxes(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.get_taxes(db, current_user.tenant_id)


@router.post("/taxes", response_model=TaxResponse, status_code=status.HTTP_201_CREATED)
async def create_tax(data: TaxCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.create_tax(db, current_user.tenant_id, data)


@router.get("/taxes/{tax_id}", response_model=TaxResponse)
async def get_tax(tax_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.get_tax(db, current_user.tenant_id, tax_id)


@router.put("/taxes/{tax_id}", response_model=TaxResponse)
async def update_tax(tax_id: int, data: TaxUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.update_tax(db, current_user.tenant_id, tax_id, data)


@router.delete("/taxes/{tax_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tax(tax_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await accounting_service.delete_tax(db, current_user.tenant_id, tax_id)


# --- Invoices ---
@router.get("/invoices", response_model=List[InvoiceResponse])
async def list_invoices(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    invoices = await accounting_service.get_invoices(db, current_user.tenant_id, skip, limit)
    return [InvoiceResponse.model_validate(i) for i in invoices]


@router.post("/invoices", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(data: InvoiceCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    invoice = await accounting_service.create_invoice(db, current_user.tenant_id, data)
    return InvoiceResponse.model_validate(invoice)


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(invoice_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    invoice = await accounting_service.get_invoice(db, current_user.tenant_id, invoice_id)
    return InvoiceResponse.model_validate(invoice)


@router.put("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(invoice_id: int, data: InvoiceUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    invoice = await accounting_service.update_invoice(db, current_user.tenant_id, invoice_id, data)
    return InvoiceResponse.model_validate(invoice)


@router.post("/invoices/{invoice_id}/send", response_model=InvoiceResponse)
async def send_invoice(invoice_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    invoice = await accounting_service.send_invoice(db, current_user.tenant_id, invoice_id)
    return InvoiceResponse.model_validate(invoice)


@router.post("/invoices/{invoice_id}/pay", response_model=InvoiceResponse)
async def pay_invoice(invoice_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    invoice = await accounting_service.pay_invoice(db, current_user.tenant_id, invoice_id)
    return InvoiceResponse.model_validate(invoice)


# --- Trial Balance ---
@router.get("/trial-balance", response_model=List[TrialBalanceLine])
async def trial_balance(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await accounting_service.get_trial_balance(db, current_user.tenant_id)
