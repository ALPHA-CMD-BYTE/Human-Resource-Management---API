from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.employee import Employee
from app.models.payroll import PayrollItem, PayrollPeriod
from app.db.session import AsyncSessionLocal
from decimal import Decimal
import asyncio

async def process_payroll_background(period_id: int, month: int, year: int):
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Employee).where(Employee.status == "active"))
        employees = result.scalars().all()
        for emp in employees:
            bonus = emp.base_salary * Decimal("0.10")
            deductions = emp.base_salary * Decimal("0.15")
            net = emp.base_salary + bonus - deductions
            item = PayrollItem(
                employee_id=emp.id,
                period_id=period_id,
                base_salary=emp.base_salary,
                bonus=bonus,
                deductions=deductions,
                net_amount=net
            )
            db.add(item)
        await db.commit()
        # Simulate async I/O (email notification)
        await asyncio.sleep(1)
        print(f"Payroll processed for {len(employees)} employees for {month}/{year}")
