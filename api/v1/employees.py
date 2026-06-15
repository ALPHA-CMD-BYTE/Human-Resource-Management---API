from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.db.session import get_db
from app.models.employee import Employee, EmployeeStatus
from app.models.user import User
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeOut
from app.core.dependencies import get_current_admin, get_current_manager_or_admin
from app.core.security import get_password_hash
from typing import List, Optional
from datetime import date

router = APIRouter(prefix="/employees", tags=["Employees"])

@router.get("/", response_model=List[EmployeeOut])
async def list_employees(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin),
    department: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200)
):
    query = select(Employee)
    if department:
        query = query.where(Employee.department == department)
    if status:
        query = query.where(Employee.status == status)
    if search:
        query = query.where(
            or_(
                Employee.first_name.ilike(f"%{search}%"),
                Employee.last_name.ilike(f"%{search}%"),
                Employee.email.ilike(f"%{search}%")
            )
        )
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
async def create_employee(
    emp: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    # Check if user with same email exists
    result = await db.execute(select(User).where(User.email == emp.email))
    user = result.scalar_one_or_none()
    if not user:
        hashed = get_password_hash(emp.password)
        user = User(email=emp.email, hashed_password=hashed, role="employee", is_active=True)
        db.add(user)
        await db.flush()
    else:
        # Check if an employee record already exists for this user
        existing_emp = await db.execute(select(Employee).where(Employee.user_id == user.id))
        if existing_emp.scalar_one_or_none():
            raise HTTPException(400, "Employee already exists for this user")
    # Create employee
    new_emp = Employee(
        user_id=user.id,
        first_name=emp.first_name,
        last_name=emp.last_name,
        email=emp.email,
        department=emp.department,
        position=emp.position,
        employment_start_date=emp.employment_start_date,
        base_salary=emp.base_salary,
        phone=emp.phone,
        status=EmployeeStatus.ACTIVE
    )
    db.add(new_emp)
    await db.commit()
    await db.refresh(new_emp)
    return new_emp

@router.get("/{employee_id}", response_model=EmployeeOut)
async def get_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_manager_or_admin)
):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(404, "Employee not found")
    return emp

@router.patch("/{employee_id}", response_model=EmployeeOut)
async def update_employee(
    employee_id: int,
    emp_update: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(404, "Employee not found")
    for key, value in emp_update.dict(exclude_unset=True).items():
        setattr(emp, key, value)
    await db.commit()
    await db.refresh(emp)
    return emp

@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(404, "Employee not found")
    emp.status = EmployeeStatus.INACTIVE
    emp.termination_date = date.today()
    await db.commit()
