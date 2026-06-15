from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.erp.hr.schemas import (
    DepartmentCreate, DepartmentUpdate, DepartmentResponse,
    EmployeeCreate, EmployeeUpdate, EmployeeResponse,
    PayrollCreate, PayrollUpdate, PayrollResponse,
    LeaveRequestCreate, LeaveRequestUpdate, LeaveRequestResponse,
    LeaveApproveRequest, LeaveRejectRequest,
    AttendanceCreate, AttendanceUpdate, AttendanceResponse,
    AttendanceSummary,
)
from app.modules.erp.hr.service import hr_service
from app.modules.crm.schemas import PaginatedResponse

router = APIRouter(prefix="/hr", tags=["hr"])


# ── Departments ───────────────────────────────────────────────────────────────

@router.get("/departments", response_model=PaginatedResponse[DepartmentResponse])
async def list_departments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await hr_service.get_departments(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    data: DepartmentCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.create_department(db, current_user.tenant_id, data)


@router.get("/departments/{dept_id}", response_model=DepartmentResponse)
async def get_department(
    dept_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.get_department(db, dept_id, current_user.tenant_id)


@router.put("/departments/{dept_id}", response_model=DepartmentResponse)
async def update_department(
    dept_id: int,
    data: DepartmentUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.update_department(db, dept_id, current_user.tenant_id, data)


@router.delete("/departments/{dept_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    dept_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await hr_service.delete_department(db, dept_id, current_user.tenant_id)


# ── Employees ─────────────────────────────────────────────────────────────────

@router.get("/employees", response_model=PaginatedResponse[EmployeeResponse])
async def list_employees(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await hr_service.get_employees(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/employees", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    data: EmployeeCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.create_employee(db, current_user.tenant_id, data)


@router.get("/employees/{employee_id}", response_model=EmployeeResponse)
async def get_employee(
    employee_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.get_employee(db, employee_id, current_user.tenant_id)


@router.put("/employees/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.update_employee(db, employee_id, current_user.tenant_id, data)


@router.delete("/employees/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(
    employee_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await hr_service.delete_employee(db, employee_id, current_user.tenant_id)


@router.get("/employees/{employee_id}/attendance-summary", response_model=AttendanceSummary)
async def attendance_summary(
    employee_id: int,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000, le=2100),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.get_attendance_summary(db, employee_id, current_user.tenant_id, month, year)


# ── Payroll ───────────────────────────────────────────────────────────────────

@router.get("/payroll", response_model=PaginatedResponse[PayrollResponse])
async def list_payrolls(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await hr_service.get_payrolls(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/payroll", response_model=PayrollResponse, status_code=status.HTTP_201_CREATED)
async def create_payroll(
    data: PayrollCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.calculate_payroll(db, data.employee_id, current_user.tenant_id, data)


@router.put("/payroll/{payroll_id}/approve", response_model=PayrollResponse)
async def approve_payroll(
    payroll_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.approve_payroll(db, payroll_id, current_user.tenant_id, current_user.id)


@router.put("/payroll/{payroll_id}/pay", response_model=PayrollResponse)
async def pay_payroll(
    payroll_id: int,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.pay_payroll(db, payroll_id, current_user.tenant_id)


# ── Leave Requests ────────────────────────────────────────────────────────────

@router.get("/leave-requests", response_model=PaginatedResponse[LeaveRequestResponse])
async def list_leave_requests(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await hr_service.get_leave_requests(db, current_user.tenant_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/leave-requests", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_leave_request(
    data: LeaveRequestCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.create_leave_request(db, current_user.tenant_id, data)


@router.put("/leave-requests/{leave_id}/approve", response_model=LeaveRequestResponse)
async def approve_leave(
    leave_id: int,
    data: LeaveApproveRequest,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.approve_leave(db, leave_id, current_user.tenant_id, current_user.id)


@router.put("/leave-requests/{leave_id}/reject", response_model=LeaveRequestResponse)
async def reject_leave(
    leave_id: int,
    data: LeaveRejectRequest,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.reject_leave(db, leave_id, current_user.tenant_id, current_user.id, data.reason)


# ── Attendance ────────────────────────────────────────────────────────────────

@router.get("/attendance", response_model=PaginatedResponse[AttendanceResponse])
async def list_attendance(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    employee_id: Optional[int] = Query(None),
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total, items = await hr_service.get_attendances(db, current_user.tenant_id, employee_id, skip, limit)
    return PaginatedResponse(total=total, skip=skip, limit=limit, items=items)


@router.post("/attendance", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
async def create_attendance(
    data: AttendanceCreate,
    current_user=Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await hr_service.create_attendance(db, current_user.tenant_id, data)
