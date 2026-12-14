import requests
import time
import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

RETRYABLE_STATUS_CODES = {
    429, 500, 502, 503, 504
}

class PermanentError(Exception):
    pass


def calculate_backoff(
    attempt: int,
    base: float = 1.0,
    cap: float = 60.0
) -> float:

    delay = base * (2 ** attempt)
    jitter = random.uniform(0, 0.5)

    return min(cap, delay + jitter)

def get_retry_delay(
    response: requests.Response,
    attempt: int
) -> float:

    delay = calculate_backoff(attempt)

    retry_after = response.headers.get("Retry-After")

    if retry_after is None:
        return delay

    try:
        seconds = int(retry_after)

    except ValueError:
        try:
            retry_date = parsedate_to_datetime(retry_after)

            seconds = (
                retry_date - datetime.now(timezone.utc)
            ).total_seconds()

        except (ValueError, TypeError, OverflowError):
            return delay

    return max(delay, seconds)

# Journalisation des erreurs HTTP et des erreurs réseau avec des tentatives de retry
def log_rate_limit(response: requests.Response) -> None:

    limit = response.headers.get("X-RateLimit-Limit")
    remaining = response.headers.get("X-RateLimit-Remaining")
    reset = response.headers.get("X-RateLimit-Reset")
    retry_after = response.headers.get("Retry-After")

    if any(value is not None for value in (
        limit, remaining, reset, retry_after
    )):
        print(
            f"Quota HTTP | "
            f"Limite : {limit} | "
            f"Restant : {remaining} | "
            f"Reset : {reset} | "
            f"Retry-After : {retry_after}"
        )

# Gerer les erreurs HTTP et les erreurs réseau avec des tentatives de retry

def get_with_retry(
    endpoint: str,
    params: dict | None = None,
    max_attempts: int = 5
):

    for attempt in range(max_attempts):

        try:
            response = requests.get(
                endpoint,
                params=params,
                timeout=30
            )

        except (requests.ConnectionError, requests.Timeout):

            if attempt == max_attempts - 1:
                raise

            delay = calculate_backoff(attempt)

            print(f"Erreur reseau. Retry dans {delay:.2f}s")

            time.sleep(delay)

            continue

        log_rate_limit(response)

        if response.status_code in RETRYABLE_STATUS_CODES:


            if attempt == max_attempts - 1:
                response.raise_for_status()

            delay = get_retry_delay(response, attempt)

            print(
                f"HTTP {response.status_code}. "
                f"Retry dans {delay:.2f}s"
            )

            time.sleep(delay)

            continue

        if 400 <= response.status_code < 600:
            raise PermanentError(
                f"Erreur HTTP {response.status_code}"
            )

        return response


def fetch(
    endpoint: str,
    params: dict | None = None
) -> list[dict]:

    response = get_with_retry(
        endpoint,
        params=params
    )

    items = response.json()

    if not isinstance(items, list):
        raise ValueError("La réponse doit être une liste.")

    return items