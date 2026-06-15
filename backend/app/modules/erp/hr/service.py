from datetime import datetime, timezone, date
from decimal import Decimal
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, extract
from fastapi import HTTPException, status
from app.modules.erp.hr.models import (
    Department, Employee, Payroll, LeaveRequest, Attendance,
    PayrollStatus, LeaveStatus, AttendanceStatus
)
from app.modules.erp.hr.schemas import (
    DepartmentCreate, DepartmentUpdate,
    EmployeeCreate, EmployeeUpdate,
    PayrollCreate, PayrollUpdate,
    LeaveRequestCreate, LeaveRequestUpdate,
    AttendanceCreate, AttendanceUpdate,
    AttendanceSummary,
)


class HRService:
    # ── Departments ───────────────────────────────────────────────────────────

    async def get_departments(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Department]]:
        query = select(Department).where(Department.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_department(self, db: AsyncSession, dept_id: int, tenant_id: int) -> Department:
        result = await db.execute(select(Department).where(Department.id == dept_id, Department.tenant_id == tenant_id))
        dept = result.scalar_one_or_none()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
        return dept

    async def create_department(self, db: AsyncSession, tenant_id: int, data: DepartmentCreate) -> Department:
        dept = Department(tenant_id=tenant_id, **data.model_dump())
        db.add(dept)
        await db.flush()
        await db.refresh(dept)
        return dept

    async def update_department(self, db: AsyncSession, dept_id: int, tenant_id: int, data: DepartmentUpdate) -> Department:
        dept = await self.get_department(db, dept_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(dept, field, value)
        db.add(dept)
        await db.flush()
        await db.refresh(dept)
        return dept

    async def delete_department(self, db: AsyncSession, dept_id: int, tenant_id: int) -> None:
        dept = await self.get_department(db, dept_id, tenant_id)
        dept.is_active = False
        db.add(dept)
        await db.flush()

    # ── Employees ─────────────────────────────────────────────────────────────

    async def get_employees(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> Tuple[int, List[Employee]]:
        query = select(Employee).where(Employee.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit))
        return count, list(result.scalars().all())

    async def get_employee(self, db: AsyncSession, employee_id: int, tenant_id: int) -> Employee:
        result = await db.execute(select(Employee).where(Employee.id == employee_id, Employee.tenant_id == tenant_id))
        emp = result.scalar_one_or_none()
        if not emp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
        return emp

    async def create_employee(self, db: AsyncSession, tenant_id: int, data: EmployeeCreate) -> Employee:
        # Generate employee number
        count = (await db.execute(select(func.count(Employee.id)).where(Employee.tenant_id == tenant_id))).scalar_one()
        emp_number = f"EMP-{tenant_id:04d}-{count + 1:05d}"
        emp = Employee(tenant_id=tenant_id, employee_number=emp_number, **data.model_dump())
        db.add(emp)
        await db.flush()
        await db.refresh(emp)
        return emp

    async def update_employee(self, db: AsyncSession, employee_id: int, tenant_id: int, data: EmployeeUpdate) -> Employee:
        emp = await self.get_employee(db, employee_id, tenant_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(emp, field, value)
        db.add(emp)
        await db.flush()
        await db.refresh(emp)
        return emp

    async def delete_employee(self, db: AsyncSession, employee_id: int, tenant_id: int) -> None:
        emp = await self.get_employee(db, employee_id, tenant_id)
        emp.is_active = False
        db.add(emp)
        await db.flush()

    # ── Payroll ───────────────────────────────────────────────────────────────

    async def get_payrolls(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 50) -> Tuple[int, List[Payroll]]:
        query = select(Payroll).where(Payroll.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Payroll.period_end.desc()))
        return count, list(result.scalars().all())

    async def get_payroll(self, db: AsyncSession, payroll_id: int, tenant_id: int) -> Payroll:
        result = await db.execute(select(Payroll).where(Payroll.id == payroll_id, Payroll.tenant_id == tenant_id))
        payroll = result.scalar_one_or_none()
        if not payroll:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll not found")
        return payroll

    async def calculate_payroll(self, db: AsyncSession, employee_id: int, tenant_id: int, data: PayrollCreate) -> Payroll:
        emp = await self.get_employee(db, employee_id, tenant_id)
        basic_salary = Decimal(str(emp.base_salary or 0))
        allowances = Decimal(str(data.allowances or 0))
        gross_salary = basic_salary + allowances
        # Calculate deductions from JSON
        total_deductions = Decimal("0")
        deductions = data.deductions or {}
        for key, val in deductions.items():
            total_deductions += Decimal(str(val))
        net_salary = gross_salary - total_deductions
        payroll = Payroll(
            tenant_id=tenant_id,
            employee_id=employee_id,
            period_start=data.period_start,
            period_end=data.period_end,
            basic_salary=basic_salary,
            allowances=allowances,
            deductions=deductions,
            total_deductions=total_deductions,
            gross_salary=gross_salary,
            net_salary=net_salary,
            notes=data.notes,
        )
        db.add(payroll)
        await db.flush()
        await db.refresh(payroll)
        return payroll

    async def approve_payroll(self, db: AsyncSession, payroll_id: int, tenant_id: int, approver_id: int) -> Payroll:
        payroll = await self.get_payroll(db, payroll_id, tenant_id)
        if payroll.status != PayrollStatus.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft payrolls can be approved")
        payroll.status = PayrollStatus.approved
        payroll.approved_by = approver_id
        payroll.approved_at = datetime.now(timezone.utc)
        db.add(payroll)
        await db.flush()
        await db.refresh(payroll)
        return payroll

    async def pay_payroll(self, db: AsyncSession, payroll_id: int, tenant_id: int) -> Payroll:
        payroll = await self.get_payroll(db, payroll_id, tenant_id)
        if payroll.status != PayrollStatus.approved:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only approved payrolls can be paid")
        payroll.status = PayrollStatus.paid
        payroll.paid_at = datetime.now(timezone.utc)
        db.add(payroll)
        await db.flush()
        await db.refresh(payroll)
        return payroll

    # ── Leave Requests ────────────────────────────────────────────────────────

    async def get_leave_requests(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 50) -> Tuple[int, List[LeaveRequest]]:
        query = select(LeaveRequest).where(LeaveRequest.tenant_id == tenant_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(LeaveRequest.created_at.desc()))
        return count, list(result.scalars().all())

    async def get_leave_request(self, db: AsyncSession, leave_id: int, tenant_id: int) -> LeaveRequest:
        result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == leave_id, LeaveRequest.tenant_id == tenant_id))
        leave = result.scalar_one_or_none()
        if not leave:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
        return leave

    async def create_leave_request(self, db: AsyncSession, tenant_id: int, data: LeaveRequestCreate) -> LeaveRequest:
        leave = LeaveRequest(tenant_id=tenant_id, **data.model_dump())
        db.add(leave)
        await db.flush()
        await db.refresh(leave)
        return leave

    async def approve_leave(self, db: AsyncSession, leave_id: int, tenant_id: int, approver_id: int) -> LeaveRequest:
        leave = await self.get_leave_request(db, leave_id, tenant_id)
        if leave.status != LeaveStatus.pending:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending leave requests can be approved")
        leave.status = LeaveStatus.approved
        leave.approved_by = approver_id
        leave.approved_at = datetime.now(timezone.utc)
        db.add(leave)
        await db.flush()
        await db.refresh(leave)
        return leave

    async def reject_leave(self, db: AsyncSession, leave_id: int, tenant_id: int, approver_id: int, reason: str) -> LeaveRequest:
        leave = await self.get_leave_request(db, leave_id, tenant_id)
        if leave.status != LeaveStatus.pending:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending leave requests can be rejected")
        leave.status = LeaveStatus.rejected
        leave.approved_by = approver_id
        leave.approved_at = datetime.now(timezone.utc)
        leave.rejection_reason = reason
        db.add(leave)
        await db.flush()
        await db.refresh(leave)
        return leave

    # ── Attendance ────────────────────────────────────────────────────────────

    async def get_attendances(self, db: AsyncSession, tenant_id: int, employee_id: Optional[int] = None, skip: int = 0, limit: int = 100) -> Tuple[int, List[Attendance]]:
        query = select(Attendance).where(Attendance.tenant_id == tenant_id)
        if employee_id:
            query = query.where(Attendance.employee_id == employee_id)
        count = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        result = await db.execute(query.offset(skip).limit(limit).order_by(Attendance.date.desc()))
        return count, list(result.scalars().all())

    async def create_attendance(self, db: AsyncSession, tenant_id: int, data: AttendanceCreate) -> Attendance:
        hours_worked = None
        if data.check_in and data.check_out:
            diff = data.check_out - data.check_in
            hours_worked = Decimal(str(round(diff.total_seconds() / 3600, 2)))
        att = Attendance(tenant_id=tenant_id, hours_worked=hours_worked, **data.model_dump())
        db.add(att)
        await db.flush()
        await db.refresh(att)
        return att

    async def get_attendance_summary(self, db: AsyncSession, employee_id: int, tenant_id: int, month: int, year: int) -> AttendanceSummary:
        result = await db.execute(
            select(Attendance).where(
                and_(
                    Attendance.employee_id == employee_id,
                    Attendance.tenant_id == tenant_id,
                    extract("month", Attendance.date) == month,
                    extract("year", Attendance.date) == year,
                )
            )
        )
        records = result.scalars().all()
        present = sum(1 for r in records if r.status == AttendanceStatus.present)
        absent = sum(1 for r in records if r.status == AttendanceStatus.absent)
        late = sum(1 for r in records if r.status == AttendanceStatus.late)
        half_day = sum(1 for r in records if r.status == AttendanceStatus.half_day)
        wfh = sum(1 for r in records if r.status == AttendanceStatus.work_from_home)
        total_hours = sum(
            Decimal(str(r.hours_worked)) for r in records if r.hours_worked
        )
        return AttendanceSummary(
            employee_id=employee_id,
            month=month,
            year=year,
            total_days=len(records),
            present_days=present,
            absent_days=absent,
            late_days=late,
            half_days=half_day,
            work_from_home_days=wfh,
            total_hours=total_hours,
        )


hr_service = HRService()
