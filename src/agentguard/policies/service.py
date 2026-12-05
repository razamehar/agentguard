from fastapi import HTTPException

from agentguard.domain.models import PolicySettings
from agentguard.storage.database import get_connection


def get_policy_settings():
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM policy_settings WHERE id = 1").fetchone()

        if row is None:
            settings = PolicySettings()
            connection.execute(
                """
                INSERT INTO policy_settings (
                    id, max_transaction_amount,
                    approval_threshold, daily_spending_limit
                )
                VALUES (1, ?, ?, ?)
                """,
                (
                    str(settings.max_transaction_amount),
                    str(settings.approval_threshold),
                    str(settings.daily_spending_limit),
                ),
            )
            return settings

    return PolicySettings(
        max_transaction_amount=row["max_transaction_amount"],
        approval_threshold=row["approval_threshold"],
        daily_spending_limit=row["daily_spending_limit"],
    )


def update_policy_settings(settings: PolicySettings):
    if settings.approval_threshold > settings.max_transaction_amount:
        raise HTTPException(
            status_code=400,
            detail="Approval threshold cannot exceed the maximum transaction amount.",
        )

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO policy_settings (
                id, max_transaction_amount,
                approval_threshold, daily_spending_limit
            )
            VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                max_transaction_amount = excluded.max_transaction_amount,
                approval_threshold = excluded.approval_threshold,
                daily_spending_limit = excluded.daily_spending_limit
            """,
            (
                str(settings.max_transaction_amount),
                str(settings.approval_threshold),
                str(settings.daily_spending_limit),
            ),
        )

    return settings
