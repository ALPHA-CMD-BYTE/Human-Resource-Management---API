from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timezone, date
from decimal import Decimal
from app.db.session import get_db
from app.models.attendance import AttendanceRecord
from app.models.employee import Employee
from app.models.user import User
from app.core.dependencies import get_current_user, get_current_manager_or_admin
from app.schemas.attendance import AttendanceRecordOut
from typing import List

router = APIRouter(prefix="/attendance", tags=["Attendance"])

def calculate_late(clock_in: datetime):
    if clock_in.hour > 9 or (clock_in.hour == 9 and clock_in.minute > 0):
        late_min = (clock_in.hour - 9) * 60 + clock_in.minute
        return True, late_min
    return False, 0

@router.post("/clock-in")
async def clock_in(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_result = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
    emp = emp_result.scalar_one_or_none()
    if not emp:
        raise HTTPException(400, "User not linked to employee")
    today = date.today()
    existing = await db.execute(select(AttendanceRecord).where(and_(AttendanceRecord.employee_id == emp.id, AttendanceRecord.date == today)))
    record = existing.scalar_one_or_none()
    if record and record.clock_out_utc is None:
        raise HTTPException(400, "Already clocked in, please clock out first")
    # FIX: use naive UTC datetime (remove timezone info)
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    late, minutes = calculate_late(now_utc)
    new = AttendanceRecord(
        employee_id=emp.id,
        date=today,
        clock_in_utc=now_utc,
        is_late=late,
        late_minutes=minutes
    )
    db.add(new)
    await db.commit()
    return {"message": "Clocked in", "late": late, "late_minutes": minutes}

@router.post("/clock-out")
async def clock_out(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_result = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
    emp = emp_result.scalar_one_or_none()
    if not emp:
        raise HTTPException(400, "Employee not found")
    today = date.today()
    existing = await db.execute(select(AttendanceRecord).where(and_(AttendanceRecord.employee_id == emp.id, AttendanceRecord.date == today)))
    record = existing.scalar_one_or_none()
    if not record or record.clock_out_utc:
        raise HTTPException(400, "No open clock-in found")
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    record.clock_out_utc = now_utc
    diff = now_utc - record.clock_in_utc
    record.hours_worked = Decimal(diff.total_seconds() / 3600).quantize(Decimal("0.01"))
    await db.commit()
    return {"message": "Clocked out", "hours_worked": float(record.hours_worked)}

@router.get("/me", response_model=List[AttendanceRecordOut])
async def my_attendance(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = 0,
    limit: int = 30
):
    emp_result = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
    emp = emp_result.scalar_one_or_none()
    if not emp:
        return []
    query = select(AttendanceRecord).where(AttendanceRecord.employee_id == emp.id).order_by(AttendanceRecord.date.desc()).offset(skip).limit(limit)
    records = await db.execute(query)
    return records.scalars().all()

@router.get("/all", response_model=List[AttendanceRecordOut])
async def all_attendance(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin),
    skip: int = 0,
    limit: int = 100
):
    query = select(AttendanceRecord).order_by(AttendanceRecord.date.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
