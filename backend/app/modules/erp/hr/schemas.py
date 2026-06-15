from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any, Dict
from datetime import datetime, date
from decimal import Decimal
from app.modules.erp.hr.models import (
    EmploymentType, EmployeeStatus, LeaveType, LeaveStatus, PayrollStatus
)


# Department schemas
class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = None
    parent_id: Optional[int] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    parent_id: Optional[int] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None


class DepartmentResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    code: Optional[str] = None
    parent_id: Optional[int] = None
    manager_id: Optional[int] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Employee schemas
class EmployeeCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = None
    mobile: Optional[str] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    employment_type: EmploymentType = EmploymentType.full_time
    status: EmployeeStatus = EmployeeStatus.active
    hire_date: Optional[date] = None
    salary: Optional[Decimal] = None
    currency: str = "USD"
    manager_id: Optional[int] = None
    address: Optional[str] = None
    date_of_birth: Optional[date] = None
    national_id: Optional[str] = None
    bank_account: Optional[str] = None
    emergency_contact: Optional[Dict[str, Any]] = {}
    skills: Optional[List[str]] = []
    user_id: Optional[int] = None


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    employment_type: Optional[EmploymentType] = None
    status: Optional[EmployeeStatus] = None
    hire_date: Optional[date] = None
    termination_date: Optional[date] = None
    salary: Optional[Decimal] = None
    currency: Optional[str] = None
    manager_id: Optional[int] = None
    address: Optional[str] = None
    date_of_birth: Optional[date] = None
    national_id: Optional[str] = None
    bank_account: Optional[str] = None
    emergency_contact: Optional[Dict[str, Any]] = None
    skills: Optional[List[str]] = None


class EmployeeResponse(BaseModel):
    id: int
    tenant_id: int
    user_id: Optional[int] = None
    employee_number: Optional[str] = None
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    mobile: Optional[str] = None
    department_id: Optional[int] = None
    job_title: Optional[str] = None
    employment_type: EmploymentType
    status: EmployeeStatus
    hire_date: Optional[date] = None
    termination_date: Optional[date] = None
    salary: Optional[Decimal] = None
    currency: str
    manager_id: Optional[int] = None
    address: Optional[str] = None
    date_of_birth: Optional[date] = None
    national_id: Optional[str] = None
    bank_account: Optional[str] = None
    emergency_contact: Optional[Dict[str, Any]] = {}
    skills: Optional[List[Any]] = []
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Payroll schemas
class DeductionItem(BaseModel):
    name: str
    amount: Decimal


class PayrollCreate(BaseModel):
    employee_id: int
    period_start: date
    period_end: date
    basic_salary: Decimal
    allowances: Decimal = Decimal("0")
    deductions: List[DeductionItem] = []
    notes: Optional[str] = None


class PayrollUpdate(BaseModel):
    basic_salary: Optional[Decimal] = None
    allowances: Optional[Decimal] = None
    deductions: Optional[List[DeductionItem]] = None
    notes: Optional[str] = None


class PayrollResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: int
    period_start: date
    period_end: date
    basic_salary: Decimal
    allowances: Decimal
    deductions: Optional[List[Any]] = []
    total_deductions: Decimal
    net_salary: Decimal
    status: PayrollStatus
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Leave Request schemas
class LeaveRequestCreate(BaseModel):
    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date
    days: int = Field(..., ge=1)
    reason: Optional[str] = None


class LeaveRequestUpdate(BaseModel):
    leave_type: Optional[LeaveType] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    days: Optional[int] = None
    reason: Optional[str] = None


class LeaveRequestResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date
    days: int
    reason: Optional[str] = None
    status: LeaveStatus
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class LeaveApprovalRequest(BaseModel):
    pass


class LeaveRejectionRequest(BaseModel):
    reason: str


# Attendance schemas
class AttendanceCreate(BaseModel):
    employee_id: int
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    hours_worked: Optional[Decimal] = None
    is_present: bool = True
    notes: Optional[str] = None


class AttendanceUpdate(BaseModel):
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    hours_worked: Optional[Decimal] = None
    is_present: Optional[bool] = None
    notes: Optional[str] = None


class AttendanceResponse(BaseModel):
    id: int
    tenant_id: int
    employee_id: int
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    hours_worked: Optional[Decimal] = None
    is_present: bool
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
    total_hours: Decimal
    leave_days: int
