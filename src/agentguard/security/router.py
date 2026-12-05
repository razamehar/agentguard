from fastapi import APIRouter

from agentguard.security.service import tamper_payment_demo

router = APIRouter(tags=["Security Demonstration"])


@router.post("/demo/payments/{payment_id}/tamper")
async def tamper_payment_endpoint(payment_id: str):
    return tamper_payment_demo(payment_id)
