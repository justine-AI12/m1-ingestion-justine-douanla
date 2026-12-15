import json
import hashlib

import oracledb

from ingest.db import get_connection
from ingest.validation import valider_station


def store(
    items: list[dict],
    run_id: str,
    source: str,
    endpoint: str
) -> tuple[int, int]:

    inserted = 0
    duplicates = 0

    sql = """
        INSERT INTO coingecko_raw (
            source,
            endpoint,
            external_id,
            run_id,
            payload,
            payload_hash
        )
        VALUES (
            :source,
            :endpoint,
            :external_id,
            :run_id,
            :payload,
            :payload_hash
        )
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.setinputsizes(
                payload=oracledb.DB_TYPE_JSON
            )

            for item in items:

                external_id = item["id"]

                payload_text = json.dumps(
                    item,
                    sort_keys=True,
                    ensure_ascii=False
                )

                payload_hash = hashlib.sha256(
                    payload_text.encode("utf-8")
                ).hexdigest()

                try:
                    cursor.execute(
                        sql,
                        source=source,
                        endpoint=endpoint,
                        external_id=external_id,
                        run_id=run_id,
                        payload=item,
                        payload_hash=payload_hash
                    )

                    inserted += 1

                except oracledb.IntegrityError as exc:
                    error = exc.args[0]

                    if error.code == 1:
                        duplicates += 1
                    else:
                        raise

            conn.commit()

    return inserted, duplicates

# 
def store_carburants(items, run_id, endpoint):

    inserted = 0
    duplicates = 0
    rejected = 0
    source = "carburants"

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.setinputsizes(
                payload=oracledb.DB_TYPE_JSON
            )

            for item in items:

                external_id = item.get("id")

                if external_id is not None:
                    external_id = str(external_id)

                raisons = valider_station(item)

                # Stockage des donnees invalides
                if raisons:

                    cursor.execute("""
                        INSERT INTO carburants_rejets (
                            source,
                            external_id,
                            run_id,
                            payload,
                            raison
                        )
                        VALUES (
                            :source,
                            :external_id,
                            :run_id,
                            :payload,
                            :raison
                        )
                    """, {
                        "source": source,
                        "external_id": external_id,
                        "run_id": run_id,
                        "payload": item,
                        "raison": "; ".join(raisons)[:1000]
                    })

                    rejected += 1
                    continue

                # Calcul du hash
                payload_text = json.dumps(
                    item,
                    sort_keys=True,
                    ensure_ascii=False
                )

                payload_hash = hashlib.sha256(
                    payload_text.encode("utf-8")
                ).hexdigest()

                # Stockage des donnees conformes
                try:

                    cursor.execute("""
                        INSERT INTO carburants_raw (
                            source,
                            endpoint,
                            external_id,
                            run_id,
                            payload,
                            payload_hash
                        )
                        VALUES (
                            :source,
                            :endpoint,
                            :external_id,
                            :run_id,
                            :payload,
                            :payload_hash
                        )
                    """, {
                        "source": source,
                        "endpoint": endpoint,
                        "external_id": external_id,
                        "run_id": run_id,
                        "payload": item,
                        "payload_hash": payload_hash
                    })

                    inserted += 1

                except oracledb.IntegrityError as exc:

                    if exc.args[0].code == 1:
                        duplicates += 1
                    else:
                        raise

            conn.commit()

    return inserted, duplicates, rejected