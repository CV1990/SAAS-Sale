from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime
from decimal import Decimal
from app.modules.erp.accounting.models import (
    AccountType, JournalType, EntryState, InvoiceType, InvoiceState, TaxType, TaxAppliesTo
)


# Account schemas
class AccountCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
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


# Journal schemas
class JournalCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: JournalType
    code: str = Field(..., min_length=1, max_length=20)
    default_account_id: Optional[int] = None
    currency: str = "USD"


class JournalUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[JournalType] = None
    code: Optional[str] = None
    default_account_id: Optional[int] = None
    currency: Optional[str] = None


class JournalResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    type: JournalType
    code: str
    default_account_id: Optional[int] = None
    currency: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Journal Entry Line schemas
class JournalEntryLineCreate(BaseModel):
    account_id: int
    name: Optional[str] = None
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    partner_id: Optional[int] = None
    currency: str = "USD"


class JournalEntryLineResponse(BaseModel):
    id: int
    entry_id: int
    account_id: int
    name: Optional[str] = None
    debit: Decimal
    credit: Decimal
    partner_id: Optional[int] = None
    currency: str

    model_config = {"from_attributes": True}


# Journal Entry schemas
class JournalEntryCreate(BaseModel):
    journal_id: int
    name: Optional[str] = None
    date: datetime
    memo: Optional[str] = None
    reference: Optional[str] = None
    lines: List[JournalEntryLineCreate] = []


class JournalEntryUpdate(BaseModel):
    journal_id: Optional[int] = None
    name: Optional[str] = None
    date: Optional[datetime] = None
    memo: Optional[str] = None
    reference: Optional[str] = None


class JournalEntryResponse(BaseModel):
    id: int
    tenant_id: int
    journal_id: int
    name: Optional[str] = None
    date: datetime
    state: EntryState
    memo: Optional[str] = None
    total_debit: Decimal
    total_credit: Decimal
    reference: Optional[str] = None
    lines: List[JournalEntryLineResponse] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Tax schemas
class TaxCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: TaxType = TaxType.percentage
    rate: Decimal = Field(..., ge=0)
    applies_to: TaxAppliesTo = TaxAppliesTo.both
    account_id: Optional[int] = None
    description: Optional[str] = None


class TaxUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[TaxType] = None
    rate: Optional[Decimal] = None
    applies_to: Optional[TaxAppliesTo] = None
    account_id: Optional[int] = None
    description: Optional[str] = None


class TaxResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    type: TaxType
    rate: Decimal
    applies_to: TaxAppliesTo
    account_id: Optional[int] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Invoice Line schemas
class InvoiceLineCreate(BaseModel):
    product_id: Optional[int] = None
    description: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal
    discount: Decimal = Decimal("0")
    tax_id: Optional[int] = None
    account_id: Optional[int] = None


class InvoiceLineResponse(BaseModel):
    id: int
    invoice_id: int
    product_id: Optional[int] = None
    description: str
    quantity: Decimal
    unit_price: Decimal
    discount: Decimal
    tax_id: Optional[int] = None
    account_id: Optional[int] = None
    subtotal: Decimal

    model_config = {"from_attributes": True}


# Invoice schemas
class InvoiceCreate(BaseModel):
    type: InvoiceType
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    journal_id: Optional[int] = None
    currency: str = "USD"
    notes: Optional[str] = None
    lines: List[InvoiceLineCreate] = []


class InvoiceUpdate(BaseModel):
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    journal_id: Optional[int] = None
    currency: Optional[str] = None
    notes: Optional[str] = None


class InvoiceResponse(BaseModel):
    id: int
    tenant_id: int
    number: Optional[str] = None
    type: InvoiceType
    state: InvoiceState
    partner_id: Optional[int] = None
    partner_name: Optional[str] = None
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    journal_id: Optional[int] = None
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    paid_amount: Decimal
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
