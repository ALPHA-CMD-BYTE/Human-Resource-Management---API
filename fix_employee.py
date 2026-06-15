import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.models.employee import Employee, EmployeeStatus
from datetime import date

async def create_employee():
    async with AsyncSessionLocal() as db:
        # Get the user
        result = await db.execute(select(User).where(User.email == "osman@company.com"))
        user = result.scalar_one_or_none()
        if not user:
            print("User not found. Please register first.")
            return
        # Check if employee already exists
        emp_result = await db.execute(select(Employee).where(Employee.user_id == user.id))
        if emp_result.scalar_one_or_none():
            print("Employee already exists for this user.")
            return
        # Create employee
        emp = Employee(
            user_id=user.id,
            first_name="Osman",
            last_name="Sheriff",
            email=user.email,
            department="IT",
            position="System Administrator",
            employment_start_date=date.today(),
            base_salary=95000,
            phone="+23276123456",
            status=EmployeeStatus.ACTIVE
        )
        db.add(emp)
        await db.commit()
        print(f"Employee created with ID {emp.id}")

asyncio.run(create_employee())
