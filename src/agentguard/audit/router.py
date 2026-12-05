from fastapi import APIRouter

from agentguard.audit.service import get_payment_audit

router = APIRouter(tags=["Audit"])


@router.get("/payments/{payment_id}/audit")
async def payment_audit_endpoint(payment_id: str):
    return get_payment_audit(payment_id)
