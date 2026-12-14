import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv

from ingest.http import fetch
from ingest.store import store

load_dotenv()

SOURCE = "coingecko"
ENDPOINT = os.environ["COINGECKO_ENDPOINT"]


def main():

    run_id = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "_"
        + uuid.uuid4().hex
    )

    print(f"Run ID : {run_id}")

    items = fetch(ENDPOINT)

    print(f"Objets collectés : {len(items)}")

    inserted, duplicates = store(
        items,
        run_id,
        SOURCE,
        ENDPOINT
    )

    print(f"Lignes insérées : {inserted}")
    print(f"Doublons ignorés : {duplicates}")
    print("Ingestion terminée.")


if __name__ == "__main__":
    main()