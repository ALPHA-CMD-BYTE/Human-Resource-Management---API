from sqlalchemy import Column, Integer, DateTime, ForeignKey, Boolean, Numeric, Date
from sqlalchemy.orm import relationship
from app.models.base import Base

class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    date = Column(Date, nullable=False)
    clock_in_utc = Column(DateTime, nullable=False)
    clock_out_utc = Column(DateTime, nullable=True)
    hours_worked = Column(Numeric(4,2), default=0)
    is_late = Column(Boolean, default=False)
    late_minutes = Column(Integer, default=0)

    employee = relationship("Employee", back_populates="attendance_records")
