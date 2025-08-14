from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import RedirectResponse
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date, datetime
from .config import settings
from .qbo_client import QBOClient
from .schemas import PayrollInput, PayrollPreviewIn, PayrollCloseCRIn, EmployeeCreate, EmployeeOut, ClockInOut, LeavePolicyIn, LeaveRequestIn, AttendanceSummaryOut
from .payroll import build_journal_entry
from .db import get_db, Base, engine, SessionLocal
from .repos import TokenRepo
from .models import Employee, TimeEntry, LeavePolicy, LeaveRequest, CrRates
from .attendance import clock_in as svc_clock_in, clock_out as svc_clock_out
from .leave import create_policy as svc_create_policy, request_leave as svc_request_leave, approve_leave as svc_approve_leave
from .payroll_rules_cr import PayrollCalcInput, compute_cr_payroll
from .payroll_cr_to_qbo import build_cr_journal_entry
from .mappings import router as mappings_router
from .mapping_validator import validate_account_mapping
from .journal_validation import assert_balanced

app = FastAPI(title="RRHH + QBO API (MVP)")
app.include_router(mappings_router)

SCOPES = ["com.intuit.quickbooks.accounting"]

@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Seed tasas CR 2025 si no existen
    async with SessionLocal() as s:
        res = await s.execute(select(CrRates).where(CrRates.valid_from == date(2025,1,1)))
        if not res.scalar_one_or_none():
            s.add(CrRates(valid_from=date(2025,1,1),
                          sem_emp=0.055, ivm_emp=0.0417, lpt_emp_bp=0.01,
                          sem_er=0.0925, ivm_er=0.0542, rop_er=0.0325, fcl_er=0.015,
                          bp_er=0.0025, fodesaf_er=0.05, imas_er=0.005, ina_er=0.015))
            await s.commit()

@app.get("/")
async def root():
    return {"ok": True, "qbo_env": settings.QBO_ENV}

@app.get("/auth/connect")
async def auth_connect(state: Optional[str] = None):
    url = QBOClient.auth_url(state or "state-demo", SCOPES)
    return RedirectResponse(url)

@app.get("/auth/callback")
async def auth_callback(code: str, state: str, realmId: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    tokens = await QBOClient.exchange_code_for_tokens(code)
    user_id = "demo-user"
    if not realmId and not settings.DEFAULT_REALM_ID:
        raise HTTPException(status_code=400, detail="Falta realmId; Intuit lo envía en el callback")
    realm = realmId or settings.DEFAULT_REALM_ID
    repo = TokenRepo(db)
    await repo.upsert_tokens(user_id=user_id, realm_id=realm, token=tokens)
    return {"connected": True, "realmId": realm, "scopes": SCOPES}

@app.post("/catalog/accounts")
@app.get("/catalog/accounts")
async def list_accounts(db: AsyncSession = Depends(get_db)):
    user_id = "demo-user"
    realm_id = settings.DEFAULT_REALM_ID
    if not realm_id:
        raise HTTPException(status_code=400, detail="Configura QBO_REALM_ID")
    client = QBOClient(realm_id=realm_id, user_id=user_id, db=db)
    try:
        acc = await client.get_accounts()
        return acc
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/catalog/classes")
async def list_classes(db: AsyncSession = Depends(get_db)):
    user_id = "demo-user"
    realm_id = settings.DEFAULT_REALM_ID
    if not realm_id:
        raise HTTPException(status_code=400, detail="Configura QBO_REALM_ID")
    client = QBOClient(realm_id=realm_id, user_id=user_id, db=db)
    return await client.get_classes()

@app.get("/catalog/departments")
async def list_departments(db: AsyncSession = Depends(get_db)):
    user_id = "demo-user"
    realm_id = settings.DEFAULT_REALM_ID
    if not realm_id:
        raise HTTPException(status_code=400, detail="Configura QBO_REALM_ID")
    client = QBOClient(realm_id=realm_id, user_id=user_id, db=db)
    return await client.get_departments()

@app.post("/employees", response_model=EmployeeOut)
async def create_employee(payload: EmployeeCreate, db: AsyncSession = Depends(get_db)):
    e = Employee(code=payload.code, full_name=payload.full_name, department_ref=payload.department_ref, class_ref=payload.class_ref)
    db.add(e)
    await db.commit()
    await db.refresh(e)
    return e

@app.post("/attendance/clock-in")
async def attendance_clock_in(payload: ClockInOut, db: AsyncSession = Depends(get_db)):
    entry = await svc_clock_in(db=db, employee_id=payload.employee_id, when=payload.when)
    return {"ok": True, "entry_id": entry.id}

@app.post("/attendance/clock-out")
async def attendance_clock_out(payload: ClockInOut, db: AsyncSession = Depends(get_db)):
    entry = await svc_clock_out(db=db, employee_id=payload.employee_id, when=payload.when)
    return {"ok": True, "entry_id": entry.id, "hours": entry.hours}

@app.post("/leave/policies")
async def create_leave_policy(payload: LeavePolicyIn, db: AsyncSession = Depends(get_db)):
    pol = await svc_create_policy(db=db, name=payload.name, days_per_year=payload.days_per_year, paid=payload.paid)
    return pol

@app.post("/leave/requests")
async def request_leave(payload: LeaveRequestIn, db: AsyncSession = Depends(get_db)):
    req = await svc_request_leave(db=db, employee_id=payload.employee_id, policy_id=payload.policy_id, start=payload.start_date, end=payload.end_date, reason=payload.reason or "")
    return req

@app.post("/leave/{request_id}/approve")
async def approve_leave(request_id: int, db: AsyncSession = Depends(get_db)):
    req = await svc_approve_leave(db=db, request_id=request_id)
    return req

@app.get("/attendance/summary", response_model=AttendanceSummaryOut)
async def attendance_summary(employee_id: int, start: date, end: date, db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(func.coalesce(func.sum(TimeEntry.hours), 0)).where(
            TimeEntry.employee_id == employee_id,
            TimeEntry.clock_in >= datetime.combine(start, datetime.min.time()),
            TimeEntry.clock_in <= datetime.combine(end, datetime.max.time()),
        )
    )
    total_hours = float(res.scalar() or 0)
    total_days = (end - start).days + 1
    regular_hours_cap = total_days * 8.0
    overtime = max(total_hours - regular_hours_cap, 0.0)
    regular = max(total_hours - overtime, 0.0)

    # leave summary simplified: count approved requests overlapping window
    res2 = await db.execute(select(LeaveRequest).where(LeaveRequest.employee_id == employee_id, LeaveRequest.status == "APPROVED", LeaveRequest.start_date <= end, LeaveRequest.end_date >= start))
    leaves = res2.scalars().all()
    paid_days = 0.0
    unpaid_days = 0.0
    for r in leaves:
        overlap_start = max(start, r.start_date)
        overlap_end = min(end, r.end_date)
        days = (overlap_end - overlap_start).days + 1
        if days > 0:
            if r.paid:
                paid_days += days
            else:
                unpaid_days += days

    return AttendanceSummaryOut(employee_id=employee_id, hours_regular=round(regular, 2), hours_overtime=round(overtime, 2), paid_absence_days=round(paid_days, 2), unpaid_absence_days=round(unpaid_days, 2))

@app.post("/payroll/preview-cr")
async def payroll_preview_cr(payload: PayrollPreviewIn, db: AsyncSession = Depends(get_db)):
    res = await compute_cr_payroll(db, PayrollCalcInput(gross_salary=payload.gross_salary, overtime_pay=payload.overtime_pay, unpaid_days=payload.unpaid_days, regional_ina_agro_051=payload.ina_agro_051))
    return res.__dict__

@app.post("/payroll/close-period-cr")
async def close_period_cr(payload: PayrollCloseCRIn, db: AsyncSession = Depends(get_db)):
    user_id = "demo-user"
    realm_id = settings.DEFAULT_REALM_ID
    if not realm_id:
        raise HTTPException(status_code=400, detail="Configura QBO_REALM_ID")

    ok, errs = await validate_account_mapping(db, company_id=realm_id)
    if not ok:
        raise HTTPException(status_code=400, detail={"mapping_errors": errs})

    je_payload = await build_cr_journal_entry(db=db, company_id=realm_id, gross_salary=payload.gross_salary, overtime=payload.overtime_pay, unpaid_days=payload.unpaid_days, ina_agro_051=payload.ina_agro_051, doc_number=payload.doc_number, period_end=payload.period_end)

    balanced, totals = assert_balanced(je_payload)
    if not balanced:
        raise HTTPException(status_code=400, detail={"message": "El asiento no cuadra (Debe != Haber)", "totals": totals})

    client = QBOClient(realm_id=realm_id, user_id=user_id, db=db)
    try:
        result = await client.create_journal_entry(je_payload)
        return {"posted": True, "qbo_response": result, "totals": totals}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
