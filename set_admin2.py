import asyncio
from sqlalchemy import update
from app.db.session import AsyncSessionLocal
from app.models.user import User

async def set_admin():
    async with AsyncSessionLocal() as db:
        stmt = update(User).where(User.email == "osman@gmail.com").values(role="admin")
        await db.execute(stmt)
        await db.commit()
        print("Role updated to admin for osman@gmail.com")

asyncio.run(set_admin())
