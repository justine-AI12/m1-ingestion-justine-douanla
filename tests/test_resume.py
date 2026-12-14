import pytest
import requests

from ingest import coingecko


def test_resume_after_failure(monkeypatch):

    pages = {
        page: [
            {"id": f"coin_{i}"}
            for i in range(
                (page - 1) * 100,
                page * 100
            )
        ]
        for page in range(1, 6)
    }

    state = {"checkpoint": None}
    stored = []
    requested_pages = []
    failure = {"active": False}

    def fake_fetch(endpoint, params):

        page = params["page"]
        requested_pages.append(page)

        if failure["active"] and page == 3:
            raise requests.ConnectionError(
                "Panne reseau simulee"
            )

        return pages.get(page, [])

    def fake_store(items, *args):

        stored.extend(items)

        return len(items), 0

    def fake_get_checkpoint(source):
        return state["checkpoint"]

    def fake_set_checkpoint(source, value):
        state["checkpoint"] = value

    def fake_reset_checkpoint(source):
        state["checkpoint"] = None

    monkeypatch.setattr(coingecko, "fetch", fake_fetch)
    monkeypatch.setattr(coingecko, "store", fake_store)

    monkeypatch.setattr(
        coingecko, "get_checkpoint", fake_get_checkpoint
    )

    monkeypatch.setattr(
        coingecko, "set_checkpoint", fake_set_checkpoint
    )

    monkeypatch.setattr(
        coingecko, "reset_checkpoint", fake_reset_checkpoint
    )

    # Scenario A : collecte sans panne

    coingecko.main()

    reference = stored.copy()

    assert len(reference) == 500
    assert state["checkpoint"] is None

    stored.clear()
    requested_pages.clear()

    # Scenario B : collecte avec panne

    failure["active"] = True

    with pytest.raises(requests.ConnectionError):
        coingecko.main()

    assert state["checkpoint"] == "2"
    assert len(stored) == 200

    # Reprise apres retablissement du reseau

    failure["active"] = False
    requested_pages.clear()

    coingecko.main()

    assert requested_pages[0] == 3
    assert len(stored) == 500
    assert stored == reference
    assert state["checkpoint"] is None