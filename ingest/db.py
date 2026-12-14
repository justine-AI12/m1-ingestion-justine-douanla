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