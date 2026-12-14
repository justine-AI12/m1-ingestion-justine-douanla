import responses
import pytest
from ingest.http import PermanentError
import requests

from ingest.http import fetch


@responses.activate
def test_retry_transient_error(monkeypatch):

    endpoint = "https://api.example.com/data"

    monkeypatch.setattr(
        "ingest.http.time.sleep",
        lambda delay: None
    )

    responses.add(
        responses.GET,
        endpoint,
        status=503
    )

    responses.add(
        responses.GET,
        endpoint,
        json=[{"id": "bitcoin"}],
        status=200
    )

    items = fetch(endpoint)

    assert len(items) == 1
    assert len(responses.calls) == 2


# Test that a permanent error raises PermanentError and does not retry
@responses.activate
def test_permanent_error(monkeypatch):

    endpoint = "https://api.example.com/data"

    monkeypatch.setattr(
        "ingest.http.time.sleep",
        lambda delay: None
    )

    responses.add(
        responses.GET,
        endpoint,
        status=404
    )

    with pytest.raises(PermanentError):
        fetch(endpoint)

    assert len(responses.calls) == 1

# Test that the fetch function retries up to max_attempts and raises an exception if all attempts fail    
@responses.activate
def test_max_attempts(monkeypatch):

    endpoint = "https://api.example.com/data"

    monkeypatch.setattr(
        "ingest.http.time.sleep",
        lambda delay: None
    )

    for _ in range(5):
        responses.add(
            responses.GET,
            endpoint,
            status=503
        )

    with pytest.raises(requests.HTTPError):
        fetch(endpoint)

    assert len(responses.calls) == 5