import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, Numeric, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class AccountType(str, enum.Enum):
    asset = "asset"
    liability = "liability"
    equity = "equity"
    income = "income"
    expense = "expense"


class JournalType(str, enum.Enum):
    sales = "sales"
    purchase = "purchase"
    cash = "cash"
    bank = "bank"
    general = "general"


class EntryState(str, enum.Enum):
    draft = "draft"
    posted = "posted"
    cancelled = "cancelled"


class InvoiceType(str, enum.Enum):
    invoice = "invoice"
    bill = "bill"
    credit_note = "credit_note"


class InvoiceState(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    paid = "paid"
    overdue = "overdue"
    cancelled = "cancelled"


class TaxType(str, enum.Enum):
    percentage = "percentage"
    fixed = "fixed"


class TaxAppliesTo(str, enum.Enum):
    product = "product"
    service = "service"
    both = "both"


class Account(Base, TimestampMixin):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(SAEnum(AccountType), nullable=False)
    parent_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    description = Column(Text, nullable=True)
    currency = Column(String(10), default="USD")
    reconcile = Column(Boolean, default=False)

    parent = relationship("Account", remote_side=[id], backref="children")
    journal_lines = relationship("JournalEntryLine", back_populates="account")


class Journal(Base, TimestampMixin):
    __tablename__ = "journals"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    type = Column(SAEnum(JournalType), nullable=False)
    code = Column(String(20), nullable=False)
    default_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    currency = Column(String(10), default="USD")

    entries = relationship("JournalEntry", back_populates="journal")


class JournalEntry(Base, TimestampMixin):
    __tablename__ = "journal_entries"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    journal_id = Column(Integer, ForeignKey("journals.id"), nullable=False)
    name = Column(String(100), nullable=True)
    date = Column(DateTime(timezone=True), nullable=False)
    state = Column(SAEnum(EntryState), default=EntryState.draft, nullable=False)
    memo = Column(Text, nullable=True)
    total_debit = Column(Numeric(15, 2), default=0)
    total_credit = Column(Numeric(15, 2), default=0)
    reference = Column(String(255), nullable=True)

    journal = relationship("Journal", back_populates="entries")
    lines = relationship("JournalEntryLine", back_populates="entry", cascade="all, delete-orphan")


class JournalEntryLine(Base):
    __tablename__ = "journal_entry_lines"

    id = Column(Integer, primary_key=True, index=True)
    entry_id = Column(Integer, ForeignKey("journal_entries.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    name = Column(String(255), nullable=True)
    debit = Column(Numeric(15, 2), default=0, nullable=False)
    credit = Column(Numeric(15, 2), default=0, nullable=False)
    partner_id = Column(Integer, nullable=True)
    currency = Column(String(10), default="USD")

    entry = relationship("JournalEntry", back_populates="lines")
    account = relationship("Account", back_populates="journal_lines")


class Tax(Base, TimestampMixin):
    __tablename__ = "taxes"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    type = Column(SAEnum(TaxType), default=TaxType.percentage, nullable=False)
    rate = Column(Numeric(10, 4), nullable=False)
    applies_to = Column(SAEnum(TaxAppliesTo), default=TaxAppliesTo.both, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    description = Column(Text, nullable=True)


class Invoice(Base, TimestampMixin):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    number = Column(String(50), nullable=True, index=True)
    type = Column(SAEnum(InvoiceType), nullable=False)
    state = Column(SAEnum(InvoiceState), default=InvoiceState.draft, nullable=False)
    partner_id = Column(Integer, nullable=True)
    partner_name = Column(String(255), nullable=True)
    date = Column(DateTime(timezone=True), nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    journal_id = Column(Integer, ForeignKey("journals.id"), nullable=True)
    currency = Column(String(10), default="USD")
    subtotal = Column(Numeric(15, 2), default=0)
    tax_amount = Column(Numeric(15, 2), default=0)
    total = Column(Numeric(15, 2), default=0)
    paid_amount = Column(Numeric(15, 2), default=0)
    notes = Column(Text, nullable=True)
    payment_journal_entry_id = Column(Integer, ForeignKey("journal_entries.id"), nullable=True)

    lines = relationship("InvoiceLine", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    product_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=False)
    quantity = Column(Numeric(15, 4), default=1, nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    discount = Column(Numeric(5, 2), default=0)
    tax_id = Column(Integer, ForeignKey("taxes.id"), nullable=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    subtotal = Column(Numeric(15, 2), default=0)

    invoice = relationship("Invoice", back_populates="lines")
    tax = relationship("Tax")
