from pydantic import BaseModel
from decimal import Decimal
from typing import Optional, List, Dict, Any

class PayrollSummary(BaseModel):
    total_payroll: Decimal
    total_employees_processed: int
    total_deductions: Decimal

class PayslipOut(BaseModel):
    employee_name: str
    base_salary: Decimal
    bonus: Decimal
    deductions: Decimal
    net_amount: Decimal
    month: int
    year: int

class PayrollItemOut(BaseModel):
    employee_id: int
    base_salary: Decimal
    bonus: Decimal
    deductions: Decimal
    net_amount: Decimal

    class Config:
        from_attributes = True
