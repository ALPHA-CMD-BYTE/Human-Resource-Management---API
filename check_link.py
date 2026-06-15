import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.models.employee import Employee

async def check_link():
    async with AsyncSessionLocal() as db:
        user = await db.execute(select(User).where(User.email == 'osman@company.com'))
        user_obj = user.scalar_one_or_none()
        if not user_obj:
            print("User not found")
            return
        emp = await db.execute(select(Employee).where(Employee.user_id == user_obj.id))
        emp_obj = emp.scalar_one_or_none()
        if emp_obj:
            print(f"Employee found: {emp_obj.first_name} {emp_obj.last_name}, ID: {emp_obj.id}")
        else:
            print("No employee record linked to this user. Please create employee via POST /api/v1/employees")

asyncio.run(check_link())
