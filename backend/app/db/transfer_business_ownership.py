import os
import sqlite3
from pathlib import Path


# Read configuration from environment variables.
# No personal email addresses or database paths are hardcoded.
DATABASE_PATH = Path(
    os.getenv("KNOWVIA_DATABASE_PATH", "knowvia.db")
)

OLD_EMAIL = os.getenv("KNOWVIA_TRANSFER_OLD_EMAIL")
NEW_EMAIL = os.getenv("KNOWVIA_TRANSFER_NEW_EMAIL")


def transfer_ownership():
    # Validate configuration before accessing the database.
    if not OLD_EMAIL or not NEW_EMAIL:
        raise ValueError(
            "Set KNOWVIA_TRANSFER_OLD_EMAIL and "
            "KNOWVIA_TRANSFER_NEW_EMAIL before running "
            "the ownership transfer."
        )

    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        conn.execute("BEGIN IMMEDIATE")

        # Find both account IDs.
        old_user = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            (OLD_EMAIL,)
        ).fetchone()

        new_user = conn.execute(
            "SELECT id, is_active FROM users WHERE email = ?",
            (NEW_EMAIL,)
        ).fetchone()

        if not old_user or not new_user:
            raise ValueError("One or both accounts were not found.")

        if not new_user[1]:
            raise ValueError("The destination account is inactive.")

        old_user_id = old_user[0]
        new_user_id = new_user[0]

        # Identify businesses owned by the old account.
        business_ids = [
            row[0]
            for row in conn.execute(
                "SELECT id FROM businesses WHERE owner_user_id = ?",
                (old_user_id,)
            ).fetchall()
        ]

        if not business_ids:
            raise ValueError(
                "No businesses found under the previous account."
            )

        placeholders = ",".join("?" for _ in business_ids)

        # Count conversations belonging to these businesses.
        conversation_count = conn.execute(
            f"""
            SELECT COUNT(*) FROM conversations
            WHERE business_id IN ({placeholders})
            """,
            business_ids
        ).fetchone()[0]

        # Transfer business ownership.
        cursor = conn.execute(
            """
            UPDATE businesses
            SET owner_user_id = ?
            WHERE owner_user_id = ?
            """,
            (new_user_id, old_user_id)
        )

        transferred_businesses = cursor.rowcount

        if transferred_businesses != len(business_ids):
            raise RuntimeError("Business transfer count mismatch.")

        # Transfer conversation ownership.
        cursor = conn.execute(
            f"""
            UPDATE conversations
            SET user_id = ?
            WHERE user_id = ?
            AND business_id IN ({placeholders})
            """,
            [new_user_id, old_user_id, *business_ids]
        )

        transferred_conversations = cursor.rowcount

        # Verify no businesses remain under the old account.
        remaining = conn.execute(
            "SELECT COUNT(*) FROM businesses WHERE owner_user_id = ?",
            (old_user_id,)
        ).fetchone()[0]

        if remaining != 0:
            raise RuntimeError("Some businesses were not transferred.")

        # Verify database relationships.
        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise RuntimeError(
                f"Foreign key violations detected: {violations}"
            )

        conn.commit()

        print("BUSINESS OWNERSHIP TRANSFER SUCCESSFUL")
        print("---------------------------------------")
        print("Businesses transferred:", transferred_businesses)
        print("Conversations checked:", conversation_count)
        print("Conversation ownership updated:", transferred_conversations)
        print("Businesses remaining under old account:", remaining)
        print("Foreign key integrity: Passed")

    except Exception:
        conn.rollback()
        print("Transfer failed. All database changes rolled back.")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    transfer_ownership()