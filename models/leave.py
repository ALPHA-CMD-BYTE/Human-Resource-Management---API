from sqlalchemy import Column, Integer, String, ForeignKey, Date, Numeric, Enum, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base
import enum

class LeaveType(str, enum.Enum):
    VACATION = "vacation"
    SICK = "sick"
    CASUAL = "casual"
    MATERNITY = "maternity"

class LeaveStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class LeaveBalance(Base):
    __tablename__ = "leave_balances"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    leave_type = Column(Enum(LeaveType))
    available_days = Column(Numeric(5,1), default=0)
    employee = relationship("Employee", back_populates="leave_balances")

class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    leave_type = Column(Enum(LeaveType))
    start_date = Column(Date)
    end_date = Column(Date)
    days_requested = Column(Numeric(5,1))
    reason = Column(String(500), nullable=True)
    status = Column(Enum(LeaveStatus), default=LeaveStatus.PENDING)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, server_default="now()")
    updated_at = Column(DateTime, onupdate="now()")
    employee = relationship("Employee", back_populates="leave_requests")
