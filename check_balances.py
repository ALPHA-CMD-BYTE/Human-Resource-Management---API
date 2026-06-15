import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.employee import Employee
from app.models.leave import LeaveBalance

async def check_balances():
    async with AsyncSessionLocal() as db:
        # Get the employee
        emp = await db.execute(select(Employee).where(Employee.email == 'osman@company.com'))
        emp_obj = emp.scalar_one_or_none()
        if not emp_obj:
            print("No employee found with email osman@company.com")
            return
        print(f"Employee ID: {emp_obj.id}")
        # Get balances
        balances = await db.execute(select(LeaveBalance).where(LeaveBalance.employee_id == emp_obj.id))
        bal_list = balances.scalars().all()
        if not bal_list:
            print("No leave balances found. Run init_balances.py after creating employee.")
        else:
            for b in bal_list:
                print(f"{b.leave_type.value}: {b.available_days} days")

asyncio.run(check_balances())
