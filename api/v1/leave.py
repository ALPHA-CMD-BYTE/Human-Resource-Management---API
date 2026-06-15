from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import date
from decimal import Decimal
from app.db.session import get_db
from app.models.leave import LeaveBalance, LeaveRequest, LeaveType, LeaveStatus
from app.models.employee import Employee
from app.models.user import User
from app.core.dependencies import get_current_user, get_current_manager_or_admin
from app.schemas.leave import LeaveBalanceOut, LeaveRequestCreate, LeaveRequestOut
from typing import List

router = APIRouter(prefix="/leave", tags=["Leave"])

async def get_employee_id(user: User, db: AsyncSession) -> int:
    result = await db.execute(select(Employee).where(Employee.user_id == user.id))
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(400, "User not linked to an employee record")
    return emp.id

@router.get("/balances", response_model=List[LeaveBalanceOut])
async def get_my_balances(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = await get_employee_id(current_user, db)
    result = await db.execute(select(LeaveBalance).where(LeaveBalance.employee_id == emp_id))
    balances = result.scalars().all()
    return [LeaveBalanceOut(leave_type=b.leave_type.value, available_days=b.available_days) for b in balances]

@router.post("/requests", response_model=LeaveRequestOut, status_code=201)
async def request_leave(
    req: LeaveRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = await get_employee_id(current_user, db)
    delta = req.end_date - req.start_date
    days = Decimal(delta.days + 1)
    try:
        leave_type_enum = LeaveType(req.leave_type.lower())
    except ValueError:
        raise HTTPException(400, f"Invalid leave type. Choose from {[t.value for t in LeaveType]}")
    # Check balance
    bal_result = await db.execute(
        select(LeaveBalance).where(
            and_(LeaveBalance.employee_id == emp_id, LeaveBalance.leave_type == leave_type_enum)
        )
    )
    balance = bal_result.scalar_one_or_none()
    if not balance or balance.available_days < days:
        raise HTTPException(400, f"Insufficient {req.leave_type} balance. Available: {balance.available_days if balance else 0}")
    new_req = LeaveRequest(
        employee_id=emp_id,
        leave_type=leave_type_enum,
        start_date=req.start_date,
        end_date=req.end_date,
        days_requested=days,
        reason=req.reason,
        status=LeaveStatus.PENDING
    )
    db.add(new_req)
    await db.commit()
    await db.refresh(new_req)
    return new_req

@router.get("/requests", response_model=List[LeaveRequestOut])
async def list_all_requests(
    status_filter: str = Query(None, description="pending, approved, rejected"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    query = select(LeaveRequest)
    if status_filter:
        try:
            status_enum = LeaveStatus(status_filter.lower())
            query = query.where(LeaveRequest.status == status_enum)
        except ValueError:
            pass
    query = query.order_by(LeaveRequest.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/requests/my", response_model=List[LeaveRequestOut])
async def my_requests(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = await get_employee_id(current_user, db)
    result = await db.execute(
        select(LeaveRequest).where(LeaveRequest.employee_id == emp_id).order_by(LeaveRequest.created_at.desc())
    )
    return result.scalars().all()

@router.patch("/requests/{request_id}/approve")
async def approve_leave(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == request_id))
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(404, "Leave request not found")
    if req.status != LeaveStatus.PENDING:
        raise HTTPException(400, "Request already processed")
    req.status = LeaveStatus.APPROVED
    req.approved_by = current_user.id
    await db.commit()
    # Deduct from balance
    bal_result = await db.execute(
        select(LeaveBalance).where(
            and_(LeaveBalance.employee_id == req.employee_id, LeaveBalance.leave_type == req.leave_type)
        )
    )
    balance = bal_result.scalar_one_or_none()
    if balance:
        balance.available_days -= req.days_requested
        await db.commit()
    return {"message": "Leave approved, balance updated"}

@router.patch("/requests/{request_id}/reject")
async def reject_leave(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    result = await db.execute(select(LeaveRequest).where(LeaveRequest.id == request_id))
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(404, "Leave request not found")
    if req.status != LeaveStatus.PENDING:
        raise HTTPException(400, "Request already processed")
    req.status = LeaveStatus.REJECTED
    req.approved_by = current_user.id
    await db.commit()
    return {"message": "Leave rejected"}
