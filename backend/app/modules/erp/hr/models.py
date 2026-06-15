import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, Numeric, Date, Enum as SAEnum
from sqlalchemy.orm import relationship
from app.core.database import Base, TimestampMixin


class EmploymentType(str, enum.Enum):
    full_time = "full_time"
    part_time = "part_time"
    contract = "contract"
    intern = "intern"


class EmployeeStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    on_leave = "on_leave"
    terminated = "terminated"


class LeaveType(str, enum.Enum):
    annual = "annual"
    sick = "sick"
    maternity = "maternity"
    paternity = "paternity"
    unpaid = "unpaid"
    other = "other"


class LeaveStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"


class PayrollStatus(str, enum.Enum):
    draft = "draft"
    approved = "approved"
    paid = "paid"


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True)
    parent_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    description = Column(Text, nullable=True)

    parent = relationship("Department", remote_side=[id], backref="children", foreign_keys=[parent_id])
    employees = relationship("Employee", back_populates="department", foreign_keys="Employee.department_id")


class Employee(Base, TimestampMixin):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    employee_number = Column(String(50), nullable=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    mobile = Column(String(50), nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    job_title = Column(String(255), nullable=True)
    employment_type = Column(SAEnum(EmploymentType), default=EmploymentType.full_time, nullable=False)
    status = Column(SAEnum(EmployeeStatus), default=EmployeeStatus.active, nullable=False)
    hire_date = Column(Date, nullable=True)
    termination_date = Column(Date, nullable=True)
    salary = Column(Numeric(15, 2), nullable=True)
    currency = Column(String(10), default="USD")
    manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    address = Column(Text, nullable=True)
    date_of_birth = Column(Date, nullable=True)
    national_id = Column(String(100), nullable=True)
    bank_account = Column(String(255), nullable=True)
    emergency_contact = Column(JSON, default=dict)
    skills = Column(JSON, default=list)

    department = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    manager = relationship("Employee", remote_side=[id], foreign_keys=[manager_id])
    payrolls = relationship("Payroll", back_populates="employee")
    leave_requests = relationship("LeaveRequest", back_populates="employee")
    attendances = relationship("Attendance", back_populates="employee")


class Payroll(Base, TimestampMixin):
    __tablename__ = "payrolls"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    basic_salary = Column(Numeric(15, 2), nullable=False)
    allowances = Column(Numeric(15, 2), default=0)
    deductions = Column(JSON, default=list)  # [{name, amount}]
    total_deductions = Column(Numeric(15, 2), default=0)
    net_salary = Column(Numeric(15, 2), nullable=False)
    status = Column(SAEnum(PayrollStatus), default=PayrollStatus.draft, nullable=False)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="payrolls")


class LeaveRequest(Base, TimestampMixin):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type = Column(SAEnum(LeaveType), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    days = Column(Integer, nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(SAEnum(LeaveStatus), default=LeaveStatus.pending, nullable=False)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="leave_requests")


class Attendance(Base, TimestampMixin):
    __tablename__ = "attendances"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    date = Column(Date, nullable=False)
    check_in = Column(DateTime(timezone=True), nullable=True)
    check_out = Column(DateTime(timezone=True), nullable=True)
    hours_worked = Column(Numeric(5, 2), default=0)
    is_present = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="attendances")
