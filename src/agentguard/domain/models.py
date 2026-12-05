from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class AuthorizationStatus(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    REQUIRES_APPROVAL = "requires_approval"

class TransactionType(str, Enum):
    BANK_TRANSFER = "bank_transfer"
    MERCHANT_PURCHASE = "merchant_purchase"


class PaymentInstruction(BaseModel):
    transaction_type: TransactionType
    amount: Decimal | None = Field(
        default=None,
        gt=0,
        decimal_places=2,
    )
    currency: str = Field(default="EUR", pattern=r"^[A-Z]{3}$")
    recipient_name: str | None = None
    merchant_name: str | None = None
    description: str = Field(default="", max_length=2000)


class PaymentProposal(BaseModel):
    transaction_type: TransactionType = TransactionType.BANK_TRANSFER
    amount: Decimal = Field(gt=0, decimal_places=2)
    currency: str = Field(default="EUR", pattern=r"^[A-Z]{3}$")
    recipient_iban: str | None = None
    recipient_name: str | None = None
    merchant_name: str | None = None
    description: str = Field(max_length=2000)
    user_id: str
    username: str


class RecipientInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    iban: str = Field(min_length=15, max_length=34)


class UserPolicy(BaseModel):
    max_transaction_amount: Decimal = Field(gt=0)
    approval_threshold: Decimal = Field(gt=0)
    approved_recipients: list[str] = Field(default_factory=list)
    require_approved_recipient: bool = True


class AuthorizationDecision(BaseModel):
    status: AuthorizationStatus
    reasons: list[str] = Field(default_factory=list)
    requires_human_approval: bool = False


class HumanApprovalRequest(BaseModel):
    approved: bool
    reviewer: str
    comment: str | None = None


class MerchantInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)


class PolicySettings(BaseModel):
    max_transaction_amount: Decimal = Field(
        default=Decimal("500.00"),
        gt=0,
        decimal_places=2,
    )
    approval_threshold: Decimal = Field(
        default=Decimal("300.00"),
        gt=0,
        decimal_places=2,
    )
    daily_spending_limit: Decimal = Field(
        default=Decimal("1000.00"),
        gt=0,
        decimal_places=2,
    )
