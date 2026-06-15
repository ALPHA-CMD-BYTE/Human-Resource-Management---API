from pydantic import BaseModel, EmailStr, field_validator
from datetime import date
from decimal import Decimal
from typing import Optional

class EmployeeBase(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    department: str
    position: str
    employment_start_date: date
    base_salary: Decimal
    phone: str

class EmployeeCreate(EmployeeBase):
    password: str

class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    base_salary: Optional[Decimal] = None
    status: Optional[str] = None
    phone: Optional[str] = None

    @field_validator('status')
    def validate_status(cls, v):
        if v is not None and v not in ['active', 'inactive', 'on_leave']:
            raise ValueError('status must be active, inactive, or on_leave')
        return v

class EmployeeOut(EmployeeBase):
    id: int
    status: str
    termination_date: Optional[date] = None

    class Config:
        from_attributes = True
