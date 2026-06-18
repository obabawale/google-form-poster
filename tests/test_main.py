from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import requests

from post_to_google_form.main import get_form_response_url, main, parse_args


class TestGetFormResponseUrl:
    def test_already_form_response(self) -> None:
        url = "https://docs.google.com/forms/d/e/ID/formResponse"
        assert get_form_response_url(url) == url

    def test_viewform_to_form_response(self) -> None:
        url = "https://docs.google.com/forms/d/e/ID/viewform"
        expected = "https://docs.google.com/forms/d/e/ID/formResponse"
        assert get_form_response_url(url) == expected

    def test_bare_path_appends_form_response(self) -> None:
        url = "https://docs.google.com/forms/d/e/ID"
        expected = "https://docs.google.com/forms/d/e/ID/formResponse"
        assert get_form_response_url(url) == expected

    @patch("requests.get")
    def test_forms_gle_resolved(self, mock_get: MagicMock) -> None:
        mock_get.return_value.url = (
            "https://docs.google.com/forms/d/e/ID/viewform"
        )
        short = "https://forms.gle/abc123"
        expected = "https://docs.google.com/forms/d/e/ID/formResponse"
        assert get_form_response_url(short) == expected
        mock_get.assert_called_once_with(short, allow_redirects=True, timeout=15)


class TestParseArgs:
    def test_defaults(self) -> None:
        args = parse_args([])
        assert args.file is None
        assert args.url is None

    def test_with_flags(self) -> None:
        args = parse_args(["--file", "data.json", "--url", "https://example.com"])
        assert args.file == "data.json"
        assert args.url == "https://example.com"


class TestMain:
    def test_missing_file_exits(self) -> None:
        with pytest.raises(SystemExit):
            main(["--url", "https://example.com/formResponse"])

    @patch("post_to_google_form.main.load_dotenv")
    def test_missing_url_exits(
        self, mock_load_dotenv: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("GOOGLE_FORM_URL", "")
        data_file = Path(__file__).parent / "test_data.json"
        json.dump([{"title": "Mr", "name": "Test"}], data_file.open("w"))
        try:
            with pytest.raises(SystemExit):
                main(["--file", str(data_file)])
        finally:
            data_file.unlink(missing_ok=True)

    @patch("post_to_google_form.main.requests.post")
    def test_submits_rows(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 200
        rows = [
            {"title": "Mr", "name": "Alice", "address": "123 St", "extra": "N/A"},
            {"title": "Ms", "name": "Bob", "address": "456 Ave", "extra": "Note"},
        ]
        data_file = Path(__file__).parent / "test_data.json"
        json.dump(rows, data_file.open("w"))
        try:
            main(["--file", str(data_file), "--url", "https://example.com/formResponse"])
        finally:
            data_file.unlink(missing_ok=True)

        assert mock_post.call_count == 2
        first_call = mock_post.call_args_list[0]
        assert first_call[0][0] == "https://example.com/formResponse"
        assert first_call[1]["data"]["entry.1757839408"] == "Mr"
        assert first_call[1]["data"]["entry.1384172894"] == "Alice"

    @patch("post_to_google_form.main.requests.post")
    def test_reports_failure(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 400
        rows = [{"title": "Dr", "name": "Carol", "address": "789 Rd"}]
        data_file = Path(__file__).parent / "test_data.json"
        json.dump(rows, data_file.open("w"))
        try:
            main(["--file", str(data_file), "--url", "https://example.com/formResponse"])
        finally:
            data_file.unlink(missing_ok=True)
        mock_post.assert_called_once()

    def test_read_error_exits(self) -> None:
        with pytest.raises(SystemExit):
            main(["--file", "/nonexistent/path.json", "--url", "https://example.com/formResponse"])
