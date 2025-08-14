from __future__ import annotations
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, BigInteger, DateTime, Date, Boolean, Float, ForeignKey
from .db import Base

class CompanyAuth(Base):
    __tablename__ = "company_auth"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(120), index=True)
    realm_id: Mapped[str] = mapped_column(String(32), index=True)
    access_token: Mapped[str] = mapped_column(String(4000))
    refresh_token: Mapped[str] = mapped_column(String(4000))
    token_type: Mapped[str] = mapped_column(String(32), default="bearer")
    expires_in: Mapped[int] = mapped_column(BigInteger)
    obtained_at: Mapped[int] = mapped_column(BigInteger)

class Employee(Base):
    __tablename__ = "employee"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    department_ref: Mapped[str | None] = mapped_column(String(32), nullable=True)
    class_ref: Mapped[str | None] = mapped_column(String(32), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class TimeEntry(Base):
    __tablename__ = "time_entry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employee.id"), index=True)
    clock_in: Mapped["datetime"] = mapped_column(DateTime(timezone=True))
    clock_out: Mapped["datetime | None"] = mapped_column(DateTime(timezone=True), nullable=True)
    hours: Mapped[float | None] = mapped_column(Float, nullable=True)

class LeavePolicy(Base):
    __tablename__ = "leave_policy"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    days_per_year: Mapped[float] = mapped_column(Float)
    paid: Mapped[bool] = mapped_column(Boolean, default=True)

class LeaveRequest(Base):
    __tablename__ = "leave_request"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employee.id"), index=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("leave_policy.id"), index=True)
    start_date: Mapped["date"] = mapped_column(Date)
    end_date: Mapped["date"] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    reason: Mapped[str] = mapped_column(String(250), default="")
    paid: Mapped[bool] = mapped_column(Boolean, default=True)

class CrRates(Base):
    __tablename__ = "cr_rates"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    valid_from: Mapped["date"] = mapped_column(Date, index=True)
    sem_emp: Mapped[float] = mapped_column(Float)
    ivm_emp: Mapped[float] = mapped_column(Float)
    lpt_emp_bp: Mapped[float] = mapped_column(Float)
    sem_er: Mapped[float] = mapped_column(Float)
    ivm_er: Mapped[float] = mapped_column(Float)
    rop_er: Mapped[float] = mapped_column(Float)
    fcl_er: Mapped[float] = mapped_column(Float)
    bp_er: Mapped[float] = mapped_column(Float)
    fodesaf_er: Mapped[float] = mapped_column(Float)
    imas_er: Mapped[float] = mapped_column(Float)
    ina_er: Mapped[float] = mapped_column(Float)
    ina_agro_051: Mapped[bool] = mapped_column(Boolean, default=False)

class AccountMapping(Base):
    __tablename__ = "account_mapping"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[str] = mapped_column(String(64), index=True)
    concept: Mapped[str] = mapped_column(String(64), index=True)
    account_id: Mapped[str] = mapped_column(String(32))
    posting_type: Mapped[str] = mapped_column(String(10))
    class_ref: Mapped[str | None] = mapped_column(String(32), nullable=True)
    department_ref: Mapped[str | None] = mapped_column(String(32), nullable=True)
