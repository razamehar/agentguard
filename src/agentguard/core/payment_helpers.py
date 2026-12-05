import hashlib
import hmac
import json
import os
from datetime import UTC, datetime

from fastapi import HTTPException

from agentguard.domain.models import (
    AuthorizationDecision,
    HumanApprovalRequest,
    PaymentProposal,
    UserPolicy,
)
from agentguard.policies.service import get_policy_settings
from agentguard.recipients.service import list_recipients
from agentguard.storage.database import get_connection

DEMO_REVIEWER = "Hackathon Judge"


def get_hmac_secret() -> bytes:
    secret = os.getenv("AGENTGUARD_HMAC_SECRET")

    if not secret:
        raise RuntimeError("AGENTGUARD_HMAC_SECRET is not configured.")

    return secret.encode("utf-8")


def generate_fingerprint(payment: PaymentProposal) -> str:
    payload = json.dumps(
        payment.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    return hmac.new(
        get_hmac_secret(),
        payload,
        hashlib.sha256,
    ).hexdigest()


def verify_fingerprint(payment: PaymentProposal, stored_fingerprint: str) -> bool:
    current_fingerprint = generate_fingerprint(payment)
    return hmac.compare_digest(current_fingerprint, stored_fingerprint)


def get_demo_policy():
    settings = get_policy_settings()

    return UserPolicy(
        max_transaction_amount=settings.max_transaction_amount,
        approval_threshold=settings.approval_threshold,
        approved_recipients=[r["iban"] for r in list_recipients()],
        require_approved_recipient=True,
    )


def get_payment_or_404(payment_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM payments WHERE payment_id = ?",
            (payment_id,),
        ).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Payment not found.")

    payment = dict(row)
    payment["proposal"] = PaymentProposal.model_validate_json(payment.pop("proposal_json"))
    payment["decision"] = (
        AuthorizationDecision.model_validate_json(payment.pop("decision_json"))
        if payment["decision_json"]
        else None
    )
    payment["review"] = (
        HumanApprovalRequest.model_validate_json(payment.pop("review_json"))
        if payment["review_json"]
        else None
    )

    return payment


def save_payment(payment_id: str, payment: dict):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE payments
            SET proposal_json = ?,
                status = ?,
                decision_json = ?,
                review_json = ?
            WHERE payment_id = ?
            """,
            (
                payment["proposal"].model_dump_json(),
                payment["status"],
                payment["decision"].model_dump_json() if payment.get("decision") else None,
                payment["review"].model_dump_json() if payment.get("review") else None,
                payment_id,
            ),
        )


def record_audit_event(
    payment_id: str,
    event: str,
    details: dict | None = None,
):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO audit_events
                (payment_id, event, timestamp, details_json)
            VALUES (?, ?, ?, ?)
            """,
            (
                payment_id,
                event,
                datetime.now(UTC).isoformat(),
                json.dumps(details or {}),
            ),
        )

def update_payment_with_audit(
    payment_id: str,
    payment: dict,
    event: str,
    details: dict | None = None,
):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE payments
            SET proposal_json = ?,
                status = ?,
                decision_json = ?,
                review_json = ?
            WHERE payment_id = ?
            """,
            (
                payment["proposal"].model_dump_json(),
                payment["status"],
                payment["decision"].model_dump_json() if payment.get("decision") else None,
                payment["review"].model_dump_json() if payment.get("review") else None,
                payment_id,
            ),
        )

        if connection.execute("SELECT changes()").fetchone()[0] != 1:
            raise HTTPException(status_code=404, detail="Payment not found.")

        connection.execute(
            """
            INSERT INTO audit_events
                (payment_id, event, timestamp, details_json)
            VALUES (?, ?, ?, ?)
            """,
            (
                payment_id,
                event,
                datetime.now(UTC).isoformat(),
                json.dumps(details or {}),
            ),
        )

def verify_reviewer(reviewer: str):
    if reviewer != DEMO_REVIEWER:
        raise HTTPException(
            status_code=403,
            detail="Reviewer is not authorised.",
        )
