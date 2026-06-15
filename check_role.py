import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User

async def check_admin():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.email == "osman@company.com"))
        user = result.scalar_one_or_none()
        if user:
            print(f"User: {user.email}, Role: {user.role}")
        else:
            print("User not found")

asyncio.run(check_admin())
