from sqlalchemy import select
from .payroll_rules_cr import compute_cr_payroll, PayrollCalcInput
from .models import AccountMapping

async def build_cr_journal_entry(db, company_id: str, gross_salary: float, overtime: float, unpaid_days: float, ina_agro_051: bool, doc_number: str, period_end: str):
    calc = await compute_cr_payroll(db, PayrollCalcInput(gross_salary=gross_salary, overtime_pay=overtime, unpaid_days=unpaid_days, regional_ina_agro_051=ina_agro_051))

    res = await db.execute(select(AccountMapping).where(AccountMapping.company_id == company_id))
    mappings = {m.concept: m for m in res.scalars().all()}

    def map_line(concept: str, amount: float):
        m = mappings.get(concept)
        if not m:
            raise ValueError(f"No hay cuenta mapeada para {concept}")
        detail = {"PostingType": m.posting_type, "AccountRef": {"value": m.account_id}}
        if m.class_ref:
            detail["ClassRef"] = {"value": m.class_ref}
        if m.department_ref:
            detail["DepartmentRef"] = {"value": m.department_ref}
        return {"DetailType": "JournalEntryLineDetail", "Amount": round(amount, 2), "Description": concept, "JournalEntryLineDetail": detail}

    lines = []
    lines.append(map_line("Sueldos Brutos", calc.gross))
    for concept, amt in calc.employee_deductions.items():
        lines.append(map_line(f"{concept} (Empleado)", amt))
    for concept, amt in calc.employer_contribs.items():
        lines.append(map_line(f"{concept} (Patrono)", amt))
    lines.append(map_line("Nómina Neta por Pagar", calc.net_pay))

    return {"TxnDate": period_end, "DocNumber": doc_number, "Line": lines}
