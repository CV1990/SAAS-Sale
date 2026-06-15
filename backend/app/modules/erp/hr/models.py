import enum
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, JSON,
    Text, Numeric, Enum as SAEnum, Date
)
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class EmploymentType(str, enum.Enum):
    full_time = "full_time"
    part_time = "part_time"
    contract = "contract"
    intern = "intern"


class EmployeeStatus(str, enum.Enum):
    active = "active"
    on_leave = "on_leave"
    terminated = "terminated"
    suspended = "suspended"


class PayrollStatus(str, enum.Enum):
    draft = "draft"
    approved = "approved"
    paid = "paid"
    cancelled = "cancelled"


class LeaveType(str, enum.Enum):
    annual = "annual"
    sick = "sick"
    maternity = "maternity"
    paternity = "paternity"
    unpaid = "unpaid"
    emergency = "emergency"


class LeaveStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"


class AttendanceStatus(str, enum.Enum):
    present = "present"
    absent = "absent"
    late = "late"
    half_day = "half_day"
    work_from_home = "work_from_home"


class Department(Base, TimestampMixin):
    __tablename__ = "hr_departments"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    parent_id = Column(Integer, ForeignKey("hr_departments.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("hr_employees.id"), nullable=True)
    description = Column(Text, nullable=True)

    parent = relationship("Department", remote_side="Department.id", backref="sub_departments")
    employees = relationship("Employee", back_populates="department", foreign_keys="Employee.department_id")


class Employee(Base, TimestampMixin):
    __tablename__ = "hr_employees"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    employee_number = Column(String(50), nullable=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    department_id = Column(Integer, ForeignKey("hr_departments.id"), nullable=True)
    job_title = Column(String(255), nullable=True)
    employment_type = Column(SAEnum(EmploymentType), default=EmploymentType.full_time)
    status = Column(SAEnum(EmployeeStatus), default=EmployeeStatus.active)
    hire_date = Column(Date, nullable=True)
    termination_date = Column(Date, nullable=True)
    base_salary = Column(Numeric(15, 2), nullable=True)
    currency = Column(String(10), default="USD")
    manager_id = Column(Integer, ForeignKey("hr_employees.id"), nullable=True)
    address = Column(Text, nullable=True)
    national_id = Column(String(100), nullable=True)
    date_of_birth = Column(Date, nullable=True)

    department = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    manager = relationship("Employee", remote_side="Employee.id", foreign_keys="Employee.manager_id")
    payrolls = relationship("Payroll", back_populates="employee")
    leave_requests = relationship("LeaveRequest", back_populates="employee")
    attendances = relationship("Attendance", back_populates="employee")


class Payroll(Base, TimestampMixin):
    __tablename__ = "hr_payrolls"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("hr_employees.id"), nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    basic_salary = Column(Numeric(15, 2), nullable=False)
    allowances = Column(Numeric(15, 2), default=0)
    deductions = Column(JSON, default=dict)
    total_deductions = Column(Numeric(15, 2), default=0)
    gross_salary = Column(Numeric(15, 2), nullable=False)
    net_salary = Column(Numeric(15, 2), nullable=False)
    status = Column(SAEnum(PayrollStatus), default=PayrollStatus.draft)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="payrolls")


class LeaveRequest(Base, TimestampMixin):
    __tablename__ = "hr_leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("hr_employees.id"), nullable=False)
    leave_type = Column(SAEnum(LeaveType), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    days_requested = Column(Numeric(5, 1), nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(SAEnum(LeaveStatus), default=LeaveStatus.pending)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="leave_requests")


class Attendance(Base, TimestampMixin):
    __tablename__ = "hr_attendance"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("hr_employees.id"), nullable=False)
    date = Column(Date, nullable=False)
    check_in = Column(DateTime(timezone=True), nullable=True)
    check_out = Column(DateTime(timezone=True), nullable=True)
    hours_worked = Column(Numeric(5, 2), nullable=True)
    status = Column(SAEnum(AttendanceStatus), default=AttendanceStatus.present)
    notes = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="attendances")
