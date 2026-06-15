from sqlalchemy import Column, Integer, ForeignKey, Numeric, DateTime, JSON
from sqlalchemy.orm import relationship
from app.models.base import Base

class PayrollPeriod(Base):
    __tablename__ = "payroll_periods"
    id = Column(Integer, primary_key=True)
    month = Column(Integer)
    year = Column(Integer)
    processed_at = Column(DateTime, server_default="now()")
    processed_by = Column(Integer, ForeignKey("users.id"))

class PayrollItem(Base):
    __tablename__ = "payroll_items"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    period_id = Column(Integer, ForeignKey("payroll_periods.id"))
    base_salary = Column(Numeric(10,2))
    bonus = Column(Numeric(10,2))
    deductions = Column(Numeric(10,2))
    net_amount = Column(Numeric(10,2))
    details_json = Column(JSON, nullable=True)

    employee = relationship("Employee", back_populates="payroll_items")
