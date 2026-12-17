"""Pydantic models for extracted claim, policy and bill data."""
from datetime import date
from enum import Enum

from pydantic import BaseModel, Field

class ClaimStatus(str, Enum):
    rejected = "rejected"
    partially_paid = "partially_paid"
    paid = "paid"
    unknown = "unknown"

class PolicyInfo(BaseModel):
    insurer: str | None = None
    plan_name: str | None = None
    policy_number: str | None = None
    policy_start_date: date | None = None
    sum_insured: float | None = None

class BillLineItem(BaseModel):
    description: str
    amount: float

class HospitalBill(BaseModel):
    hospital_name: str | None = None
    admission_date: date | None = None
    discharge_date: date | None = None
    line_items: list[BillLineItem] = Field(default_factory=list)
    total_amount: float | None = None

class Deduction(BaseModel):
    description: str                  # what was deducted or denied
    amount: float | None = None       # rupee amount, if stated
    reason: str | None = None         # insurer's stated reason
    clause_cited: str | None = None   # clause the insurer pointed to, if any

class RejectionDetails(BaseModel):
    claim_number: str | None = None
    decision_date: date | None = None
    status: ClaimStatus = ClaimStatus.unknown
    total_claimed: float | None = None
    total_approved: float | None = None
    deductions: list[Deduction] = Field(default_factory=list)

class ClaimCase(BaseModel):
    """All facts pulled from the three uploaded documents."""
    policy: PolicyInfo = Field(default_factory=PolicyInfo)
    bill: HospitalBill = Field(default_factory=HospitalBill)
    rejection: RejectionDetails = Field(default_factory=RejectionDetails)
