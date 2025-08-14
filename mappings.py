from __future__ import annotations
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from .db import get_db
from .models import AccountMapping
from .config import settings

router = APIRouter(prefix="/account-mapping", tags=["account-mapping"])

class MappingIn(BaseModel):
    concept: str
    account_id: str
    posting_type: str  # 'Debit' | 'Credit'
    class_ref: Optional[str] = None
    department_ref: Optional[str] = None

class MappingOut(MappingIn):
    id: int

SEED_CONCEPTS = [
    ("Sueldos Brutos", "Debit"),
    ("SEM (Empleado)", "Credit"),
    ("IVM (Empleado)", "Credit"),
    ("BancoPopular(Trab) (Empleado)", "Credit"),
    ("SEM (Patrono)", "Debit"),
    ("IVM (Patrono)", "Debit"),
    ("ROP (Patrono)", "Debit"),
    ("FCL (Patrono)", "Debit"),
    ("BancoPopular(Pat) (Patrono)", "Debit"),
    ("FODESAF (Patrono)", "Debit"),
    ("IMAS (Patrono)", "Debit"),
    ("INA (Patrono)", "Debit"),
    ("Nómina Neta por Pagar", "Credit"),
]

@router.post("/seed", response_model=List[MappingOut])
async def seed_defaults(db: AsyncSession = Depends(get_db)):
    company_id = settings.DEFAULT_REALM_ID
    if not company_id:
        raise HTTPException(status_code=400, detail="Configura QBO_REALM_ID")
    created = []
    for concept, posting_type in SEED_CONCEPTS:
        res = await db.execute(select(AccountMapping).where(AccountMapping.company_id == company_id, AccountMapping.concept == concept))
        row = res.scalar_one_or_none()
        if not row:
            row = AccountMapping(company_id=company_id, concept=concept, posting_type=posting_type, account_id="<PENDIENTE>", class_ref=None, department_ref=None)
            db.add(row)
            await db.flush()
            await db.refresh(row)
            created.append(row)
    await db.commit()
    return [MappingOut(id=r.id, concept=r.concept, account_id=r.account_id, posting_type=r.posting_type, class_ref=r.class_ref, department_ref=r.department_ref) for r in created]

@router.get("/", response_model=List[MappingOut])
async def list_mappings(db: AsyncSession = Depends(get_db)):
    company_id = settings.DEFAULT_REALM_ID
    res = await db.execute(select(AccountMapping).where(AccountMapping.company_id == company_id))
    rows = res.scalars().all()
    return [MappingOut(id=r.id, concept=r.concept, account_id=r.account_id, posting_type=r.posting_type, class_ref=r.class_ref, department_ref=r.department_ref) for r in rows]

@router.patch("/{mapping_id}", response_model=MappingOut)
async def update_mapping(mapping_id: int, payload: MappingIn, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(AccountMapping).where(AccountMapping.id == mapping_id))
    row = res.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Mapping no encontrado")
    row.concept = payload.concept
    row.account_id = payload.account_id
    row.posting_type = payload.posting_type
    row.class_ref = payload.class_ref
    row.department_ref = payload.department_ref
    await db.commit()
    await db.refresh(row)
    return MappingOut(id=row.id, concept=row.concept, account_id=row.account_id, posting_type=row.posting_type, class_ref=row.class_ref, department_ref=row.department_ref)
