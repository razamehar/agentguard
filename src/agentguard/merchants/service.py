import sqlite3
from uuid import uuid4

from fastapi import HTTPException

from agentguard.storage.database import get_connection


def add_merchant(name: str, description: str | None = None):
    name = name.strip()

    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Invalid merchant name.")

    merchant = {
        "merchant_id": str(uuid4()),
        "name": name,
        "description": description,
    }

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO merchants (merchant_id, name, description)
                VALUES (?, ?, ?)
                """,
                (merchant["merchant_id"], name, description),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Merchant is already registered.",
        ) from None

    return merchant


def list_merchants():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT merchant_id, name, description
            FROM merchants ORDER BY name
            """
        ).fetchall()

    return [dict(row) for row in rows]


def delete_merchant(merchant_id: str):
    try:
        with get_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM merchants WHERE merchant_id = ?",
                (merchant_id,),
            )

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Merchant not found.",
                )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Merchant is linked to existing payments and cannot be deleted.",
        ) from None