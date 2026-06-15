from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.modules.erp.accounting.models import (
    AccountType, JournalType, EntryState, InvoiceType, InvoiceState, TaxType, TaxAppliesTo
)


# Account
class AccountCreate(BaseModel):
    code: str
    name: str
    type: AccountType
    parent_id: Optional[int] = None
    description: Optional[str] = None
    currency: str = "USD"
    reconcile: bool = False


class AccountUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    type: Optional[AccountType] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None
    currency: Optional[str] = None
    reconcile: Optional[bool] = None


class AccountResponse(BaseModel):
    id: int
    tenant_id: int
    code: str
    name: str
    type: AccountType
    parent_id: Optional[int] = None
    description: Optional[str] = None
    currency: str
    reconcile: bool
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Journal
class JournalCreate(BaseModel):
    name: str
    code: str
    type: JournalType
    default_account_id: Optional[int] = None
    sequence_prefix: str = "JRN"


class JournalUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    type: Optional[JournalType] = None
    default_account_id: Optional[int] = None
    sequence_prefix: Optional[str] = None


class JournalResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: str
    type: JournalType
    default_account_id: Optional[int] = None
    sequence_prefix: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Journal Entry Line
class JournalEntryLineCreate(BaseModel):
    account_id: int
    name: Optional[str] = None
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    partner_id: Optional[int] = None


class JournalEntryLineResponse(BaseModel):
    id: int
    entry_id: int
    account_id: int
    name: Optional[str] = None
    debit: Decimal
    credit: Decimal
    partner_id: Optional[int] = None

    model_config = {"from_attributes": True}


# Journal Entry
class JournalEntryCreate(BaseModel):
    journal_id: int
    date: datetime
    ref: Optional[str] = None
    notes: Optional[str] = None
    lines: List[JournalEntryLineCreate]


class JournalEntryUpdate(BaseModel):
    date: Optional[datetime] = None
    ref: Optional[str] = None
    notes: Optional[str] = None
    lines: Optional[List[JournalEntryLineCreate]] = None


class JournalEntryResponse(BaseModel):
    id: int
    tenant_id: int
    journal_id: int
    name: Optional[str] = None
    date: datetime
    state: EntryState
    total_debit: Decimal
    total_credit: Decimal
    ref: Optional[str] = None
    notes: Optional[str] = None
    lines: List[JournalEntryLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Tax
class TaxCreate(BaseModel):
    name: str
    type: TaxType = TaxType.percentage
    amount: Decimal
    applies_to: TaxAppliesTo = TaxAppliesTo.both
    account_id: Optional[int] = None
    description: Optional[str] = None


class TaxUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[TaxType] = None
    amount: Optional[Decimal] = None
    applies_to: Optional[TaxAppliesTo] = None
    account_id: Optional[int] = None
    description: Optional[str] = None


class TaxResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    type: TaxType
    amount: Decimal
    applies_to: TaxAppliesTo
    account_id: Optional[int] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Invoice Line
class InvoiceLineCreate(BaseModel):
    product_id: Optional[int] = None
    name: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal
    discount: Decimal = Decimal("0")
    tax_id: Optional[int] = None
    account_id: Optional[int] = None


class InvoiceLineResponse(BaseModel):
    id: int
    invoice_id: int
    product_id: Optional[int] = None
    name: str
    quantity: Decimal
    unit_price: Decimal
    discount: Decimal
    tax_id: Optional[int] = None
    subtotal: Decimal
    account_id: Optional[int] = None

    model_config = {"from_attributes": True}


# Invoice
class InvoiceCreate(BaseModel):
    type: InvoiceType = InvoiceType.invoice
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    journal_id: Optional[int] = None
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    currency: str = "USD"
    notes: Optional[str] = None
    lines: List[InvoiceLineCreate]


class InvoiceUpdate(BaseModel):
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    journal_id: Optional[int] = None
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    currency: Optional[str] = None
    notes: Optional[str] = None
    lines: Optional[List[InvoiceLineCreate]] = None


class InvoiceResponse(BaseModel):
    id: int
    tenant_id: int
    number: Optional[str] = None
    type: InvoiceType
    state: InvoiceState
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    journal_id: Optional[int] = None
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    amount_untaxed: Decimal
    amount_tax: Decimal
    amount_total: Decimal
    amount_paid: Decimal
    amount_residual: Decimal
    currency: str
    notes: Optional[str] = None
    lines: List[InvoiceLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TrialBalanceLine(BaseModel):
    account_id: int
    account_code: str
    account_name: str
    account_type: AccountType
    total_debit: Decimal
    total_credit: Decimal
    balance: Decimal


class TrialBalanceResponse(BaseModel):
    lines: List[TrialBalanceLine]
    total_debit: Decimal
    total_credit: Decimal
