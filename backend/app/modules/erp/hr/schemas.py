from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any, Dict
from datetime import datetime, date
from decimal import Decimal
from app.modules.erp.hr.models import (
    EmploymentType, EmployeeStatus, PayrollStatus,
    LeaveType, LeaveStatus, AttendanceStatus
)


# Department
class DepartmentCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[int] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None


class DepartmentResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    parent_id: Optional[int] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Employee
class EmployeeCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    employment_type: EmploymentType = EmploymentType.full_time
    status: EmployeeStatus = EmployeeStatus.active
    hire_date: Optional[date] = None
    base_salary: Optional[Decimal] = None
    currency: str = "USD"
    manager_id: Optional[int] = None
    address: Optional[str] = None
    national_id: Optional[str] = None
    date_of_birth: Optional[date] = None
    user_id: Optional[int] = None


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    employment_type: Optional[EmploymentType] = None
    status: Optional[EmployeeStatus] = None
    hire_date: Optional[date] = None
    termination_date: Optional[date] = None
    base_salary: Optional[Decimal] = None
    currency: Optional[str] = None
    manager_id: Optional[int] = None
    address: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: int
    tenant_id: int
    employee_number: Optional[str] = None
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    employment_type: EmploymentType
    status: EmployeeStatus
    hire_date: Optional[date] = None
    termination_date: Optional[date] = None
    base_salary: Optional[Decimal] = None
    currency: str
    manager_id: Optional[int] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Payroll
class PayrollCreate(BaseModel):
    employee_id: int
    period_start: date
    period_end: date
    allowances: Decimal = Decimal("0")
    deductions: Optional[Dict[str, Any]] = {}
    notes: Optional[str] = None


class PayrollUpdate(BaseModel):
    allowances: Optional[Decimal] = None
    deductions: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class PayrollResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: int
    period_start: date
    period_end: date
    basic_salary: Decimal
    allowances: Decimal
    deductions: Optional[Dict[str, Any]] = {}
    total_deductions: Decimal
    gross_salary: Decimal
    net_salary: Decimal
    status: PayrollStatus
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Leave Request
class LeaveRequestCreate(BaseModel):
    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date
    days_requested: Decimal
    reason: Optional[str] = None


class LeaveRequestUpdate(BaseModel):
    leave_type: Optional[LeaveType] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    days_requested: Optional[Decimal] = None
    reason: Optional[str] = None


class LeaveRequestResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date
    days_requested: Decimal
    reason: Optional[str] = None
    status: LeaveStatus
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class LeaveApproveRequest(BaseModel):
    notes: Optional[str] = None


class LeaveRejectRequest(BaseModel):
    reason: str


# Attendance
class AttendanceCreate(BaseModel):
    employee_id: int
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: AttendanceStatus = AttendanceStatus.present
    notes: Optional[str] = None


class AttendanceUpdate(BaseModel):
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: Optional[AttendanceStatus] = None
    notes: Optional[str] = None


class AttendanceResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: int
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    hours_worked: Optional[Decimal] = None
    status: AttendanceStatus
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AttendanceSummary(BaseModel):
    employee_id: int
    month: int
    year: int
    total_days: int
    present_days: int
    absent_days: int
    late_days: int
    half_days: int
    work_from_home_days: int
    total_hours: Decimal
