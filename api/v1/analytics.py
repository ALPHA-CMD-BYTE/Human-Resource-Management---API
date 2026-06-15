from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, extract
from datetime import datetime, timedelta, date
from decimal import Decimal
from app.db.session import get_db
from app.models.employee import Employee, EmployeeStatus
from app.models.attendance import AttendanceRecord
from app.models.leave import LeaveRequest, LeaveStatus, LeaveType
from app.models.user import User
from app.core.dependencies import get_current_manager_or_admin
from app.schemas.analytics import KPIData, ChartData, DepartmentStat, TurnoverData
from typing import List, Dict, Any
import json

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/kpi", response_model=KPIData)
async def get_kpi_data(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    # Total employees (active only)
    total_emp = await db.execute(select(func.count(Employee.id)).where(Employee.status == EmployeeStatus.ACTIVE))
    total_employees = total_emp.scalar() or 0
    # Pending leave requests
    pending = await db.execute(select(func.count(LeaveRequest.id)).where(LeaveRequest.status == LeaveStatus.PENDING))
    pending_leaves = pending.scalar() or 0
    # Department count (distinct)
    dept_count = await db.execute(select(func.count(Employee.department.distinct())))
    department_count = dept_count.scalar() or 0
    # Average attendance last 30 days (hours worked per employee per day)
    thirty_days_ago = date.today() - timedelta(days=30)
    avg_att = await db.execute(
        select(func.avg(AttendanceRecord.hours_worked))
        .where(AttendanceRecord.date >= thirty_days_ago)
    )
    avg_attendance = float(avg_att.scalar() or 0)
    return KPIData(
        total_employees=total_employees,
        avg_attendance=round(avg_attendance, 1),
        pending_leaves=pending_leaves,
        department_count=department_count
    )

@router.get("/department-distribution", response_model=ChartData)
async def department_distribution(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    result = await db.execute(
        select(Employee.department, func.count(Employee.id))
        .where(Employee.status == EmployeeStatus.ACTIVE)
        .group_by(Employee.department)
    )
    rows = result.all()
    labels = [row[0] or "Unknown" for row in rows]
    data = [row[1] for row in rows]
    return ChartData(
        labels=labels,
        datasets=[{"label": "Employees", "data": data, "backgroundColor": ["#5B7FFF", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]}]
    )

@router.get("/salary-range", response_model=ChartData)
async def salary_range_analysis(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    ranges = [(0, 30000), (30000, 60000), (60000, 90000), (90000, 120000), (120000, 1000000)]
    labels = ["0-30k", "30k-60k", "60k-90k", "90k-120k", "120k+"]
    counts = []
    for low, high in ranges:
        if high == 1000000:
            result = await db.execute(
                select(func.count(Employee.id)).where(Employee.base_salary >= low)
            )
        else:
            result = await db.execute(
                select(func.count(Employee.id)).where(and_(Employee.base_salary >= low, Employee.base_salary < high))
            )
        counts.append(result.scalar() or 0)
    return ChartData(
        labels=labels,
        datasets=[{"label": "Employees", "data": counts, "backgroundColor": "#5B7FFF"}]
    )

@router.get("/turnover-trend", response_model=TurnoverData)
async def turnover_trend(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    # Last 12 months
    months = []
    turnover_rates = []
    now = datetime.now()
    for i in range(11, -1, -1):
        month_date = now - timedelta(days=30*i)
        month_str = month_date.strftime("%b %Y")
        months.append(month_str)
        # Employees active at start of month (simplified: hired before month end)
        start_of_month = datetime(month_date.year, month_date.month, 1)
        end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        # Count terminated during month
        terminated = await db.execute(
            select(func.count(Employee.id))
            .where(Employee.termination_date >= start_of_month.date())
            .where(Employee.termination_date <= end_of_month.date())
        )
        term_count = terminated.scalar() or 0
        # Approx average headcount (simplified: use active at start of month)
        active_start = await db.execute(
            select(func.count(Employee.id))
            .where(Employee.employment_start_date <= start_of_month.date())
            .where(Employee.termination_date.is_(None) | (Employee.termination_date >= start_of_month.date()))
        )
        active_count = active_start.scalar() or 1
        rate = (term_count / active_count) * 100 if active_count else 0
        turnover_rates.append(round(rate, 1))
    return TurnoverData(months=months, turnover_rates=turnover_rates)

@router.get("/leave-type-radar", response_model=ChartData)
async def leave_type_radar(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    # Days requested (approved) per leave type
    leave_types = ["vacation", "sick", "casual", "maternity"]
    data = []
    for lt in leave_types:
        try:
            lt_enum = LeaveType(lt)
            result = await db.execute(
                select(func.sum(LeaveRequest.days_requested))
                .where(LeaveRequest.leave_type == lt_enum)
                .where(LeaveRequest.status == LeaveStatus.APPROVED)
            )
            total = result.scalar() or 0
            data.append(float(total))
        except:
            data.append(0)
    return ChartData(
        labels=["Vacation", "Sick", "Casual", "Maternity"],
        datasets=[{"label": "Days Taken", "data": data, "backgroundColor": "rgba(91, 127, 255, 0.2)", "borderColor": "#5B7FFF"}]
    )

@router.get("/department-stats", response_model=List[DepartmentStat])
async def department_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    # Get distinct departments
    dept_result = await db.execute(select(Employee.department.distinct()).where(Employee.department.isnot(None)))
    departments = dept_result.scalars().all()
    stats = []
    for dept in departments:
        # Total employees active in this department
        emp_result = await db.execute(
            select(func.count(Employee.id))
            .where(Employee.department == dept, Employee.status == EmployeeStatus.ACTIVE)
        )
        total_emp = emp_result.scalar() or 0
        # Average salary
        salary_result = await db.execute(
            select(func.avg(Employee.base_salary))
            .where(Employee.department == dept, Employee.status == EmployeeStatus.ACTIVE)
        )
        avg_salary = float(salary_result.scalar() or 0)
        # Turnover rate (last 12 months) – simplified: terminated / total (active + terminated)
        terminated_result = await db.execute(
            select(func.count(Employee.id))
            .where(Employee.department == dept, Employee.termination_date.isnot(None))
            .where(Employee.termination_date >= date.today() - timedelta(days=365))
        )
        terminated = terminated_result.scalar() or 0
        turnover_rate = (terminated / (total_emp + terminated)) * 100 if (total_emp + terminated) > 0 else 0
        # Average attendance last 30 days for employees in this department
        att_result = await db.execute(
            select(func.avg(AttendanceRecord.hours_worked))
            .join(Employee, AttendanceRecord.employee_id == Employee.id)
            .where(Employee.department == dept, AttendanceRecord.date >= date.today() - timedelta(days=30))
        )
        avg_att = float(att_result.scalar() or 0)
        stats.append(DepartmentStat(
            department=dept,
            total_employees=total_emp,
            avg_salary=round(avg_salary, 2),
            turnover_rate=round(turnover_rate, 1),
            avg_attendance=round(avg_att, 1)
        ))
    return stats

@router.post("/export-pdf")
async def export_analytics_pdf(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_manager_or_admin)
):
    # Simulate async PDF generation
    # In production, use weasyprint or reportlab to generate PDF from HTML template
    # For now, return a task ID and simulate
    task_id = f"pdf_{datetime.now().timestamp()}"
    background_tasks.add_task(generate_pdf_report, task_id, current_user.email)
    return {"task_id": task_id, "status": "processing", "message": "PDF report will be emailed when ready"}

async def generate_pdf_report(task_id: str, email: str):
    # Simulate I/O (file generation, email)
    import asyncio
    await asyncio.sleep(5)
    print(f"PDF report {task_id} generated and sent to {email}")
    # In real implementation: create HTML, convert to PDF, attach to email
