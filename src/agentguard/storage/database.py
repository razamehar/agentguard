
import sqlite3
from contextlib import contextmanager
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_PATH = PROJECT_ROOT / "agentguard.db"


@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _table_columns(connection, table_name: str) -> set[str]:
    rows = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()
    return {row["name"] for row in rows}


def _create_merchants_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS merchants (
            merchant_id TEXT PRIMARY KEY,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            description TEXT
        )
        """
    )


def _migrate_payments_table(connection):
    columns = _table_columns(connection, "payments")

    if "transaction_type" in columns:
        return

    connection.execute("PRAGMA foreign_keys = OFF")

    connection.executescript(
        """
        CREATE TABLE payments_new (
            payment_id TEXT PRIMARY KEY,
            original_instruction TEXT NOT NULL,
            proposal_json TEXT NOT NULL,
            transaction_type TEXT NOT NULL DEFAULT 'bank_transfer',
            recipient_id TEXT,
            merchant_id TEXT,
            fingerprint TEXT NOT NULL,
            status TEXT NOT NULL,
            decision_json TEXT,
            review_json TEXT,
            FOREIGN KEY (recipient_id)
                REFERENCES recipients(recipient_id)
                ON DELETE RESTRICT,
            FOREIGN KEY (merchant_id)
                REFERENCES merchants(merchant_id)
                ON DELETE RESTRICT
        );

        INSERT INTO payments_new (
            payment_id, original_instruction, proposal_json,
            transaction_type, recipient_id, fingerprint,
            status, decision_json, review_json
        )
        SELECT
            payment_id, original_instruction, proposal_json,
            'bank_transfer', recipient_id, fingerprint,
            status, decision_json, review_json
        FROM payments;

        DROP TABLE payments;
        ALTER TABLE payments_new RENAME TO payments;
        """
    )

    connection.execute("PRAGMA foreign_keys = ON")


def _migrate_ledger_table(connection):
    columns = _table_columns(connection, "ledger_entries")

    if "transaction_type" in columns:
        return

    connection.execute("PRAGMA foreign_keys = OFF")

    connection.executescript(
        """
        CREATE TABLE ledger_entries_new (
            payment_id TEXT PRIMARY KEY,
            transaction_id TEXT NOT NULL UNIQUE,
            transaction_type TEXT NOT NULL DEFAULT 'bank_transfer',
            amount TEXT NOT NULL,
            currency TEXT NOT NULL,
            recipient_name TEXT,
            recipient_iban TEXT,
            merchant_name TEXT,
            description TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            execution_mode TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (payment_id)
                REFERENCES payments(payment_id)
                ON DELETE RESTRICT
        );

        INSERT INTO ledger_entries_new (
            payment_id, transaction_id, transaction_type,
            amount, currency, recipient_name, recipient_iban,
            description, timestamp, execution_mode, status
        )
        SELECT
            payment_id, transaction_id, 'bank_transfer',
            amount, currency, recipient_name, recipient_iban,
            description, timestamp, execution_mode, status
        FROM ledger_entries;

        DROP TABLE ledger_entries;
        ALTER TABLE ledger_entries_new RENAME TO ledger_entries;
        """
    )

    connection.execute("PRAGMA foreign_keys = ON")


def init_db():
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS recipients (
                recipient_id TEXT PRIMARY KEY,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                iban TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_id TEXT NOT NULL,
                event TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                details_json TEXT NOT NULL,
                FOREIGN KEY (payment_id)
                    REFERENCES payments(payment_id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS policy_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                max_transaction_amount TEXT NOT NULL,
                approval_threshold TEXT NOT NULL,
                daily_spending_limit TEXT NOT NULL
            );
            """
        )

        _create_merchants_table(connection)

        # Create the new schema directly for a fresh database.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                original_instruction TEXT NOT NULL,
                proposal_json TEXT NOT NULL,
                transaction_type TEXT NOT NULL DEFAULT 'bank_transfer',
                recipient_id TEXT,
                merchant_id TEXT,
                fingerprint TEXT NOT NULL,
                status TEXT NOT NULL,
                decision_json TEXT,
                review_json TEXT,
                FOREIGN KEY (recipient_id)
                    REFERENCES recipients(recipient_id)
                    ON DELETE RESTRICT,
                FOREIGN KEY (merchant_id)
                    REFERENCES merchants(merchant_id)
                    ON DELETE RESTRICT
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ledger_entries (
                payment_id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL UNIQUE,
                transaction_type TEXT NOT NULL DEFAULT 'bank_transfer',
                amount TEXT NOT NULL,
                currency TEXT NOT NULL,
                recipient_name TEXT,
                recipient_iban TEXT,
                merchant_name TEXT,
                description TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                execution_mode TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (payment_id)
                    REFERENCES payments(payment_id)
                    ON DELETE RESTRICT
            )
            """
        )

        _migrate_payments_table(connection)
        _migrate_ledger_table(connection)
        
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS payment_otp_challenges (
                payment_id TEXT PRIMARY KEY,
                attempts INTEGER NOT NULL DEFAULT 0
                    CHECK (attempts BETWEEN 0 AND 3),
                consumed INTEGER NOT NULL DEFAULT 0
                    CHECK (consumed IN (0, 1)),
                created_at TEXT NOT NULL,
                FOREIGN KEY (payment_id)
                    REFERENCES payments(payment_id)
                    ON DELETE CASCADE
            )
            """
        )


def check_database():
    with get_connection() as connection:
        connection.execute("SELECT 1").fetchone()
        return True