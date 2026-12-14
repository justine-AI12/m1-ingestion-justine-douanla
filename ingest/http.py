import requests


def fetch(
    endpoint: str,
    params: dict | None = None
) -> list[dict]:

    response = requests.get(
        endpoint,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    items = response.json()

    if not isinstance(items, list):
        raise ValueError("La réponse doit être une liste.")

    return items