from pathlib import Path
import json

import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from requests import Request

from ingest.http import get_with_retry
from ingest.store import store_carburants
from ingest.db import (
    get_checkpoint,
    set_checkpoint,
    reset_checkpoint
)

load_dotenv()

SOURCE = "carburants"
ENDPOINT = os.environ["CARBURANTS_ENDPOINT"]
LIMIT = 100


def fetch_carburants(offset):

    params = {
        "limit": LIMIT,
        "offset": offset,
        "order_by": "id"
    }

    response = get_with_retry(ENDPOINT, params)
    data = response.json()

    return data["results"], data["total_count"]

def fetch_between(start, end):
    if start >= end:
        raise ValueError("Intervalle invalide")

    offset = 0
    observations = []

    while True:
        items, total_count = fetch_carburants(offset)

        if not items:
            break

        observations.extend(items)
        offset += len(items)

        if offset >= total_count:
            break

        if offset >= 10000:
            raise RuntimeError(
                "Limite de pagination atteinte"
            )

    return observations

def extract_to_file(start, end, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / (
        f"carburants_{start:%Y%m%dT%H%M%S}"
        f"_{end:%Y%m%dT%H%M%S}.raw.json"
    )

    if output_path.exists():
        return str(output_path)

    items = fetch_between(start, end)

    temporary_path = output_path.with_suffix(".tmp")

    temporary_path.write_text(
        json.dumps(items, ensure_ascii=False),
        encoding="utf-8"
    )

    temporary_path.replace(output_path)

    return str(output_path)

def main():

    run_id = (
        datetime.now(timezone.utc)
        .strftime("%Y%m%dT%H%M%SZ")
        + "_"
        + uuid.uuid4().hex
    )

    checkpoint = get_checkpoint(SOURCE)

    offset = int(checkpoint) if checkpoint else 0

    total_read = 0
    total_inserted = 0
    total_duplicates = 0
    total_rejected = 0

    print(f"Run ID : {run_id}")
    print(f"Offset de depart : {offset}")

    while True:

        items, total_count = fetch_carburants(offset)

        if not items:
            reset_checkpoint(SOURCE)
            break

        params = {
            "limit": LIMIT,
            "offset": offset,
            "order_by": "id"
        }

        page_url = Request(
            "GET",
            ENDPOINT,
            params=params
        ).prepare().url

        inserted, duplicates, rejected = store_carburants(
            items,
            run_id,
            page_url
        )

        total_read += len(items)
        total_inserted += inserted
        total_duplicates += duplicates
        total_rejected += rejected

        print(
            f"Offset : {offset} | "
            f"Lus : {len(items)} | "
            f"Inseres : {inserted} | "
            f"Doublons : {duplicates} | "
            f"Rejetes : {rejected}"
        )

        offset += len(items)

        set_checkpoint(SOURCE, str(offset))

        if offset >= total_count:
            reset_checkpoint(SOURCE)
            break

        if offset >= 10000:
            raise RuntimeError(
                "Limite de pagination atteinte"
            )

    print("\n--- BILAN INGESTION ---")
    print(f"Lus : {total_read}")
    print(f"Inseres : {total_inserted}")
    print(f"Doublons : {total_duplicates}")
    print(f"Rejetes : {total_rejected}")
    print("Ingestion terminee")


if __name__ == "__main__":
    main()