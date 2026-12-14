import os

import oracledb
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return oracledb.connect(
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        dsn=os.environ["DB_DSN"]
    )

def get_checkpoint(connector_name: str) -> str | None:

    sql = """
        SELECT cursor_value
        FROM checkpoints
        WHERE connector_name = :connector_name
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                sql,
                connector_name=connector_name
            )

            row = cursor.fetchone()

            return row[0] if row else None


def set_checkpoint(
    connector_name: str,
    cursor_value: str
) -> None:

    sql = """
        MERGE INTO checkpoints c
        USING (
            SELECT
                :connector_name AS connector_name,
                :cursor_value AS cursor_value
            FROM dual
        ) s
        ON (c.connector_name = s.connector_name)

        WHEN MATCHED THEN
            UPDATE SET
                c.cursor_value = s.cursor_value,
                c.updated_at = SYSTIMESTAMP

        WHEN NOT MATCHED THEN
            INSERT (
                connector_name,
                cursor_value,
                updated_at
            )
            VALUES (
                s.connector_name,
                s.cursor_value,
                SYSTIMESTAMP
            )
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                sql,
                connector_name=connector_name,
                cursor_value=cursor_value
            )

            conn.commit()

def reset_checkpoint(connector_name: str) -> None:

    sql = """
        DELETE FROM checkpoints
        WHERE connector_name = :connector_name
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                sql,
                connector_name=connector_name
            )

            conn.commit()