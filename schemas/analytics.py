from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from decimal import Decimal
from datetime import date

class KPIData(BaseModel):
    total_employees: int
    avg_attendance: float
    pending_leaves: int
    department_count: int

class ChartData(BaseModel):
    labels: List[str]
    datasets: List[Dict[str, Any]]

class DepartmentStat(BaseModel):
    department: str
    total_employees: int
    avg_salary: float
    turnover_rate: float
    avg_attendance: float

class TurnoverData(BaseModel):
    months: List[str]
    turnover_rates: List[float]
