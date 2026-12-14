import oracledb

from unittest.mock import MagicMock
from types import SimpleNamespace

from ingest.store import store


def test_store_duplicates(monkeypatch):

    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_conn.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor
    mock_cursor.__enter__.return_value = mock_cursor

    duplicate_error = oracledb.IntegrityError(
        SimpleNamespace(
            code=1,
            message="ORA-00001: unique constraint violated"
        )
    )

    mock_cursor.execute.side_effect = [
        None,
        None,
        duplicate_error
    ]

    monkeypatch.setattr(
        "ingest.store.get_connection",
        lambda: mock_conn
    )

    items = [
        {"id": "bitcoin", "price": 50000},
        {"id": "bitcoin", "price": 51000},
        {"id": "bitcoin", "price": 50000}
    ]

    inserted, duplicates = store(
        items,
        "test_run",
        "coingecko",
        "https://api.example.com/data"
    )

    assert inserted == 2
    assert duplicates == 1

    assert mock_cursor.execute.call_count == 3

    mock_conn.commit.assert_called_once()