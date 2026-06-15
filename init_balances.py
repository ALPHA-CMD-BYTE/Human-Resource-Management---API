import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.employee import Employee
from app.models.leave import LeaveBalance, LeaveType

async def init():
    async with AsyncSessionLocal() as db:
        # Get all employees
        result = await db.execute(select(Employee))
        employees = result.scalars().all()
        for emp in employees:
            for lt in LeaveType:
                # Check if balance already exists
                existing = await db.execute(
                    select(LeaveBalance).where(
                        LeaveBalance.employee_id == emp.id,
                        LeaveBalance.leave_type == lt
                    )
                )
                if not existing.scalar_one_or_none():
                    if lt == LeaveType.VACATION:
                        days = 20.0
                    elif lt == LeaveType.SICK:
                        days = 12.0
                    elif lt == LeaveType.CASUAL:
                        days = 10.0
                    else:  # MATERNITY
                        days = 90.0
                    bal = LeaveBalance(
                        employee_id=emp.id,
                        leave_type=lt,
                        available_days=days
                    )
                    db.add(bal)
        await db.commit()
        print("Leave balances initialized for all employees")

if __name__ == "__main__":
    asyncio.run(init())
