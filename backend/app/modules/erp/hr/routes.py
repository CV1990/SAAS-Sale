from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.modules.erp.hr.schemas import (
    DepartmentCreate, DepartmentUpdate, DepartmentResponse,
    EmployeeCreate, EmployeeUpdate, EmployeeResponse,
    PayrollCreate, PayrollUpdate, PayrollResponse,
    LeaveRequestCreate, LeaveRequestUpdate, LeaveRequestResponse,
    LeaveRejectionRequest,
    AttendanceCreate, AttendanceUpdate, AttendanceResponse,
    AttendanceSummary,
)
from app.modules.erp.hr.service import hr_service

router = APIRouter(prefix="/hr", tags=["HR"])


# --- Departments ---
@router.get("/departments", response_model=List[DepartmentResponse])
async def list_departments(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await hr_service.get_departments(db, current_user.tenant_id)


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(data: DepartmentCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await hr_service.create_department(db, current_user.tenant_id, data)


@router.get("/departments/{dept_id}", response_model=DepartmentResponse)
async def get_department(dept_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await hr_service.get_department(db, current_user.tenant_id, dept_id)


@router.put("/departments/{dept_id}", response_model=DepartmentResponse)
async def update_department(dept_id: int, data: DepartmentUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    return await hr_service.update_department(db, current_user.tenant_id, dept_id, data)


@router.delete("/departments/{dept_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(dept_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await hr_service.delete_department(db, current_user.tenant_id, dept_id)


# --- Employees ---
@router.get("/employees", response_model=List[EmployeeResponse])
async def list_employees(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    employees = await hr_service.get_employees(db, current_user.tenant_id, skip, limit)
    return [EmployeeResponse.model_validate(e) for e in employees]


@router.post("/employees", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(data: EmployeeCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    employee = await hr_service.create_employee(db, current_user.tenant_id, data)
    return EmployeeResponse.model_validate(employee)


@router.get("/employees/{employee_id}", response_model=EmployeeResponse)
async def get_employee(employee_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    employee = await hr_service.get_employee(db, current_user.tenant_id, employee_id)
    return EmployeeResponse.model_validate(employee)


@router.put("/employees/{employee_id}", response_model=EmployeeResponse)
async def update_employee(employee_id: int, data: EmployeeUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    employee = await hr_service.update_employee(db, current_user.tenant_id, employee_id, data)
    return EmployeeResponse.model_validate(employee)


@router.delete("/employees/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(employee_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    await hr_service.delete_employee(db, current_user.tenant_id, employee_id)


@router.get("/employees/{employee_id}/attendance-summary", response_model=AttendanceSummary)
async def attendance_summary(
    employee_id: int,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    return await hr_service.get_attendance_summary(db, employee_id, month, year)


# --- Payroll ---
@router.get("/payroll", response_model=List[PayrollResponse])
async def list_payrolls(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    payrolls = await hr_service.get_payrolls(db, current_user.tenant_id, skip, limit)
    return [PayrollResponse.model_validate(p) for p in payrolls]


@router.post("/payroll", response_model=PayrollResponse, status_code=status.HTTP_201_CREATED)
async def create_payroll(data: PayrollCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    payroll = await hr_service.create_payroll(db, current_user.tenant_id, data)
    return PayrollResponse.model_validate(payroll)


@router.get("/payroll/{payroll_id}", response_model=PayrollResponse)
async def get_payroll(payroll_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    payroll = await hr_service.get_payroll(db, current_user.tenant_id, payroll_id)
    return PayrollResponse.model_validate(payroll)


@router.put("/payroll/{payroll_id}/approve", response_model=PayrollResponse)
async def approve_payroll(payroll_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    payroll = await hr_service.approve_payroll(db, current_user.tenant_id, payroll_id, current_user.id)
    return PayrollResponse.model_validate(payroll)


@router.put("/payroll/{payroll_id}/pay", response_model=PayrollResponse)
async def pay_payroll(payroll_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    payroll = await hr_service.pay_payroll(db, current_user.tenant_id, payroll_id)
    return PayrollResponse.model_validate(payroll)


# --- Leave Requests ---
@router.get("/leave-requests", response_model=List[LeaveRequestResponse])
async def list_leave_requests(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    leaves = await hr_service.get_leave_requests(db, current_user.tenant_id, skip, limit)
    return [LeaveRequestResponse.model_validate(l) for l in leaves]


@router.post("/leave-requests", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
async def create_leave_request(data: LeaveRequestCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    leave = await hr_service.create_leave_request(db, current_user.tenant_id, data)
    return LeaveRequestResponse.model_validate(leave)


@router.put("/leave-requests/{leave_id}/approve", response_model=LeaveRequestResponse)
async def approve_leave(leave_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    leave = await hr_service.approve_leave(db, current_user.tenant_id, leave_id, current_user.id)
    return LeaveRequestResponse.model_validate(leave)


@router.put("/leave-requests/{leave_id}/reject", response_model=LeaveRequestResponse)
async def reject_leave(leave_id: int, data: LeaveRejectionRequest, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    leave = await hr_service.reject_leave(db, current_user.tenant_id, leave_id, current_user.id, data.reason)
    return LeaveRequestResponse.model_validate(leave)


# --- Attendance ---
@router.get("/attendance", response_model=List[AttendanceResponse])
async def list_attendance(
    employee_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user),
):
    attendances = await hr_service.get_attendances(db, current_user.tenant_id, employee_id, skip, limit)
    return [AttendanceResponse.model_validate(a) for a in attendances]


@router.post("/attendance", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
async def create_attendance(data: AttendanceCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_active_user)):
    attendance = await hr_service.create_attendance(db, current_user.tenant_id, data)
    return AttendanceResponse.model_validate(attendance)
