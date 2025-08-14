from __future__ import annotations
from datetime import datetime
from dateutil import tz
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import TimeEntry

TZ = tz.gettz("America/Costa_Rica")

async def clock_in(*, db: AsyncSession, employee_id: int, when: datetime | None = None) -> TimeEntry:
    when = (when or datetime.now(tz=TZ)).astimezone(tz=TZ)
    entry = TimeEntry(employee_id=employee_id, clock_in=when)
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry

async def clock_out(*, db: AsyncSession, employee_id: int, when: datetime | None = None) -> TimeEntry:
    when = (when or datetime.now(tz=TZ)).astimezone(tz=TZ)
    res = await db.execute(
        select(TimeEntry).where(TimeEntry.employee_id == employee_id, TimeEntry.clock_out.is_(None)).order_by(TimeEntry.id.desc())
    )
    last = res.scalar_one_or_none()
    if not last:
        raise ValueError("No hay fichaje abierto para cerrar")
    last.clock_out = when
    delta = (last.clock_out - last.clock_in).total_seconds() / 3600
    last.hours = round(max(delta, 0), 2)
    await db.commit()
    await db.refresh(last)
    return last
