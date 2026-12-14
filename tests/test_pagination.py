import responses

from unittest.mock import Mock
from ingest import coingecko


@responses.activate
def test_complete_pagination(monkeypatch):

    endpoint = "https://api.example.com/data"

    monkeypatch.setattr(coingecko, "ENDPOINT", endpoint)
    monkeypatch.setattr(coingecko, "PER_PAGE", 2)

    pages = [
        [{"id": "bitcoin"}, {"id": "ethereum"}],
        [{"id": "solana"}, {"id": "cardano"}],
        [{"id": "dogecoin"}],
        []
    ]

    for page, items in enumerate(pages, start=1):

        responses.add(
            responses.GET,
            f"{endpoint}?page={page}&per_page=2",
            json=items,
            status=200
        )

    mock_store = Mock(
        side_effect=lambda items, *args: (len(items), 0)
    )

    mock_checkpoint = Mock()
    mock_reset = Mock()

    monkeypatch.setattr(coingecko, "store", mock_store)

    monkeypatch.setattr(
        coingecko, "get_checkpoint", lambda source: None
    )

    monkeypatch.setattr(
        coingecko, "set_checkpoint", mock_checkpoint
    )

    monkeypatch.setattr(
        coingecko, "reset_checkpoint", mock_reset
    )

    coingecko.main()

    assert len(responses.calls) == 4

    assert mock_store.call_count == 3

    assert mock_checkpoint.call_count == 3

    total_read = sum(
        len(call.args[0])
        for call in mock_store.call_args_list
    )

    assert total_read == 5

    mock_reset.assert_called_once_with("coingecko")