from __future__ import annotations
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import AccountMapping

REQUIRED_CONCEPTS: List[str] = [
    "Sueldos Brutos",
    "SEM (Empleado)",
    "IVM (Empleado)",
    "BancoPopular(Trab) (Empleado)",
    "SEM (Patrono)",
    "IVM (Patrono)",
    "ROP (Patrono)",
    "FCL (Patrono)",
    "BancoPopular(Pat) (Patrono)",
    "FODESAF (Patrono)",
    "IMAS (Patrono)",
    "INA (Patrono)",
    "Nómina Neta por Pagar",
]

VALID_POSTING = {"Debit", "Credit"}

async def validate_account_mapping(db: AsyncSession, company_id: str) -> Tuple[bool, List[str]]:
    res = await db.execute(select(AccountMapping).where(AccountMapping.company_id == company_id))
    rows = {r.concept: r for r in res.scalars().all()}
    errors: List[str] = []
    for concept in REQUIRED_CONCEPTS:
        m = rows.get(concept)
        if not m:
            errors.append(f"Falta mapping para: {concept}")
            continue
        if not m.account_id or m.account_id == "<PENDIENTE>":
            errors.append(f"{concept}: account_id vacío o '<PENDIENTE>'")
        if m.posting_type not in VALID_POSTING:
            errors.append(f"{concept}: posting_type inválido (usa 'Debit' o 'Credit')")
    return (len(errors) == 0, errors)
