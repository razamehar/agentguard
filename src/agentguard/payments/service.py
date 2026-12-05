import re
from decimal import Decimal, InvalidOperation
import json
from datetime import UTC, datetime
from uuid import uuid4
import hmac

from fastapi import HTTPException

from agentguard.agents.payment_agent import (
    PaymentExtractionError,
    extract_payment_instruction,
)
from agentguard.core.payment_helpers import (
    generate_fingerprint,
    get_demo_policy,
    get_payment_or_404,
    record_audit_event,
    update_payment_with_audit,
    verify_fingerprint,
)
from agentguard.domain.models import (
    AuthorizationDecision,
    AuthorizationStatus,
    PaymentProposal,
    TransactionType,
)
from agentguard.ledger.service import (
    execute_transaction,
    get_transaction_by_payment_id,
)
from agentguard.policies.engine import evaluate_payment
from agentguard.policies.service import get_policy_settings
from agentguard.recipients.service import get_recipient_by_id, get_recipient_by_name
from agentguard.storage.database import get_connection

DEMO_OTP = "123456"
MAX_OTP_ATTEMPTS = 3

def _save_new_payment(
    instruction: str,
    proposal: PaymentProposal,
    recipient_id: str | None = None,
    merchant_id: str | None = None,
    status: str = "awaiting_confirmation",
):
    payment_id = str(uuid4())
    fingerprint = generate_fingerprint(proposal)
    timestamp = datetime.now(UTC).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO payments (
                payment_id, original_instruction, proposal_json,
                transaction_type, recipient_id, merchant_id,
                fingerprint, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payment_id,
                instruction,
                proposal.model_dump_json(),
                proposal.transaction_type.value,
                recipient_id,
                merchant_id,
                fingerprint,
                status,
            ),
        )

        connection.execute(
            """
            INSERT INTO audit_events (
                payment_id, event, timestamp, details_json
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                payment_id,
                "proposal_created",
                timestamp,
                json.dumps({
                    "instruction": instruction,
                    "proposal": proposal.model_dump(mode="json"),
                    "fingerprint": fingerprint,
                }),
            ),
        )

    return payment_id



def _parse_explicit_amount(instruction: str) -> Decimal | None:
    """
    Extract the transaction amount while excluding budget and
    maximum-price amounts. EUR is the default currency.
    """

    text = instruction.lower()

    # Remove budget and price-ceiling clauses before parsing.
    text = re.sub(
        r"\b(?:budget|maximum price|max price|price ceiling|spending limit)"
        r"\s*(?:of|is|:)?\s*(?:€\s*|EUR\s*)?"
        r"\d[\d.,]*\s*(?:EUR|euros?|€)?",
        "",
        text,
    )

    text = re.sub(
        r"\b(?:under|below|less than|up to|at most|no more than)"
        r"\s*(?:€\s*|EUR\s*)?\d[\d.,]*\s*(?:EUR|euros?|€)?",
        "",
        text,
    )

    pattern = re.compile(
        r"(?<![\w.])"
        r"(?:€\s*|EUR\s*)?"
        r"([0-9]+(?:[.,][0-9]{1,2})?)"
        r"(?:\s*(?:EUR|euros?|€))?"
        r"(?![\w.])",
        re.IGNORECASE,
    )

    match = pattern.search(text)

    if not match:
        return None

    try:
        amount = Decimal(match.group(1).replace(",", "."))
    except InvalidOperation:
        return None

    if amount <= 0 or amount.as_tuple().exponent < -2:
        return None

    return amount


def create_payment(
    instruction: str,
    user_id: str,
    username: str,
):
    try:
        extracted = extract_payment_instruction(instruction)
    except PaymentExtractionError as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                "I couldn't reliably understand this payment instruction. "
                "Please rephrase it with a clear transaction type and amount."
            ),
        ) from exc

    explicit_amount = _parse_explicit_amount(instruction)

    if explicit_amount is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Please specify the exact transaction amount. "
                "A budget or maximum price is not sufficient."
            ),
        )

    if extracted.amount is None:
        raise HTTPException(
            status_code=400,
            detail="Please specify the exact transaction amount.",
        )

    if extracted.amount != explicit_amount:
        raise HTTPException(
            status_code=422,
            detail=(
                "The extracted amount did not match the amount in your "
                "instruction. Please try again."
            ),
        )

    if extracted.transaction_type == TransactionType.BANK_TRANSFER:
        if not extracted.recipient_name:
            raise HTTPException(
                status_code=400,
                detail="Please specify the recipient for this bank transfer.",
            )

        recipient = get_recipient_by_name(extracted.recipient_name)

        if not recipient:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"{extracted.recipient_name} is not an approved recipient. "
                    "Add them to your recipient list first."
                ),
            )

        proposal = PaymentProposal(
            transaction_type=TransactionType.BANK_TRANSFER,
            amount=explicit_amount,
            currency=extracted.currency,
            recipient_name=recipient["name"],
            recipient_iban=recipient["iban"],
            description=extracted.description or instruction,
            user_id=user_id,
            username=username,
        )

        payment_id = _save_new_payment(
            instruction,
            proposal,
            recipient_id=recipient["recipient_id"],
        )

        return {
            "payment_id": payment_id,
            "proposal": proposal,
            "status": "awaiting_confirmation",
            "message": "Review the payment details and confirm before authorisation.",
        }

    if extracted.transaction_type == TransactionType.MERCHANT_PURCHASE:
        proposal = PaymentProposal(
            transaction_type=TransactionType.MERCHANT_PURCHASE,
            amount=explicit_amount,
            currency=extracted.currency,
            merchant_name=None,
            description=extracted.description or instruction,
            user_id=user_id,
            username=username,
        )

        if extracted.merchant_name:
            with get_connection() as connection:
                merchant = connection.execute(
                    """
                    SELECT merchant_id, name
                    FROM merchants
                    WHERE name = ? COLLATE NOCASE
                    """,
                    (extracted.merchant_name,),
                ).fetchone()

            if not merchant:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"{extracted.merchant_name} is not registered. "
                        "Register the merchant before creating this purchase."
                    ),
                )

            proposal.merchant_name = merchant["name"]

            payment_id = _save_new_payment(
                instruction,
                proposal,
                merchant_id=merchant["merchant_id"],
            )

            return {
                "payment_id": payment_id,
                "proposal": proposal,
                "status": "awaiting_confirmation",
                "message": "Review the purchase details and confirm before authorisation.",
            }

        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT merchant_id, name, description
                FROM merchants
                ORDER BY name
                """
            ).fetchall()

        merchants = [dict(row) for row in rows]

        if not merchants:
            raise HTTPException(
                status_code=400,
                detail="No merchants are registered. Register a merchant first.",
            )

        payment_id = _save_new_payment(
            instruction,
            proposal,
            status="awaiting_merchant_selection",
        )

        return {
            "payment_id": payment_id,
            "proposal": proposal,
            "status": "awaiting_merchant_selection",
            "available_merchants": merchants,
            "message": "Select a merchant to continue.",
        }

    raise HTTPException(
        status_code=400,
        detail="Unsupported transaction type.",
    )


def select_merchant(payment_id: str, merchant_id: str):
    payment = get_payment_or_404(payment_id)

    if payment["status"] != "awaiting_merchant_selection":
        raise HTTPException(
            status_code=400,
            detail="This payment is not awaiting merchant selection.",
        )

    proposal = payment["proposal"]

    if proposal.transaction_type != TransactionType.MERCHANT_PURCHASE:
        raise HTTPException(
            status_code=400,
            detail="Merchant selection is only valid for merchant purchases.",
        )

    if not verify_fingerprint(proposal, payment["fingerprint"]):
        raise HTTPException(
            status_code=400,
            detail="Payment integrity verification failed.",
        )

    with get_connection() as connection:
        merchant = connection.execute(
            """
            SELECT merchant_id, name
            FROM merchants
            WHERE merchant_id = ?
            """,
            (merchant_id,),
        ).fetchone()

        if not merchant:
            raise HTTPException(
                status_code=404,
                detail="Merchant not found.",
            )

        proposal.merchant_name = merchant["name"]
        fingerprint = generate_fingerprint(proposal)
        timestamp = datetime.now(UTC).isoformat()

        connection.execute(
            """
            UPDATE payments
            SET proposal_json = ?,
                merchant_id = ?,
                fingerprint = ?,
                status = 'awaiting_confirmation'
            WHERE payment_id = ?
              AND status = 'awaiting_merchant_selection'
            """,
            (
                proposal.model_dump_json(),
                merchant_id,
                fingerprint,
                payment_id,
            ),
        )

        if connection.execute("SELECT changes()").fetchone()[0] != 1:
            raise HTTPException(
                status_code=409,
                detail="Payment state changed. Merchant selection cancelled.",
            )

        connection.execute(
            """
            INSERT INTO audit_events (
                payment_id, event, timestamp, details_json
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                payment_id,
                "merchant_selected",
                timestamp,
                json.dumps({"merchant_id": merchant_id, "merchant_name": merchant["name"]}),
            ),
        )

    return {
        "payment_id": payment_id,
        "proposal": proposal,
        "status": "awaiting_confirmation",
        "message": "Review the purchase details and confirm before authorisation.",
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


def confirm_payment_proposal(payment_id: str):
    payment = get_payment_or_404(payment_id)

    if payment["status"] != "awaiting_confirmation":
        raise HTTPException(
            status_code=400,
            detail="Payment is not awaiting user confirmation.",
        )

    if not verify_fingerprint(payment["proposal"], payment["fingerprint"]):
        payment["status"] = "integrity_check_failed"
        update_payment_with_audit(
            payment_id,
            payment,
            "integrity_check_failed",
        )
        return None

    if not _validate_transaction_party(payment):
        decision = AuthorizationDecision(
            status=AuthorizationStatus.REJECTED,
            reasons=["Recipient or merchant validation failed."],
        )
        payment["status"] = "rejected"
        payment["decision"] = decision

        update_payment_with_audit(
            payment_id,
            payment,
            "transaction_party_validation_failed",
            {"decision": decision.model_dump(mode="json")},
        )
        return decision

    decision = evaluate_payment(
        payment["proposal"],
        get_demo_policy(),
    )

    payment["decision"] = decision

    if decision.status == AuthorizationStatus.REQUIRES_APPROVAL:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO payment_otp_challenges (
                    payment_id, created_at
                )
                VALUES (?, ?)
                """,
                (payment_id, datetime.now(UTC).isoformat()),
            )

        payment["status"] = "awaiting_otp"
        event = "otp_challenge_created"

    elif decision.status == AuthorizationStatus.APPROVED:
        payment["status"] = "approved"
        event = "policy_approved"

    else:
        payment["status"] = "rejected"
        event = "policy_rejected"

    update_payment_with_audit(
        payment_id,
        payment,
        event,
        {
            "user_confirmed": True,
            "decision": decision.model_dump(mode="json"),
        },
    )

    return decision

def verify_payment_otp(payment_id: str, code: str):
    payment = get_payment_or_404(payment_id)

    if payment["status"] != "awaiting_otp":
        raise HTTPException(
            status_code=400,
            detail="This payment is not awaiting OTP verification.",
        )

    failure_message = None
    attempts = 0

    with get_connection() as connection:
        challenge = connection.execute(
            """
            SELECT attempts, consumed
            FROM payment_otp_challenges
            WHERE payment_id = ?
            """,
            (payment_id,),
        ).fetchone()

        if not challenge or challenge["consumed"]:
            raise HTTPException(
                status_code=400,
                detail="OTP challenge is invalid or already used.",
            )

        if challenge["attempts"] >= MAX_OTP_ATTEMPTS:
            raise HTTPException(
                status_code=403,
                detail="Maximum OTP attempts exceeded.",
            )

        if not hmac.compare_digest(code, DEMO_OTP):
            connection.execute(
                """
                UPDATE payment_otp_challenges
                SET attempts = attempts + 1
                WHERE payment_id = ?
                  AND consumed = 0
                  AND attempts < ?
                """,
                (payment_id, MAX_OTP_ATTEMPTS),
            )

            attempts = challenge["attempts"] + 1

            failure_message = (
                "Incorrect OTP. Maximum attempts reached."
                if attempts >= MAX_OTP_ATTEMPTS
                else f"Incorrect OTP. {MAX_OTP_ATTEMPTS - attempts} attempts remaining."
            )

        else:
            connection.execute(
                """
                UPDATE payment_otp_challenges
                SET consumed = 1
                WHERE payment_id = ?
                  AND consumed = 0
                """,
                (payment_id,),
            )

            if connection.execute("SELECT changes()").fetchone()[0] != 1:
                raise HTTPException(
                    status_code=409,
                    detail="OTP has already been used.",
                )

    if failure_message:
        if attempts >= MAX_OTP_ATTEMPTS:
            payment["status"] = "rejected"
            update_payment_with_audit(
                payment_id,
                payment,
                "otp_attempts_exceeded",
            )
        else:
            record_audit_event(
                payment_id,
                "otp_verification_failed",
                {"attempts": attempts},
            )

        raise HTTPException(status_code=403, detail=failure_message)

    decision = AuthorizationDecision(
        status=AuthorizationStatus.APPROVED,
        reasons=["OTP verification successful."],
    )

    payment["status"] = "approved"
    payment["decision"] = decision

    update_payment_with_audit(
        payment_id,
        payment,
        "otp_verified",
    )

    return {
        "payment_id": payment_id,
        "status": "approved",
        "message": "OTP verified. Payment is authorised for execution.",
    }


def execute_payment(payment_id: str):
    payment = get_payment_or_404(payment_id)

    existing_entry = get_transaction_by_payment_id(payment_id)

    if existing_entry:
        return existing_entry

    if payment["status"] != "approved":
        raise HTTPException(
            status_code=403,
            detail="Payment must be approved before execution.",
        )

    if not verify_fingerprint(payment["proposal"], payment["fingerprint"]):
        record_audit_event(
            payment_id,
            "execution_integrity_check_failed",
        )
        raise HTTPException(
            status_code=403,
            detail="Payment integrity verification failed.",
        )

    if not _validate_transaction_party(payment):
        record_audit_event(
            payment_id,
            "execution_party_validation_failed",
        )
        raise HTTPException(
            status_code=403,
            detail="Recipient or merchant validation failed.",
        )

    decision = evaluate_payment(
        payment["proposal"],
        get_demo_policy(),
    )

    if decision.status == AuthorizationStatus.REJECTED:
        payment["status"] = "rejected"
        payment["decision"] = decision

        update_payment_with_audit(
            payment_id,
            payment,
            "execution_policy_rejected",
            {"decision": decision.model_dump(mode="json")},
        )

        raise HTTPException(
            status_code=403,
            detail="Payment no longer satisfies the authorisation policy.",
        )

    if decision.status == AuthorizationStatus.REQUIRES_APPROVAL:
        with get_connection() as connection:
            challenge = connection.execute(
                """
                SELECT consumed
                FROM payment_otp_challenges
                WHERE payment_id = ?
                """,
                (payment_id,),
            ).fetchone()

        if not challenge or not challenge["consumed"]:
            raise HTTPException(
                status_code=403,
                detail="OTP verification is required before execution.",
            )

    daily_limit = get_policy_settings().daily_spending_limit

    return execute_transaction(payment_id, daily_limit)