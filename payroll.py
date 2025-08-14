from typing import Dict, Any
from .schemas import PayrollInput

def build_journal_entry(payload: PayrollInput) -> Dict[str, Any]:
    total_gross = sum(l.gross_amount for l in payload.lines)
    total_ss = sum(l.ss_contrib for l in payload.lines)
    total_tax = sum(l.income_tax for l in payload.lines)
    net_payable = round(total_gross - total_ss - total_tax, 2)

    lines = []
    for l in payload.lines:
        line = {
            "DetailType": "JournalEntryLineDetail",
            "Amount": round(l.gross_amount, 2),
            "Description": "Sueldos brutos",
            "JournalEntryLineDetail": {
                "PostingType": "Debit",
                "AccountRef": {"value": payload.expense_account_id},
            },
        }
        if l.department_ref:
            line["JournalEntryLineDetail"]["DepartmentRef"] = {"value": l.department_ref}
        if l.class_ref:
            line["JournalEntryLineDetail"]["ClassRef"] = {"value": l.class_ref}
        lines.append(line)

    if total_ss > 0:
        lines.append({
            "DetailType": "JournalEntryLineDetail",
            "Amount": round(total_ss, 2),
            "Description": "Cargas sociales",
            "JournalEntryLineDetail": {"PostingType": "Credit", "AccountRef": {"value": payload.social_security_id}},
        })

    if total_tax > 0:
        lines.append({
            "DetailType": "JournalEntryLineDetail",
            "Amount": round(total_tax, 2),
            "Description": "Impuesto sobre la renta retenido",
            "JournalEntryLineDetail": {"PostingType": "Credit", "AccountRef": {"value": payload.payroll_payable_id}},
        })

    lines.append({
        "DetailType": "JournalEntryLineDetail",
        "Amount": round(net_payable, 2),
        "Description": "Nómina neta por pagar",
        "JournalEntryLineDetail": {"PostingType": "Credit", "AccountRef": {"value": payload.payroll_payable_id}},
    })

    return {"TxnDate": payload.period_end, "DocNumber": payload.doc_number, "Line": lines}
