
import json
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException

from agentguard.core.payment_helpers import verify_fingerprint
from agentguard.domain.models import PaymentProposal, TransactionType
from agentguard.storage.database import get_connection


def get_transaction_by_payment_id(payment_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM ledger_entries WHERE payment_id = ?",
            (payment_id,),
        ).fetchone()

    return dict(row) if row else None


def execute_transaction(payment_id: str, daily_limit: Decimal):
    timestamp = datetime.now(UTC).isoformat()
    today = timestamp[:10]

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        payment = connection.execute(
            """
            SELECT status, proposal_json, transaction_type,
                   recipient_id, merchant_id, fingerprint
            FROM payments
            WHERE payment_id = ?
            """,
            (payment_id,),
        ).fetchone()

        if not payment:
            raise HTTPException(status_code=404, detail="Payment not found.")

        existing = connection.execute(
            "SELECT * FROM ledger_entries WHERE payment_id = ?",
            (payment_id,),
        ).fetchone()

        if existing:
            return dict(existing)

        if payment["status"] != "approved":
            raise HTTPException(
                status_code=403,
                detail="Payment must be approved before execution.",
            )

        proposal = PaymentProposal.model_validate_json(
            payment["proposal_json"]
        )

        if not verify_fingerprint(proposal, payment["fingerprint"]):
            raise HTTPException(
                status_code=403,
                detail="Payment integrity verification failed.",
            )

        transaction_type = TransactionType(payment["transaction_type"])

        recipient_name = None
        recipient_iban = None
        merchant_name = None

        if transaction_type == TransactionType.BANK_TRANSFER:
            recipient = connection.execute(
                """
                SELECT name, iban
                FROM recipients
                WHERE recipient_id = ?
                """,
                (payment["recipient_id"],),
            ).fetchone()

            if (
                not recipient
                or recipient["iban"] != proposal.recipient_iban
                or recipient["name"].casefold()
                != proposal.recipient_name.casefold()
            ):
                raise HTTPException(
                    status_code=403,
                    detail="Recipient validation failed.",
                )

            recipient_name = recipient["name"]
            recipient_iban = recipient["iban"]

        elif transaction_type == TransactionType.MERCHANT_PURCHASE:
            merchant = connection.execute(
                """
                SELECT name
                FROM merchants
                WHERE merchant_id = ?
                """,
                (payment["merchant_id"],),
            ).fetchone()

            if (
                not merchant
                or not proposal.merchant_name
                or merchant["name"].casefold()
                != proposal.merchant_name.casefold()
            ):
                raise HTTPException(
                    status_code=403,
                    detail="Merchant validation failed.",
                )

            merchant_name = merchant["name"]

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported transaction type.",
            )

        rows = connection.execute(
            """
            SELECT amount
            FROM ledger_entries
            WHERE currency = ?
              AND substr(timestamp, 1, 10) = ?
              AND status = 'completed'
            """,
            (proposal.currency, today),
        ).fetchall()

        daily_total = sum(
            (Decimal(row["amount"]) for row in rows),
            Decimal(0),
        )

        if daily_total + proposal.amount > daily_limit:
            raise HTTPException(
                status_code=403,
                detail="Daily spending limit exceeded.",
            )

        cursor = connection.execute(
            """
            UPDATE payments
            SET status = 'executed'
            WHERE payment_id = ? AND status = 'approved'
            """,
            (payment_id,),
        )

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="Payment state changed. Execution cancelled.",
            )

        entry = {
            "payment_id": payment_id,
            "transaction_id": str(uuid4()),
            "transaction_type": transaction_type.value,
            "amount": str(proposal.amount),
            "currency": proposal.currency,
            "recipient_name": recipient_name,
            "recipient_iban": recipient_iban,
            "merchant_name": merchant_name,
            "description": proposal.description,
            "timestamp": timestamp,
            "execution_mode": "simulated",
            "status": "completed",
        }

        connection.execute(
            """
            INSERT INTO ledger_entries (
                payment_id, transaction_id, transaction_type,
                amount, currency, recipient_name, recipient_iban,
                merchant_name, description, timestamp,
                execution_mode, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            tuple(entry.values()),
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
                "payment_executed",
                timestamp,
                json.dumps({
                    "execution_mode": "simulated",
                    "transaction_type": transaction_type.value,
                }),
            ),
        )

    return entry

def get_transaction_history(limit: int = 100):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM ledger_entries
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def get_daily_spending_summary():
    from agentguard.policies.service import get_policy_settings

    today = datetime.now(UTC).date().isoformat()
    policy = get_policy_settings()

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT amount, currency
            FROM ledger_entries
            WHERE substr(timestamp, 1, 10) = ?
              AND status = 'completed'
            """,
            (today,),
        ).fetchall()

    spending = {}
    for row in rows:
        currency = row["currency"]
        spending[currency] = (
            spending.get(currency, Decimal(0))
            + Decimal(row["amount"])
        )

    if not spending:
        spending["EUR"] = Decimal(0)

    return {
        "date": today,
        "daily_spending_limit": str(policy.daily_spending_limit),
        "spending_by_currency": {
            currency: str(amount)
            for currency, amount in spending.items()
        },
        "remaining_by_currency": {
            currency: str(max(
                Decimal(0),
                policy.daily_spending_limit - amount,
            ))
            for currency, amount in spending.items()
        },
    }