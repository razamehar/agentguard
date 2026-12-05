from uuid import uuid4

from fastapi import HTTPException

from agentguard.agents.payment_agent import extract_payment_instruction
from agentguard.core.payment_helpers import (
    generate_fingerprint,
    get_demo_policy,
    payments,
    record_audit_event,
    verify_fingerprint,
)
from agentguard.domain.models import (
    AuthorizationDecision,
    AuthorizationStatus,
    PaymentProposal,
)
from agentguard.policies.engine import evaluate_payment
from agentguard.recipients.service import (
    get_recipient_by_id,
    get_recipient_by_name,
)


def create_payment(instruction: str):
    extracted = extract_payment_instruction(instruction)

    recipient = get_recipient_by_name(extracted.recipient_name)

    if not recipient:
        raise HTTPException(
            status_code=400,
            detail=f"{extracted.recipient_name} is not an approved recipient. Add them to your recipient list first.",
        )

    proposal = PaymentProposal(
        amount=extracted.amount,
        currency=extracted.currency,
        recipient_name=recipient["name"],
        recipient_iban=recipient["iban"],
        description=extracted.description,
    )

    payment_id = str(uuid4())
    fingerprint = generate_fingerprint(proposal)

    payments[payment_id] = {
        "original_instruction": instruction,
        "proposal": proposal,
        "recipient_id": recipient["recipient_id"],
        "fingerprint": fingerprint,
        "status": "awaiting_confirmation",
    }

    record_audit_event(
        payment_id,
        "proposal_created",
        {
            "instruction": instruction,
            "proposal": proposal.model_dump(mode="json"),
            "fingerprint": fingerprint,
        },
    )

    return payment_id, proposal


def confirm_payment_proposal(payment_id: str):
    payment = payments[payment_id]

    if not verify_fingerprint(
        payment["proposal"],
        payment["fingerprint"],
    ):
        payment["status"] = "integrity_check_failed"

        record_audit_event(payment_id, "integrity_check_failed")
        return None

    record_audit_event(payment_id, "integrity_check_passed")
    record_audit_event(payment_id, "user_confirmed")

    # Re-check that the recipient is still registered with the same IBAN.
    recipient = get_recipient_by_id(payment["recipient_id"])

    if (
        not recipient
        or recipient["iban"] != payment["proposal"].recipient_iban
        or recipient["name"].casefold() != payment["proposal"].recipient_name.casefold()
    ):
        decision = AuthorizationDecision(
            status=AuthorizationStatus.REJECTED,
            reasons=["Recipient is no longer approved or its registered details have changed."],
        )

        payment["status"] = "rejected"
        payment["decision"] = decision

        record_audit_event(
            payment_id,
            "recipient_validation_failed",
            {"decision": decision.model_dump(mode="json")},
        )

        return decision

    decision = evaluate_payment(
        payment["proposal"],
        get_demo_policy(),
    )

    payment["decision"] = decision

    if decision.status == AuthorizationStatus.REQUIRES_APPROVAL:
        payment["status"] = "pending"
    elif decision.status == AuthorizationStatus.APPROVED:
        payment["status"] = "approved"
    else:
        payment["status"] = "rejected"

    record_audit_event(
        payment_id,
        "policy_evaluated",
        {"decision": decision.model_dump(mode="json")},
    )

    return decision
