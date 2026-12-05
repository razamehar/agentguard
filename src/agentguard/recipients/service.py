import sqlite3
from uuid import uuid4

from fastapi import HTTPException

from agentguard.storage.database import get_connection


def normalize_iban(iban: str) -> str:
    return "".join(iban.split()).upper()


def validate_iban(iban: str) -> bool:
    iban = normalize_iban(iban)

    if not iban.isalnum() or not 15 <= len(iban) <= 34:
        return False

    rearranged = iban[4:] + iban[:4]
    numeric = ""

    for character in rearranged:
        if character.isdigit():
            numeric += character
        elif character.isalpha():
            numeric += str(ord(character) - 55)
        else:
            return False

    return int(numeric) % 97 == 1


def add_recipient(name: str, iban: str):
    name = name.strip()
    iban = normalize_iban(iban)

    if not validate_iban(iban):
        raise HTTPException(status_code=400, detail="Invalid IBAN.")

    recipient = {
        "recipient_id": str(uuid4()),
        "name": name,
        "iban": iban,
    }

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO recipients (recipient_id, name, iban)
                VALUES (?, ?, ?)
                """,
                (recipient["recipient_id"], name, iban),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Recipient name or IBAN is already registered.",
        ) from None

    return recipient


def list_recipients():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT recipient_id, name, iban FROM recipients ORDER BY name"
        ).fetchall()

    return [dict(row) for row in rows]


def get_recipient_by_name(name: str):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT recipient_id, name, iban
            FROM recipients
            WHERE name = ? COLLATE NOCASE
            """,
            (name.strip(),),
        ).fetchone()

    return dict(row) if row else None


def get_recipient_by_id(recipient_id: str):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT recipient_id, name, iban
            FROM recipients
            WHERE recipient_id = ?
            """,
            (recipient_id,),
        ).fetchone()

    return dict(row) if row else None


def update_recipient(recipient_id: str, name: str, iban: str):
    name = name.strip()
    iban = normalize_iban(iban)

    if not validate_iban(iban):
        raise HTTPException(status_code=400, detail="Invalid IBAN.")

    try:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE recipients
                SET name = ?, iban = ?
                WHERE recipient_id = ?
                """,
                (name, iban, recipient_id),
            )

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Recipient not found.",
                )

            row = connection.execute(
                """
                SELECT recipient_id, name, iban
                FROM recipients
                WHERE recipient_id = ?
                """,
                (recipient_id,),
            ).fetchone()

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Recipient name or IBAN is already registered.",
        ) from None

    return dict(row)


def delete_recipient(recipient_id: str):
    try:
        with get_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM recipients WHERE recipient_id = ?",
                (recipient_id,),
            )

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Recipient not found.",
                )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Recipient cannot be deleted because it is linked to existing payments.",
        ) from None
