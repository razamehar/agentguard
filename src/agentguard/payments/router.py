from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from agentguard.security.auth import require_auth
from agentguard.core.payment_helpers import (
    get_payment_or_404,
    update_payment_with_audit,
)

from agentguard.payments.service import (
    confirm_payment_proposal,
    create_payment,
    execute_payment,
    select_merchant,
    verify_payment_otp,
)


router = APIRouter(tags=["Payment Proposals"])

def require_payment_owner(payment_id: str, claims: dict):
    payment = get_payment_or_404(payment_id)

    if payment["proposal"].user_id != claims.get("sub"):
        raise HTTPException(
            status_code=403,
            detail="You are not authorised to access this payment.",
        )

    return payment

class MerchantSelection(BaseModel):
    merchant_id: str

class OTPVerificationRequest(BaseModel):
    code: str = Field(pattern=r"^\d{6}$")


@router.post("/payments/{payment_id}/execute")
async def execute_payment_endpoint(
    payment_id: str,
    claims: dict = Depends(require_auth),
):
    require_payment_owner(payment_id, claims)
    return execute_payment(payment_id)

@router.post("/payments/propose")
async def propose_payment_endpoint(
    instruction: str,
    claims: dict = Depends(require_auth),
):
    return create_payment(
        instruction,
        user_id=claims["sub"],
        username=claims["preferred_username"],
    )


@router.post("/payments/{payment_id}/select-merchant")
async def select_merchant_endpoint(
    payment_id: str,
    selection: MerchantSelection,
    claims: dict = Depends(require_auth),
):
    require_payment_owner(payment_id, claims)
    return select_merchant(payment_id, selection.merchant_id)


@router.post("/payments/{payment_id}/confirm")
async def confirm_payment(
    payment_id: str,
    claims: dict = Depends(require_auth),
):
    payment = require_payment_owner(payment_id, claims)

    if payment["status"] != "awaiting_confirmation":
        raise HTTPException(
            status_code=400,
            detail="Payment is not awaiting user confirmation.",
        )

    decision = confirm_payment_proposal(payment_id)

    if decision is None:
        raise HTTPException(
            status_code=400,
            detail="Payment proposal has been modified. Confirmation rejected.",
        )

    payment = get_payment_or_404(payment_id)

    return {
        "payment_id": payment_id,
        "status": payment["status"],
        "decision": decision,
    }


@router.post("/payments/{payment_id}/verify-otp")
async def verify_payment_otp_endpoint(
    payment_id: str,
    request: OTPVerificationRequest,
    claims: dict = Depends(require_auth),
):
    require_payment_owner(payment_id, claims)
    return verify_payment_otp(payment_id, request.code)


@router.post("/payments/{payment_id}/decline")
async def decline_payment(
    payment_id: str,
    claims: dict = Depends(require_auth),
):
    payment = require_payment_owner(payment_id, claims)

    if payment["status"] != "awaiting_confirmation":
        raise HTTPException(
            status_code=400,
            detail="Payment is not awaiting user confirmation.",
        )

    payment["status"] = "declined_by_user"

    update_payment_with_audit(
        payment_id,
        payment,
        "user_declined",
    )

    return {
        "payment_id": payment_id,
        "status": payment["status"],
        "message": "User declined the proposed payment.",
    }