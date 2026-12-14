import requests


def fetch(endpoint: str) -> list[dict]:

    response = requests.get(endpoint, timeout=30)

    response.raise_for_status()

    items = response.json()

    if not isinstance(items, list):
        raise ValueError("La réponse doit être une liste.")

    return items