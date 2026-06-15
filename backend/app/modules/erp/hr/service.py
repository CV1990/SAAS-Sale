from typing import Optional, List
from datetime import datetime, timezone, date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, and_
from fastapi import HTTPException, status

from app.modules.erp.hr.models import (
    Department, Employee, Payroll, LeaveRequest, Attendance,
    LeaveStatus, PayrollStatus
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

    # --- Departments ---
    async def get_departments(self, db: AsyncSession, tenant_id: int) -> List[Department]:
        result = await db.execute(select(Department).where(Department.tenant_id == tenant_id))
        return result.scalars().all()

    async def get_department(self, db: AsyncSession, tenant_id: int, dept_id: int) -> Department:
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

    async def update_department(self, db: AsyncSession, tenant_id: int, dept_id: int, data: DepartmentUpdate) -> Department:
        dept = await self.get_department(db, tenant_id, dept_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(dept, k, v)
        await db.flush()
        await db.refresh(dept)
        return dept

    async def delete_department(self, db: AsyncSession, tenant_id: int, dept_id: int) -> None:
        dept = await self.get_department(db, tenant_id, dept_id)
        dept.is_active = False
        await db.flush()

    # --- Employees ---
    async def get_employees(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Employee]:
        result = await db.execute(
            select(Employee).where(Employee.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_employee(self, db: AsyncSession, tenant_id: int, employee_id: int) -> Employee:
        result = await db.execute(select(Employee).where(Employee.id == employee_id, Employee.tenant_id == tenant_id))
        employee = result.scalar_one_or_none()
        if not employee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
        return employee

    async def create_employee(self, db: AsyncSession, tenant_id: int, data: EmployeeCreate) -> Employee:
        # Generate employee number
        result = await db.execute(select(func.count()).select_from(Employee).where(Employee.tenant_id == tenant_id))
        count = result.scalar_one()
        employee_number = f"EMP-{tenant_id:04d}-{(count + 1):05d}"

        employee = Employee(tenant_id=tenant_id, employee_number=employee_number, **data.model_dump())
        db.add(employee)
        await db.flush()
        await db.refresh(employee)
        return employee

    async def update_employee(self, db: AsyncSession, tenant_id: int, employee_id: int, data: EmployeeUpdate) -> Employee:
        employee = await self.get_employee(db, tenant_id, employee_id)
        for k, v in data.model_dump(exclude_none=True).items():
            setattr(employee, k, v)
        await db.flush()
        await db.refresh(employee)
        return employee

    async def delete_employee(self, db: AsyncSession, tenant_id: int, employee_id: int) -> None:
        employee = await self.get_employee(db, tenant_id, employee_id)
        employee.is_active = False
        await db.flush()

    # --- Payroll ---
    async def get_payrolls(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[Payroll]:
        result = await db.execute(
            select(Payroll).where(Payroll.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_payroll(self, db: AsyncSession, tenant_id: int, payroll_id: int) -> Payroll:
        result = await db.execute(select(Payroll).where(Payroll.id == payroll_id, Payroll.tenant_id == tenant_id))
        payroll = result.scalar_one_or_none()
        if not payroll:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll not found")
        return payroll

    async def create_payroll(self, db: AsyncSession, tenant_id: int, data: PayrollCreate) -> Payroll:
        deductions_list = [d.model_dump() for d in data.deductions]
        total_deductions = sum(Decimal(str(d["amount"])) for d in deductions_list)
        net_salary = Decimal(str(data.basic_salary)) + Decimal(str(data.allowances)) - total_deductions
        payroll = Payroll(
            tenant_id=tenant_id,
            employee_id=data.employee_id,
            period_start=data.period_start,
            period_end=data.period_end,
            basic_salary=data.basic_salary,
            allowances=data.allowances,
            deductions=deductions_list,
            total_deductions=total_deductions,
            net_salary=net_salary,
            notes=data.notes,
        )
        db.add(payroll)
        await db.flush()
        await db.refresh(payroll)
        return payroll

    async def update_payroll(self, db: AsyncSession, tenant_id: int, payroll_id: int, data: PayrollUpdate) -> Payroll:
        payroll = await self.get_payroll(db, tenant_id, payroll_id)
        if payroll.status != PayrollStatus.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft payrolls can be edited")
        update_data = data.model_dump(exclude_none=True)
        if "deductions" in update_data:
            deductions_list = [d.model_dump() if hasattr(d, 'model_dump') else d for d in update_data["deductions"]]
            update_data["deductions"] = deductions_list
            update_data["total_deductions"] = sum(Decimal(str(d["amount"])) for d in deductions_list)
        for k, v in update_data.items():
            setattr(payroll, k, v)
        payroll.net_salary = payroll.basic_salary + payroll.allowances - payroll.total_deductions
        await db.flush()
        await db.refresh(payroll)
        return payroll

    async def approve_payroll(self, db: AsyncSession, tenant_id: int, payroll_id: int, approver_id: int) -> Payroll:
        payroll = await self.get_payroll(db, tenant_id, payroll_id)
        if payroll.status != PayrollStatus.draft:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft payrolls can be approved")
        payroll.status = PayrollStatus.approved
        payroll.approved_by = approver_id
        payroll.approved_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(payroll)
        return payroll

    async def pay_payroll(self, db: AsyncSession, tenant_id: int, payroll_id: int) -> Payroll:
        payroll = await self.get_payroll(db, tenant_id, payroll_id)
        if payroll.status != PayrollStatus.approved:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only approved payrolls can be paid")
        payroll.status = PayrollStatus.paid
        payroll.paid_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(payroll)
        return payroll

    async def calculate_payroll(
        self, db: AsyncSession, employee_id: int, period_start: date, period_end: date
    ) -> dict:
        employee = await db.execute(select(Employee).where(Employee.id == employee_id))
        emp = employee.scalar_one_or_none()
        if not emp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
        basic_salary = Decimal(str(emp.salary or 0))
        allowances = Decimal("0")
        deductions = []
        total_deductions = Decimal("0")
        net_salary = basic_salary + allowances - total_deductions
        return {
            "employee_id": employee_id,
            "period_start": period_start,
            "period_end": period_end,
            "basic_salary": basic_salary,
            "allowances": allowances,
            "deductions": deductions,
            "total_deductions": total_deductions,
            "net_salary": net_salary,
        }

    # --- Leave Requests ---
    async def get_leave_requests(self, db: AsyncSession, tenant_id: int, skip: int = 0, limit: int = 100) -> List[LeaveRequest]:
        result = await db.execute(
            select(LeaveRequest).where(LeaveRequest.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def get_leave_request(self, db: AsyncSession, tenant_id: int, leave_id: int) -> LeaveRequest:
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

    async def approve_leave(self, db: AsyncSession, tenant_id: int, leave_id: int, approver_id: int) -> LeaveRequest:
        leave = await self.get_leave_request(db, tenant_id, leave_id)
        if leave.status != LeaveStatus.pending:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending leave requests can be approved")
        leave.status = LeaveStatus.approved
        leave.approved_by = approver_id
        leave.approved_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(leave)
        return leave

    async def reject_leave(self, db: AsyncSession, tenant_id: int, leave_id: int, approver_id: int, reason: str) -> LeaveRequest:
        leave = await self.get_leave_request(db, tenant_id, leave_id)
        if leave.status != LeaveStatus.pending:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending leave requests can be rejected")
        leave.status = LeaveStatus.rejected
        leave.approved_by = approver_id
        leave.approved_at = datetime.now(timezone.utc)
        leave.rejection_reason = reason
        await db.flush()
        await db.refresh(leave)
        return leave

    # --- Attendance ---
    async def get_attendances(self, db: AsyncSession, tenant_id: int, employee_id: Optional[int] = None, skip: int = 0, limit: int = 100) -> List[Attendance]:
        q = select(Attendance).where(Attendance.tenant_id == tenant_id)
        if employee_id:
            q = q.where(Attendance.employee_id == employee_id)
        result = await db.execute(q.offset(skip).limit(limit))
        return result.scalars().all()

    async def create_attendance(self, db: AsyncSession, tenant_id: int, data: AttendanceCreate) -> Attendance:
        if data.check_in and data.check_out:
            delta = data.check_out - data.check_in
            hours = Decimal(str(delta.total_seconds() / 3600))
        else:
            hours = data.hours_worked or Decimal("0")
        attendance = Attendance(
            tenant_id=tenant_id,
            hours_worked=hours,
            **{k: v for k, v in data.model_dump().items() if k != "hours_worked"},
        )
        attendance.hours_worked = hours
        db.add(attendance)
        await db.flush()
        await db.refresh(attendance)
        return attendance

    async def get_attendance_summary(
        self, db: AsyncSession, employee_id: int, month: int, year: int
    ) -> AttendanceSummary:
        result = await db.execute(
            select(Attendance).where(
                Attendance.employee_id == employee_id,
                extract("month", Attendance.date) == month,
                extract("year", Attendance.date) == year,
            )
        )
        attendances = result.scalars().all()
        total_days = len(attendances)
        present_days = sum(1 for a in attendances if a.is_present)
        absent_days = total_days - present_days
        total_hours = sum(Decimal(str(a.hours_worked or 0)) for a in attendances)

        # Count leave days
        leave_result = await db.execute(
            select(LeaveRequest).where(
                LeaveRequest.employee_id == employee_id,
                LeaveRequest.status == LeaveStatus.approved,
            )
        )
        leave_days = sum(lr.days for lr in leave_result.scalars().all())

        return AttendanceSummary(
            employee_id=employee_id,
            month=month,
            year=year,
            total_days=total_days,
            present_days=present_days,
            absent_days=absent_days,
            total_hours=total_hours,
            leave_days=leave_days,
        )


hr_service = HRService()
