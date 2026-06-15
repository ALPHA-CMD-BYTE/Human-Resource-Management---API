from sqlalchemy import Column, Integer, String, Date, ForeignKey, Numeric, Enum
from sqlalchemy.orm import relationship
from app.models.base import Base
import enum

class EmployeeStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    department = Column(String(100))
    position = Column(String(100))
    employment_start_date = Column(Date)
    termination_date = Column(Date, nullable=True)
    status = Column(Enum(EmployeeStatus), default=EmployeeStatus.ACTIVE)
    base_salary = Column(Numeric(10,2))
    phone = Column(String(20))
    email = Column(String(100), unique=True)

    user = relationship("User", back_populates="employee", uselist=False)
    attendance_records = relationship("AttendanceRecord", back_populates="employee")
    leave_balances = relationship("LeaveBalance", back_populates="employee")
    leave_requests = relationship("LeaveRequest", back_populates="employee")
    payroll_items = relationship("PayrollItem", back_populates="employee")
