from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from fastapi import HTTPException, status
from app.modules.erp.accounting.models import (
    Account, Journal, JournalEntry, JournalEntryLine,
    Tax, Invoice, InvoiceLine, EntryState, InvoiceState, InvoiceType
)
from app.modules.erp.accounting.schemas import (
    AccountCreate, AccountUpdate,
    JournalCreate, JournalUpdate,
    JournalEntryCreate, JournalEntryUpdate,
    TaxCreate, TaxUpdate,
    InvoiceCreate, InvoiceUpdate,
    TrialBalanceLine, TrialBalanceResponse,
)


class AccountingService:
    # ── Accounts ─────────────────────────────────────────────────────────────

    async def get_accounts(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Account]]:
        query = select(Account).where(Account.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Account.code))
        return count, list(result.scalars().all())

    async def get_account(self, db: AsyncSession, account_id: int, tenant_id: int) -> Account:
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

    async def update_account(self, db: AsyncSession, account_id: int, tenant_id: int, data: AccountUpdate) -> Account:
        account = await self.get_account(db, account_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(account, field, value)
        db.add(account)
        await db.flush()
        await db.refresh(account)
        return account

    async def delete_account(self, db: AsyncSession, account_id: int, tenant_id: int) -> None:
        account = await self.get_account(db, account_id, tenant_id)
        account.is_active = False
        db.add(account)
        await db.flush()

    # ── Journals ─────────────────────────────────────────────────────────────

    async def get_journals(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Journal]]:
        query = select(Journal).where(Journal.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_journal(self, db: AsyncSession, journal_id: int, tenant_id: int) -> Journal:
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

    async def update_journal(self, db: AsyncSession, journal_id: int, tenant_id: int, data: JournalUpdate) -> Journal:
        journal = await self.get_journal(db, journal_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(journal, field, value)
        db.add(journal)
        await db.flush()
        await db.refresh(journal)
        return journal

    async def delete_journal(self, db: AsyncSession, journal_id: int, tenant_id: int) -> None:
        journal = await self.get_journal(db, journal_id, tenant_id)
        journal.is_active = False
        db.add(journal)
        await db.flush()

    # ── Journal Entries ───────────────────────────────────────────────────────

    async def get_journal_entries(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 50) -> Tuple[int, List[JournalEntry]]:
        query = select(JournalEntry).where(JournalEntry.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(JournalEntry.date.desc()))
        return count, list(result.scalars().all())

    async def get_journal_entry(self, db: AsyncSession, entry_id: int, tenant_id: int) -> JournalEntry:
        result = await db.execute(select(JournalEntry).where(JournalEntry.id == entry_id, JournalEntry.tenant_id == tenant_id))
        entry = result.scalar_one_or_none()
        if not entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
        return entry

    async def create_journal_entry(self, db: AsyncSession, tenant_id: int, data: JournalEntryCreate) -> JournalEntry:
        lines_data = data.model_dump(exclude={"lines"})
        entry = JournalEntry(tenant_id=tenant_id, **lines_data)
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for line_data in data.lines:
            line = JournalEntryLine(**line_data.model_dump())
            entry.lines.append(line)
            total_debit += Decimal(str(line_data.debit))
            total_credit += Decimal(str(line_data.credit))
        entry.total_debit = total_debit
        entry.total_credit = total_credit
        db.add(entry)
        await db.flush()
        await db.refresh(entry)
        return entry

    async def update_journal_entry(self, db: AsyncSession, entry_id: int, tenant_id: int, data: JournalEntryUpdate) -> JournalEntry:
        entry = await self.get_journal_entry(db, entry_id, tenant_id)
        if entry.state == EntryState.posted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot edit a posted journal entry")
        update_data = data.model_dump(exclude_unset=True, exclude={"lines"})
        for field, value in update_data.items():
            setattr(entry, field, value)
        if data.lines is not None:
            # Remove existing lines
            for line in entry.lines:
                await db.delete(line)
            entry.lines = []
            total_debit = Decimal("0")
            total_credit = Decimal("0")
            for line_data in data.lines:
                line = JournalEntryLine(**line_data.model_dump())
                entry.lines.append(line)
                total_debit += Decimal(str(line_data.debit))
                total_credit += Decimal(str(line_data.credit))
            entry.total_debit = total_debit
            entry.total_credit = total_credit
        db.add(entry)
        await db.flush()
        await db.refresh(entry)
        return entry

    async def post_journal_entry(self, db: AsyncSession, entry_id: int, tenant_id: int) -> JournalEntry:
        entry = await self.get_journal_entry(db, entry_id, tenant_id)
        if entry.state == EntryState.posted:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Entry already posted")
        if abs(entry.total_debit - entry.total_credit) > Decimal("0.01"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Debit ({entry.total_debit}) must equal Credit ({entry.total_credit})"
            )
        entry.state = EntryState.posted
        db.add(entry)
        await db.flush()
        await db.refresh(entry)
        return entry

    # ── Taxes ─────────────────────────────────────────────────────────────────

    async def get_taxes(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Tax]]:
        query = select(Tax).where(Tax.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_tax(self, db: AsyncSession, tax_id: int, tenant_id: int) -> Tax:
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

    async def update_tax(self, db: AsyncSession, tax_id: int, tenant_id: int, data: TaxUpdate) -> Tax:
        tax = await self.get_tax(db, tax_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(tax, field, value)
        db.add(tax)
        await db.flush()
        await db.refresh(tax)
        return tax

    async def delete_tax(self, db: AsyncSession, tax_id: int, tenant_id: int) -> None:
        tax = await self.get_tax(db, tax_id, tenant_id)
        tax.is_active = False
        db.add(tax)
        await db.flush()

    # ── Invoices ──────────────────────────────────────────────────────────────

    async def generate_invoice_number(self, db: AsyncSession, tenant_id: int, inv_type: InvoiceType) -> str:
        prefix = {"invoice": "INV", "bill": "BILL", "credit_note": "CN"}.get(inv_type.value, "DOC")
        result = await db.execute(
            select(func.count(Invoice.id)).where(Invoice.tenant_id == tenant_id, Invoice.type == inv_type)
        )
        count = result.scalar_one()
        return f"{prefix}-{tenant_id:04d}-{count + 1:06d}"

    def _compute_invoice_totals(self, invoice: Invoice, tax_map: dict) -> None:
        amount_untaxed = Decimal("0")
        amount_tax = Decimal("0")
        for line in invoice.lines:
            qty = Decimal(str(line.quantity))
            price = Decimal(str(line.unit_price))
            disc = Decimal(str(line.discount)) / 100
            subtotal = qty * price * (1 - disc)
            line.subtotal = subtotal
            amount_untaxed += subtotal
            if line.tax_id and line.tax_id in tax_map:
                tax = tax_map[line.tax_id]
                if tax.type.value == "percentage":
                    amount_tax += subtotal * Decimal(str(tax.amount)) / 100
                else:
                    amount_tax += Decimal(str(tax.amount))
        invoice.amount_untaxed = amount_untaxed
        invoice.amount_tax = amount_tax
        invoice.amount_total = amount_untaxed + amount_tax
        invoice.amount_residual = invoice.amount_total - Decimal(str(invoice.amount_paid))

    async def get_invoices(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 50) -> Tuple[int, List[Invoice]]:
        query = select(Invoice).where(Invoice.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Invoice.created_at.desc()))
        return count, list(result.scalars().all())

    async def get_invoice(self, db: AsyncSession, invoice_id: int, tenant_id: int) -> Invoice:
        result = await db.execute(select(Invoice).where(Invoice.id == invoice_id, Invoice.tenant_id == tenant_id))
        invoice = result.scalar_one_or_none()
        if not invoice:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
        return invoice

    async def create_invoice(self, db: AsyncSession, tenant_id: int, data: InvoiceCreate) -> Invoice:
        lines_data = data.model_dump(exclude={"lines"})
        invoice = Invoice(tenant_id=tenant_id, **lines_data)

        tax_ids = {ld.tax_id for ld in data.lines if ld.tax_id}
        tax_map = {}
        if tax_ids:
            result = await db.execute(select(Tax).where(Tax.id.in_(tax_ids)))
            for tax in result.scalars().all():
                tax_map[tax.id] = tax

        for line_data in data.lines:
            line = InvoiceLine(**line_data.model_dump())
            invoice.lines.append(line)

        self._compute_invoice_totals(invoice, tax_map)
        db.add(invoice)
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def update_invoice(self, db: AsyncSession, invoice_id: int, tenant_id: int, data: InvoiceUpdate) -> Invoice:
        invoice = await self.get_invoice(db, invoice_id, tenant_id)
        if invoice.state not in (InvoiceState.draft,):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft invoices can be edited")
        update_data = data.model_dump(exclude_unset=True, exclude={"lines"})
        for field, value in update_data.items():
            setattr(invoice, field, value)
        if data.lines is not None:
            for line in invoice.lines:
                await db.delete(line)
            invoice.lines = []
            tax_ids = {ld.tax_id for ld in data.lines if ld.tax_id}
            tax_map = {}
            if tax_ids:
                result = await db.execute(select(Tax).where(Tax.id.in_(tax_ids)))
                for tax in result.scalars().all():
                    tax_map[tax.id] = tax
            for line_data in data.lines:
                line = InvoiceLine(**line_data.model_dump())
                invoice.lines.append(line)
            self._compute_invoice_totals(invoice, tax_map)
        db.add(invoice)
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def send_invoice(self, db: AsyncSession, invoice_id: int, tenant_id: int) -> Invoice:
        invoice = await self.get_invoice(db, invoice_id, tenant_id)
        if invoice.state != InvoiceState.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft invoices can be sent")
        if not invoice.number:
            invoice.number = await self.generate_invoice_number(db, tenant_id, invoice.type)
        invoice.state = InvoiceState.sent
        db.add(invoice)
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def pay_invoice(self, db: AsyncSession, invoice_id: int, tenant_id: int) -> Invoice:
        invoice = await self.get_invoice(db, invoice_id, tenant_id)
        if invoice.state not in (InvoiceState.sent, InvoiceState.overdue):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice must be sent before payment")
        invoice.amount_paid = invoice.amount_total
        invoice.amount_residual = Decimal("0")
        invoice.state = InvoiceState.paid
        db.add(invoice)
        await db.flush()
        await db.refresh(invoice)
        return invoice

    async def delete_invoice(self, db: AsyncSession, invoice_id: int, tenant_id: int) -> None:
        invoice = await self.get_invoice(db, invoice_id, tenant_id)
        if invoice.state == InvoiceState.paid:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete a paid invoice")
        invoice.is_active = False
        invoice.state = InvoiceState.cancelled
        db.add(invoice)
        await db.flush()

    async def get_trial_balance(self, db: AsyncSession, tenant_id: int) -> TrialBalanceResponse:
        result = await db.execute(
            select(
                Account.id,
                Account.code,
                Account.name,
                Account.type,
                func.coalesce(func.sum(JournalEntryLine.debit), 0).label("total_debit"),
                func.coalesce(func.sum(JournalEntryLine.credit), 0).label("total_credit"),
            )
            .outerjoin(JournalEntryLine, JournalEntryLine.account_id == Account.id)
            .outerjoin(JournalEntry, and_(
                JournalEntry.id == JournalEntryLine.entry_id,
                JournalEntry.state == EntryState.posted,
            ))
            .where(Account.tenant_id == tenant_id)
            .group_by(Account.id, Account.code, Account.name, Account.type)
            .order_by(Account.code)
        )
        rows = result.all()
        lines = []
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        for row in rows:
            debit = Decimal(str(row.total_debit))
            credit = Decimal(str(row.total_credit))
            total_debit += debit
            total_credit += credit
            lines.append(TrialBalanceLine(
                account_id=row.id,
                account_code=row.code,
                account_name=row.name,
                account_type=row.type,
                total_debit=debit,
                total_credit=credit,
                balance=debit - credit,
            ))
        return TrialBalanceResponse(lines=lines, total_debit=total_debit, total_credit=total_credit)


accounting_service = AccountingService()
