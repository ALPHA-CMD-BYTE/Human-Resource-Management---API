import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User

async def check_role():
    async with AsyncSessionLocal() as db:
        # Check both possible emails
        for email in ['osman@gmail.com', 'osman@company.com']:
            result = await db.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()
            if user:
                print(f"Email: {user.email}, Role: {user.role}")
            else:
                print(f"Email {email} not found")

asyncio.run(check_role())
