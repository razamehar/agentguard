from fastapi import HTTPException

from agentguard.core.payment_helpers import (
    get_payment_or_404,
    record_audit_event,
)


def tamper_payment_demo(payment_id: str):
    payment = get_payment_or_404(payment_id)

    if payment["status"] != "awaiting_confirmation":
        raise HTTPException(
            status_code=400,
            detail="Only payments awaiting confirmation can be tampered with.",
        )

    original_amount = payment["proposal"].amount
    payment["proposal"].amount = original_amount + 100

    record_audit_event(
        payment_id,
        "demo_tampering_performed",
        {
            "original_amount": str(original_amount),
            "tampered_amount": str(payment["proposal"].amount),
            "fingerprint_updated": False,
        },
    )

    return {
        "payment_id": payment_id,
        "original_amount": str(original_amount),
        "tampered_amount": str(payment["proposal"].amount),
        "message": "Demo tampering performed. Stored HMAC fingerprint was not updated.",
    }
