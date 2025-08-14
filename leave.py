from __future__ import annotations
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import LeavePolicy, LeaveRequest

async def create_policy(*, db: AsyncSession, name: str, days_per_year: float, paid: bool) -> LeavePolicy:
    pol = LeavePolicy(name=name, days_per_year=days_per_year, paid=paid)
    db.add(pol)
    await db.commit()
    await db.refresh(pol)
    return pol

async def request_leave(*, db: AsyncSession, employee_id: int, policy_id: int, start: date, end: date, reason: str = "") -> LeaveRequest:
    if end < start:
        raise ValueError("Rango inválido")
    # copy paid flag to request for easy reporting
    pol = (await db.execute(select(LeavePolicy).where(LeavePolicy.id == policy_id))).scalar_one()
    req = LeaveRequest(employee_id=employee_id, policy_id=policy_id, start_date=start, end_date=end, reason=reason, status="PENDING", paid=pol.paid)
    db.add(req)
    await db.commit()
    await db.refresh(req)
    return req

async def approve_leave(*, db: AsyncSession, request_id: int) -> LeaveRequest:
    req = (await db.execute(select(LeaveRequest).where(LeaveRequest.id == request_id))).scalar_one_or_none()
    if not req:
        raise ValueError("Solicitud no encontrada")
    req.status = "APPROVED"
    await db.commit()
    await db.refresh(req)
    return req
