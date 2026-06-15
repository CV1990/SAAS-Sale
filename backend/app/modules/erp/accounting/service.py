from typing import Optional, List
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status

from app.modules.erp.accounting.models import (
    Account, Journal, JournalEntry, JournalEntryLine, Tax, Invoice, InvoiceLine,
    EntryState, InvoiceState, InvoiceType
)
from app.modules.erp.accounting.schemas import (
    AccountCreate, AccountUpdate, JournalCreate, JournalUpdate,
    JournalEntryCreate, JournalEntryUpdate, TaxCreate, TaxUpdate,
    InvoiceCreate, InvoiceUpdate, TrialBalanceLine,
)


class AccountingService:

    # --- Accounts ---
    async def get_accounts(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Account]:
        result = await db.execute(
            select(Account).where(Account.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_account(self, db: AsyncSession, tenant_id: int, account_id: int) -> Account:
        result = await db.execute(select(Account).where(Account.id == account_id, Account.tenant_id == tenant_id))
        account = result.scalar_one_or_none()
        if not account:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
        return account

    async def create_account(self, db: AsyncSession, tenant_id: int, data: AccountCreate) -> Account:
        account = Account(tenant_id=tenant_id, **data.model_dump())
        db.add(account)
        await db.flush()
        await db.refresh(account)
        return account

    async def update_account(self, db: AsyncSession, tenant_id: int, account_id: int, data: AccountUpdate) -> Account:
        account = await self.get_account(db, tenant_id, account_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(account, k, v)
        await db.flush()
        await db.refresh(account)
        return account

    async def delete_account(self, db: AsyncSession, tenant_id: int, account_id: int) -> None:
        account = await self.get_account(db, tenant_id, account_id)
        account.is_active = False
        await db.flush()

    # --- Journals ---
    async def get_journals(self, db: AsyncSession, tenant_id: int) -> List[Journal]:
        result = await db.execute(select(Journal).where(Journal.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_journal(self, db: AsyncSession, tenant_id: int, journal_id: int) -> Journal:
        result = await db.execute(select(Journal).where(Journal.id == journal_id, Journal.tenant_id == tenant_id))
        journal = result.scalar_one_or_none()
        if not journal:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal not found")
        return journal

    async def create_journal(self, db: AsyncSession, tenant_id: int, data: JournalCreate) -> Journal:
        journal = Journal(tenant_id=tenant_id, **data.model_dump())
        db.add(journal)
        await db.flush()
        await db.refresh(journal)
        return journal

    async def update_journal(self, db: AsyncSession, tenant_id: int, journal_id: int, data: JournalUpdate) -> Journal:
        journal = await self.get_journal(db, tenant_id, journal_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(journal, k, v)
        await db.flush()
        await db.refresh(journal)
        return journal

    async def delete_journal(self, db: AsyncSession, tenant_id: int, journal_id: int) -> None:
        journal = await self.get_journal(db, tenant_id, journal_id)
        journal.is_active = False
        await db.flush()

    # --- Journal Entries ---
    async def get_journal_entries(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[JournalEntry]:
        result = await db.execute(
            select(JournalEntry).where(JournalEntry.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_journal_entry(self, db: AsyncSession, tenant_id: int, entry_id: int) -> JournalEntry:
        result = await db.execute(select(JournalEntry).where(JournalEntry.id == entry_id, JournalEntry.tenant_id == tenant_id))
        entry = result.scalar_one_or_none()
        if not entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
        return entry

    async def create_journal_entry(self, db: AsyncSession, tenant_id: int, data: JournalEntryCreate) -> JournalEntry:
        lines_data = data.lines
        entry_data = data.model_dump(exclude={"lines"})
        entry = JournalEntry(tenant_id=tenant_id, **entry_data)
        db.add(entry)
        await db.flush()
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for line_data in lines_data:
            line = JournalEntryLine(entry_id=entry.id, **line_data.model_dump())
            db.add(line)
            total_debit += Decimal(str(line_data.debit))
            total_credit += Decimal(str(line_data.credit))
        entry.total_debit = total_debit
        entry.total_credit = total_credit
        await db.flush()
        await db.refresh(entry)
        return entry

    async def update_journal_entry(self, db: AsyncSession, tenant_id: int, entry_id: int, data: JournalEntryUpdate) -> JournalEntry:
        entry = await self.get_journal_entry(db, tenant_id, entry_id)
        if entry.state == EntryState.posted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot edit a posted journal entry")
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(entry, k, v)
        await db.flush()
        await db.refresh(entry)
        return entry

    async def post_journal_entry(self, db: AsyncSession, tenant_id: int, entry_id: int) -> JournalEntry:
        entry = await self.get_journal_entry(db, tenant_id, entry_id)
        if entry.state != EntryState.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft entries can be posted")
        if entry.total_debit != entry.total_credit:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Debits ({entry.total_debit}) must equal credits ({entry.total_credit})"
            )
        entry.state = EntryState.posted
        await db.flush()
        await db.refresh(entry)
        return entry

    # --- Taxes ---
    async def get_taxes(self, db: AsyncSession, tenant_id: int) -> List[Tax]:
        result = await db.execute(select(Tax).where(Tax.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_tax(self, db: AsyncSession, tenant_id: int, tax_id: int) -> Tax:
        result = await db.execute(select(Tax).where(Tax.id == tax_id, Tax.tenant_id == tenant_id))
        tax = result.scalar_one_or_none()
        if not tax:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tax not found")
        return tax

    async def create_tax(self, db: AsyncSession, tenant_id: int, data: TaxCreate) -> Tax:
        tax = Tax(tenant_id=tenant_id, **data.model_dump())
        db.add(tax)
        await db.flush()
        await db.refresh(tax)
        return tax

    async def update_tax(self, db: AsyncSession, tenant_id: int, tax_id: int, data: TaxUpdate) -> Tax:
        tax = await self.get_tax(db, tenant_id, tax_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(tax, k, v)
        await db.flush()
        await db.refresh(tax)
        return tax

    async def delete_tax(self, db: AsyncSession, tenant_id: int, tax_id: int) -> None:
        tax = await self.get_tax(db, tenant_id, tax_id)
        tax.is_active = False
        await db.flush()

    # --- Invoices ---
    async def generate_invoice_number(self, db: AsyncSession, tenant_id: int, inv_type: InvoiceType) -> str:
        prefix_map = {
            InvoiceType.invoice: "INV",
            InvoiceType.bill: "BILL",
            InvoiceType.credit_note: "CN",
        }
        prefix = prefix_map.get(inv_type, "INV")
        result = await db.execute(
            select(func.count()).select_from(Invoice).where(
                Invoice.tenant_id == tenant_id, Invoice.type == inv_type
            )
        )
        count = result.scalar_one()
        return f"{prefix}-{tenant_id:04d}-{(count + 1):06d}"

    async def get_invoices(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Invoice]:
        result = await db.execute(
            select(Invoice).where(Invoice.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_invoice(self, db: AsyncSession, tenant_id: int, invoice_id: int) -> Invoice:
        result = await db.execute(select(Invoice).where(Invoice.id == invoice_id, Invoice.tenant_id == tenant_id))
        invoice = result.scalar_one_or_none()
        if not invoice:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
        return invoice

    async def create_invoice(self, db: AsyncSession, tenant_id: int, data: InvoiceCreate) -> Invoice:
        lines_data = data.lines
        invoice_data = data.model_dump(exclude={"lines"})
        invoice = Invoice(tenant_id=tenant_id, **invoice_data)
        db.add(invoice)
        await db.flush()
        subtotal = Decimal("0")
        tax_amount = Decimal("0")
        for line_data in lines_data:
            line_dict = line_data.model_dump()
            qty = Decimal(str(line_data.quantity))
            price = Decimal(str(line_data.unit_price))
            discount = Decimal(str(line_data.discount))
            line_subtotal = qty * price * (1 - discount / 100)
            if line_data.tax_id:
                tax_result = await db.execute(select(Tax).where(Tax.id == line_data.tax_id))
                tax = tax_result.scalar_one_or_none()
                if tax:
                    tax_amount += line_subtotal * (Decimal(str(tax.rate)) / 100)
            line_dict["subtotal"] = line_subtotal
            line = InvoiceLine(invoice_id=invoice.id, **line_dict)
            db.add(line)
            subtotal += line_subtotal
        invoice.subtotal = subtotal
        invoice.tax_amount = tax_amount
        invoice.total = subtotal + tax_amount
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def update_invoice(self, db: AsyncSession, tenant_id: int, invoice_id: int, data: InvoiceUpdate) -> Invoice:
        invoice = await self.get_invoice(db, tenant_id, invoice_id)
        if invoice.state not in (InvoiceState.draft,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft invoices can be edited")
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(invoice, k, v)
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def send_invoice(self, db: AsyncSession, tenant_id: int, invoice_id: int) -> Invoice:
        invoice = await self.get_invoice(db, tenant_id, invoice_id)
        if invoice.state != InvoiceState.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft invoices can be sent")
        if not invoice.number:
            invoice.number = await self.generate_invoice_number(db, tenant_id, invoice.type)
        invoice.state = InvoiceState.sent
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def pay_invoice(self, db: AsyncSession, tenant_id: int, invoice_id: int) -> Invoice:
        invoice = await self.get_invoice(db, tenant_id, invoice_id)
        if invoice.state not in (InvoiceState.sent, InvoiceState.overdue):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice must be sent or overdue to pay")
        invoice.paid_amount = invoice.total
        invoice.state = InvoiceState.paid
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def get_trial_balance(self, db: AsyncSession, tenant_id: int) -> List[TrialBalanceLine]:
        accounts_result = await db.execute(select(Account).where(Account.tenant_id == tenant_id, Account.is_active == True))
        accounts = accounts_result.scalars().all()
        result = []
        for account in accounts:
            lines_result = await db.execute(
                select(
                    func.sum(JournalEntryLine.debit),
                    func.sum(JournalEntryLine.credit),
                ).where(JournalEntryLine.account_id == account.id)
            )
            row = lines_result.one()
            total_debit = Decimal(str(row[0] or 0))
            total_credit = Decimal(str(row[1] or 0))
            result.append(TrialBalanceLine(
                account_id=account.id,
                account_code=account.code,
                account_name=account.name,
                account_type=account.type,
                total_debit=total_debit,
                total_credit=total_credit,
                balance=total_debit - total_credit,
            ))
        return result


accounting_service = AccountingService()
