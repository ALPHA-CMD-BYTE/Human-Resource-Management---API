from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.payroll import PayrollPeriod, PayrollItem
from app.models.employee import Employee
from app.models.user import User
from app.core.dependencies import get_current_admin
from app.schemas.payroll import PayrollSummary, PayslipOut
from app.tasks.background import process_payroll_background
from decimal import Decimal

router = APIRouter(prefix="/payroll", tags=["Payroll"])

@router.post("/process", status_code=202)
async def process_payroll(
    month: int,
    year: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    # Check if period already exists
    result = await db.execute(
        select(PayrollPeriod).where(PayrollPeriod.month == month, PayrollPeriod.year == year)
    )
    period = result.scalar_one_or_none()
    if period:
        raise HTTPException(400, f"Payroll for {month}/{year} already processed")
    period = PayrollPeriod(month=month, year=year, processed_by=current_user.id)
    db.add(period)
    await db.flush()
    background_tasks.add_task(process_payroll_background, period.id, month, year)
    return {"task_id": period.id, "status": "processing", "message": f"Payroll for {month}/{year} started"}

@router.get("/summary", response_model=PayrollSummary)
async def get_payroll_summary(
    month: int,
    year: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    period_result = await db.execute(
        select(PayrollPeriod).where(PayrollPeriod.month == month, PayrollPeriod.year == year)
    )
    period = period_result.scalar_one_or_none()
    if not period:
        raise HTTPException(404, "Payroll not processed for this month")
    result = await db.execute(
        select(
            func.sum(PayrollItem.net_amount).label("total"),
            func.count(PayrollItem.id).label("count"),
            func.sum(PayrollItem.deductions).label("deductions")
        ).where(PayrollItem.period_id == period.id)
    )
    row = result.one()
    return PayrollSummary(
        total_payroll=row.total or Decimal(0),
        total_employees_processed=row.count or 0,
        total_deductions=row.deductions or Decimal(0)
    )

@router.get("/employee/{employee_id}/payslip", response_model=PayslipOut)
async def get_employee_payslip(
    employee_id: int,
    month: int,
    year: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    period_result = await db.execute(
        select(PayrollPeriod).where(PayrollPeriod.month == month, PayrollPeriod.year == year)
    )
    period = period_result.scalar_one_or_none()
    if not period:
        raise HTTPException(404, "Payroll not processed")
    item_result = await db.execute(
        select(PayrollItem).where(PayrollItem.period_id == period.id, PayrollItem.employee_id == employee_id)
    )
    item = item_result.scalar_one_or_none()
    if not item:
        raise HTTPException(404, "Employee not found in this payroll period")
    emp_result = await db.execute(select(Employee).where(Employee.id == employee_id))
    emp = emp_result.scalar_one_or_none()
    name = f"{emp.first_name} {emp.last_name}" if emp else "Unknown"
    return PayslipOut(
        employee_name=name,
        base_salary=item.base_salary,
        bonus=item.bonus,
        deductions=item.deductions,
        net_amount=item.net_amount,
        month=month,
        year=year
    )
