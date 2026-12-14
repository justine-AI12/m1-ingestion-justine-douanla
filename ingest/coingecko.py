import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from requests import Request

from ingest.http import fetch
from ingest.store import store
from ingest.db import (
    get_checkpoint,
    set_checkpoint,
    reset_checkpoint
)

load_dotenv()

SOURCE = "coingecko"
ENDPOINT = os.environ["COINGECKO_ENDPOINT"]
PER_PAGE = 100


def main():

    run_id = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "_"
        + uuid.uuid4().hex
    )

    checkpoint = get_checkpoint(SOURCE)

    if checkpoint is None:
        page = 1
    else:
        page = int(checkpoint) + 1

    total_read = 0
    total_inserted = 0
    total_duplicates = 0

    print(f"Run ID : {run_id}")
    print(f"Page de demarrage : {page}")

    while True:

        params = {
            "page": page,
            "per_page": PER_PAGE
        }

        page_url = Request(
            "GET", ENDPOINT, params=params
        ).prepare().url

        items = fetch(ENDPOINT, params)

        if not items:
            reset_checkpoint(SOURCE)
            break

        inserted, duplicates = store(
            items,
            run_id,
            SOURCE,
            page_url
        )

        set_checkpoint(SOURCE, str(page))

        total_read += len(items)
        total_inserted += inserted
        total_duplicates += duplicates

        print(
            f"Page {page} | "
            f"URL : {page_url} | "
            f"Lus : {len(items)} | "
            f"Inseres : {inserted} | "
            f"Doublons : {duplicates}"
        )

        page += 1

    print(f"Total collectes : {total_read}")
    print(f"Total inseres : {total_inserted}")
    print(f"Total doublons : {total_duplicates}")
    print("Ingestion terminee.")


if __name__ == "__main__":
    main()