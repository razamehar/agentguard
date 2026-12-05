import json

from agentguard.core.payment_helpers import get_payment_or_404
from agentguard.storage.database import get_connection


def get_payment_audit(payment_id: str):
    get_payment_or_404(payment_id)

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT event, timestamp, details_json
            FROM audit_events
            WHERE payment_id = ?
            ORDER BY id
            """,
            (payment_id,),
        ).fetchall()

    return {
        "payment_id": payment_id,
        "events": [
            {
                "event": row["event"],
                "timestamp": row["timestamp"],
                "details": json.loads(row["details_json"]),
            }
            for row in rows
        ],
    }
