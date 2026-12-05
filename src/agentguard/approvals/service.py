
from fastapi import HTTPException

from agentguard.core.payment_helpers import (
    get_payment_or_404,
    update_payment_with_audit,
    verify_fingerprint,
    verify_reviewer,
)
from agentguard.domain.models import (
    AuthorizationDecision,
    AuthorizationStatus,
    HumanApprovalRequest,
    PaymentProposal,
    TransactionType,
)
from agentguard.recipients.service import get_recipient_by_id
from agentguard.storage.database import get_connection


def get_pending_payments():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT payment_id, proposal_json, decision_json, status
            FROM payments
            WHERE status = 'pending'
            ORDER BY rowid
            """
        ).fetchall()

    return {
        "pending_payments": [
            {
                "payment_id": row["payment_id"],
                "proposal": PaymentProposal.model_validate_json(row["proposal_json"]),
                "decision": AuthorizationDecision.model_validate_json(row["decision_json"])
                if row["decision_json"]
                else None,
                "status": row["status"],
            }
            for row in rows
        ]
    }


def _validate_transaction_party(payment):
    proposal = payment["proposal"]

    if proposal.transaction_type == TransactionType.BANK_TRANSFER:
        recipient = get_recipient_by_id(payment["recipient_id"])

        return bool(
            recipient
            and recipient["iban"] == proposal.recipient_iban
            and recipient["name"].casefold()
            == proposal.recipient_name.casefold()
        )

    if proposal.transaction_type == TransactionType.MERCHANT_PURCHASE:
        with get_connection() as connection:
            merchant = connection.execute(
                """
                SELECT name
                FROM merchants
                WHERE merchant_id = ?
                """,
                (payment["merchant_id"],),
            ).fetchone()

        return bool(
            merchant
            and proposal.merchant_name
            and merchant["name"].casefold()
            == proposal.merchant_name.casefold()
        )

    return False


def approve_payment(payment_id: str, review: HumanApprovalRequest, reviewer: str):
    payment = get_payment_or_404(payment_id)
    verify_reviewer(reviewer)

    if payment["status"] != "pending":
        raise HTTPException(
            status_code=400,
            detail="Payment is not awaiting human approval.",
        )

    if not review.approved:
        raise HTTPException(
            status_code=400,
            detail="Use the reject endpoint to reject a payment.",
        )

    if not verify_fingerprint(payment["proposal"], payment["fingerprint"]):
        payment["status"] = "integrity_check_failed"
        update_payment_with_audit(
            payment_id,
            payment,
            "approval_integrity_check_failed",
        )
        raise HTTPException(
            status_code=400,
            detail="Payment integrity verification failed.",
        )

    if not _validate_transaction_party(payment):
        payment["status"] = "rejected"
        payment["decision"] = AuthorizationDecision(
            status=AuthorizationStatus.REJECTED,
            reasons=["Recipient or merchant validation failed during human approval."],
        )
        update_payment_with_audit(
            payment_id,
            payment,
            "approval_party_validation_failed",
        )
        raise HTTPException(
            status_code=400,
            detail="Recipient or merchant validation failed.",
        )

    payment["status"] = "approved"
    payment["review"] = review
    payment["decision"] = AuthorizationDecision(
        status=AuthorizationStatus.APPROVED,
        reasons=[f"Human approval granted by {reviewer}."],
    )

    update_payment_with_audit(
        payment_id,
        payment,
        "human_approved",
        {"reviewer": reviewer, "comment": review.comment},
    )

    return {
        "payment_id": payment_id,
        "status": payment["status"],
        "review": review,
    }


def reject_payment(payment_id: str, review: HumanApprovalRequest, reviewer: str):
    payment = get_payment_or_404(payment_id)
    verify_reviewer(reviewer)

    if payment["status"] != "pending":
        raise HTTPException(
            status_code=400,
            detail="Payment is not awaiting human approval.",
        )

    if review.approved:
        raise HTTPException(
            status_code=400,
            detail="Use the approve endpoint to approve a payment.",
        )

    payment["status"] = "rejected"
    payment["review"] = review
    payment["decision"] = AuthorizationDecision(
        status=AuthorizationStatus.REJECTED,
        reasons=[f"Human approval denied by {reviewer}."],
    )

    update_payment_with_audit(
        payment_id,
        payment,
        "human_rejected",
        {"reviewer": reviewer, "comment": review.comment},
    )

    return {
        "payment_id": payment_id,
        "status": payment["status"],
        "review": review,
    }
