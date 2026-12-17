import json
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from ingest.carburants import (
    fetch_between,
    extract_to_file
)


START = datetime(2026, 12, 16, tzinfo=timezone.utc)
END = datetime(2026, 12, 17, tzinfo=timezone.utc)


def test_fetch_between_pagination():

    with patch(
        "ingest.carburants.fetch_carburants"
    ) as mock_fetch:

        mock_fetch.side_effect = [
            ([{"id": 1}, {"id": 2}], 3),
            ([{"id": 3}], 3)
        ]

        result = fetch_between(START, END)

        assert len(result) == 3
        assert mock_fetch.call_count == 2

        mock_fetch.assert_any_call(0)
        mock_fetch.assert_any_call(2)


def test_intervalle_invalide():

    with pytest.raises(ValueError):
        fetch_between(END, START)


def test_extract_to_file(tmp_path):

    items = [{"id": 1}, {"id": 2}]

    with patch(
        "ingest.carburants.fetch_between",
        return_value=items
    ) as mock_fetch:

        path1 = extract_to_file(START, END, tmp_path)
        path2 = extract_to_file(START, END, tmp_path)

        assert path1 == path2
        assert mock_fetch.call_count == 1

        with open(path1, encoding="utf-8") as file:
            assert json.load(file) == items