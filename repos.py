from __future__ import annotations
from typing import Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import CompanyAuth

class TokenRepo:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upsert_tokens(self, *, user_id: str, realm_id: str, token: Dict[str, Any]) -> CompanyAuth:
        row = await self.get(user_id=user_id, realm_id=realm_id)
        if row:
            row.access_token = token["access_token"]
            row.refresh_token = token.get("refresh_token", row.refresh_token)
            row.token_type = token.get("token_type", "bearer")
            row.expires_in = int(token.get("expires_in", 3600))
            row.obtained_at = int(token.get("obtained_at", 0))
            await self.db.flush()
            await self.db.commit()
            await self.db.refresh(row)
            return row
        row = CompanyAuth(
            user_id=user_id, realm_id=realm_id,
            access_token=token["access_token"],
            refresh_token=token["refresh_token"],
            token_type=token.get("token_type", "bearer"),
            expires_in=int(token.get("expires_in", 3600)),
            obtained_at=int(token.get("obtained_at", 0)),
        )
        self.db.add(row)
        await self.db.commit()
        await self.db.refresh(row)
        return row

    async def get(self, *, user_id: str, realm_id: str) -> Optional[CompanyAuth]:
        res = await self.db.execute(
            select(CompanyAuth).where(CompanyAuth.user_id == user_id, CompanyAuth.realm_id == realm_id)
        )
        return res.scalar_one_or_none()
