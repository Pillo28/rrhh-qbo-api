from __future__ import annotations
import time
from typing import Any, Dict
import httpx
from .config import settings
from .repos import TokenRepo
from sqlalchemy.ext.asyncio import AsyncSession

class QBOClient:
    def __init__(self, realm_id: str, user_id: str, db: AsyncSession):
        self.realm_id = realm_id
        self.user_id = user_id
        self.db = db
        self.repo = TokenRepo(db)

    @staticmethod
    def auth_url(state: str, scopes: list[str]) -> str:
        from urllib.parse import urlencode
        params = {
            "client_id": settings.INTUIT_CLIENT_ID,
            "response_type": "code",
            "scope": " ".join(scopes),
            "redirect_uri": settings.INTUIT_REDIRECT_URI,
            "state": state,
        }
        return f"{settings.OAUTH_AUTHORIZE_URL}?{urlencode(params)}"

    @staticmethod
    async def exchange_code_for_tokens(code: str) -> Dict[str, Any]:
        data = {"grant_type": "authorization_code", "code": code, "redirect_uri": settings.INTUIT_REDIRECT_URI}
        auth = (settings.INTUIT_CLIENT_ID, settings.INTUIT_CLIENT_SECRET)
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(settings.OAUTH_TOKEN_URL, data=data, auth=auth)
            r.raise_for_status()
            tok = r.json()
            tok["obtained_at"] = int(time.time())
            return tok

    async def _get_token(self) -> Dict[str, Any]:
        row = await self.repo.get(user_id=self.user_id, realm_id=self.realm_id)
        if not row:
            raise RuntimeError("Usuario/empresa no conectados a QBO")
        return {
            "access_token": row.access_token,
            "refresh_token": row.refresh_token,
            "token_type": row.token_type,
            "expires_in": row.expires_in,
            "obtained_at": row.obtained_at,
        }

    async def refresh_tokens(self) -> Dict[str, Any]:
        current = await self.repo.get(user_id=self.user_id, realm_id=self.realm_id)
        if not current:
            raise RuntimeError("No hay token para refrescar")
        data = {"grant_type": "refresh_token", "refresh_token": current.refresh_token}
        auth = (settings.INTUIT_CLIENT_ID, settings.INTUIT_CLIENT_SECRET)
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(settings.OAUTH_TOKEN_URL, data=data, auth=auth)
            r.raise_for_status()
            tok = r.json()
            tok["obtained_at"] = int(time.time())
            # persist
            current.access_token = tok["access_token"]
            current.refresh_token = tok.get("refresh_token", current.refresh_token)
            current.expires_in = int(tok.get("expires_in", current.expires_in))
            current.obtained_at = int(tok.get("obtained_at", current.obtained_at))
            await self.db.commit()
            return tok

    async def _authorized_client(self) -> httpx.AsyncClient:
        token = await self._get_token()
        expires_in = int(token.get("expires_in", 3600))
        obtained_at = int(token.get("obtained_at", 0))
        if time.time() > obtained_at + expires_in - 60:
            token = await self.refresh_tokens()
        headers = {
            "Authorization": f"Bearer {token['access_token']}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        return httpx.AsyncClient(base_url=f"{settings.qbo_api_base}/{self.realm_id}", headers=headers, timeout=30)

    async def create_journal_entry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        minor = 76
        async with await self._authorized_client() as client:
            r = await client.post(f"/journalentry?minorversion={minor}", json=payload)
            r.raise_for_status()
            return r.json()

    async def get_accounts(self) -> Dict[str, Any]:
        async with await self._authorized_client() as client:
            r = await client.get("/query", params={"query": "select * from Account"})
            r.raise_for_status()
            return r.json()

    async def get_classes(self) -> Dict[str, Any]:
        async with await self._authorized_client() as client:
            r = await client.get("/query", params={"query": "select * from Class"})
            r.raise_for_status()
            return r.json()

    async def get_departments(self) -> Dict[str, Any]:
        async with await self._authorized_client() as client:
            r = await client.get("/query", params={"query": "select * from Department"})
            r.raise_for_status()
            return r.json()
