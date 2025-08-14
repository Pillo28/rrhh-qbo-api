from __future__ import annotations
from typing import Dict, Any, Tuple

EPS = 0.01

def totals_by_side(journal_payload: Dict[str, Any]) -> Tuple[float, float]:
    debit = 0.0
    credit = 0.0
    for line in journal_payload.get("Line", []):
        detail = line.get("JournalEntryLineDetail", {})
        posting = detail.get("PostingType")
        amount = float(line.get("Amount", 0))
        if posting == "Debit":
            debit += amount
        elif posting == "Credit":
            credit += amount
    return round(debit, 2), round(credit, 2)

def assert_balanced(journal_payload: Dict[str, Any]) -> Tuple[bool, Dict[str, float]]:
    debit, credit = totals_by_side(journal_payload)
    diff = round(abs(debit - credit), 2)
    return (diff <= EPS, {"debit": debit, "credit": credit, "diff": diff})
