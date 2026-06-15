from pydantic import BaseModel
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

class LeaveBalanceOut(BaseModel):
    leave_type: str
    available_days: Decimal

    class Config:
        from_attributes = True

class LeaveRequestCreate(BaseModel):
    leave_type: str
    start_date: date
    end_date: date
    reason: Optional[str] = None

class LeaveRequestOut(BaseModel):
    id: int
    employee_id: int
    leave_type: str
    start_date: date
    end_date: date
    days_requested: Decimal
    reason: Optional[str]
    status: str
    created_at: datetime
    approved_by: Optional[int] = None

    class Config:
        from_attributes = True
