from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import CrRates

@dataclass
class PayrollCalcInput:
    gross_salary: float
    overtime_pay: float = 0.0
    unpaid_days: float = 0.0
    regional_ina_agro_051: bool = False

@dataclass
class PayrollCalcResult:
    gross: float
    employee_deductions: Dict[str, float]
    employer_contribs: Dict[str, float]
    net_pay: float
    employer_total_cost: float

async def get_current_rates(db: AsyncSession) -> CrRates:
    res = await db.execute(select(CrRates).order_by(CrRates.valid_from.desc()))
    row = res.scalars().first()
    if not row:
        raise RuntimeError("Faltan tasas CR (CrRates)")
    return row

async def compute_cr_payroll(db: AsyncSession, inp: PayrollCalcInput) -> PayrollCalcResult:
    r = await get_current_rates(db)
    base = max(inp.gross_salary + inp.overtime_pay, 0.0)
    base_adj = max(base - (base / 30.0) * inp.unpaid_days, 0.0)

    emp_sem = round(base_adj * r.sem_emp, 2)
    emp_ivm = round(base_adj * r.ivm_emp, 2)
    emp_bp  = round(base_adj * r.lpt_emp_bp, 2)

    er_sem = round(base_adj * r.sem_er, 2)
    er_ivm = round(base_adj * r.ivm_er, 2)
    er_rop = round(base_adj * r.rop_er, 2)
    er_fcl = round(base_adj * r.fcl_er, 2)
    er_bp  = round(base_adj * r.bp_er, 2)
    er_fodesaf = round(base_adj * r.fodesaf_er, 2)
    er_imas = round(base_adj * r.imas_er, 2)
    ina_rate = 0.005 if inp.regional_ina_agro_051 or r.ina_agro_051 else r.ina_er
    er_ina = round(base_adj * ina_rate, 2)

    emp_deds = {"SEM": emp_sem, "IVM": emp_ivm, "BancoPopular(Trab)": emp_bp}
    er_contribs = {"SEM": er_sem, "IVM": er_ivm, "ROP": er_rop, "FCL": er_fcl, "BancoPopular(Pat)": er_bp, "FODESAF": er_fodesaf, "IMAS": er_imas, "INA": er_ina}

    total_emp = sum(emp_deds.values())
    net = round(base_adj - total_emp, 2)
    employer_cost = round(base_adj + sum(er_contribs.values()), 2)

    return PayrollCalcResult(gross=round(base_adj, 2), employee_deductions=emp_deds, employer_contribs=er_contribs, net_pay=net, employer_total_cost=employer_cost)
