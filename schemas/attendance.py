from pydantic import BaseModel
from datetime import datetime, date
from decimal import Decimal

class ClockInRequest(BaseModel):
    pass

class ClockOutRequest(BaseModel):
    pass

class AttendanceRecordOut(BaseModel):
    id: int
    employee_id: int
    date: date
    clock_in_utc: datetime
    clock_out_utc: datetime | None
    hours_worked: Decimal
    is_late: bool
    late_minutes: int

    class Config:
        from_attributes = True
