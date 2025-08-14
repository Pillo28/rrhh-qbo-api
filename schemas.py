from __future__ import annotations
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, date

class PayrollLine(BaseModel):
    department_ref: Optional[str] = None
    class_ref: Optional[str] = None
    gross_amount: float = Field(ge=0)
    ss_contrib: float = Field(ge=0)
    income_tax: float = Field(ge=0)

class PayrollInput(BaseModel):
    period_end: str
    doc_number: str
    expense_account_id: str
    payroll_payable_id: str
    social_security_id: str
    lines: List[PayrollLine]

class EmployeeCreate(BaseModel):
    code: str
    full_name: str
    department_ref: Optional[str] = None
    class_ref: Optional[str] = None

class EmployeeOut(BaseModel):
    id: int
    code: str
    full_name: str
    department_ref: Optional[str]
    class_ref: Optional[str]
    class Config:
        from_attributes = True

class ClockInOut(BaseModel):
    employee_id: int
    when: Optional[datetime] = None

class LeavePolicyIn(BaseModel):
    name: str
    days_per_year: float = Field(ge=0)
    paid: bool = True

class LeaveRequestIn(BaseModel):
    employee_id: int
    policy_id: int
    start_date: date
    end_date: date
    reason: Optional[str] = ""

class AttendanceSummaryOut(BaseModel):
    employee_id: int
    hours_regular: float
    hours_overtime: float
    paid_absence_days: float
    unpaid_absence_days: float

class PayrollPreviewIn(BaseModel):
    gross_salary: float
    overtime_pay: float = 0.0
    unpaid_days: float = 0.0
    ina_agro_051: bool = False

class PayrollCloseCRIn(PayrollPreviewIn):
    doc_number: str
    period_end: str
