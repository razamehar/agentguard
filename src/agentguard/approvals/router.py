from fastapi import APIRouter, Header

from agentguard.approvals.service import (
    approve_payment,
    get_pending_payments,
    reject_payment,
)
from agentguard.domain.models import HumanApprovalRequest

router = APIRouter(tags=["Human Authorisation"])


@router.get("/payments/pending")
async def pending_payments_endpoint():
    return get_pending_payments()


@router.post("/payments/{payment_id}/approve")
async def approve_payment_endpoint(
    payment_id: str,
    review: HumanApprovalRequest,
    reviewer: str = Header(..., alias="X-Reviewer"),
):
    return approve_payment(payment_id, review, reviewer)


@router.post("/payments/{payment_id}/reject")
async def reject_payment_endpoint(
    payment_id: str,
    review: HumanApprovalRequest,
    reviewer: str = Header(..., alias="X-Reviewer"),
):
    return reject_payment(payment_id, review, reviewer)
