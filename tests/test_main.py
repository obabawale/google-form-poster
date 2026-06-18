from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from post_to_google_form._submit import build_payload, post_data
from post_to_google_form._url import get_form_response_url
from post_to_google_form.cli import main, parse_args


class TestBuildPayload:
    def test_no_mappings_passes_row_through(self) -> None:
        row = {"entry.1": "Mr", "entry.2": "Alice"}
        result = build_payload(row)
        assert result == {"entry.1": "Mr", "entry.2": "Alice"}

    def test_with_mappings_renames_keys(self) -> None:
        mappings = {"title": "entry.1", "name": "entry.2"}
        row = {"title": "Mr", "name": "Alice", "extra": "ignored"}
        result = build_payload(row, mappings)
        assert result == {"entry.1": "Mr", "entry.2": "Alice"}

    def test_unmapped_keys_are_omitted(self) -> None:
        mappings = {"title": "entry.1"}
        row = {"title": "Mr", "name": "Alice"}
        result = build_payload(row, mappings)
        assert result == {"entry.1": "Mr"}

    def test_coerces_values_to_strings(self) -> None:
        row = {"entry.1": 42, "entry.2": None}
        result = build_payload(row)
        assert result == {"entry.1": "42", "entry.2": "None"}


class TestPostData:
    @patch("post_to_google_form._submit.requests.post")
    def test_direct_keys(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 200
        data = [{"entry.1": "Mr"}, {"entry.1": "Ms"}]
        results = post_data("https://example.com/formResponse", data)
        assert len(results) == 2
        assert results[0]["index"] == 0
        assert results[0]["status_code"] == 200
        assert results[0]["payload"] == {"entry.1": "Mr"}

    @patch("post_to_google_form._submit.requests.post")
    def test_with_mappings(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 200
        key_mappings = {"title": "entry.1", "name": "entry.2"}
        data = [{"title": "Mr", "name": "Alice"}, {"title": "Ms", "name": "Bob"}]
        results = post_data("https://example.com/formResponse", data, key_mappings)
        assert len(results) == 2
        assert results[0]["payload"] == {"entry.1": "Mr", "entry.2": "Alice"}
        assert results[1]["payload"] == {"entry.1": "Ms", "entry.2": "Bob"}

    @patch("post_to_google_form._submit.requests.post")
    def test_with_dataframe(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 200
        df = pd.DataFrame([{"entry.1": "A"}])
        results = post_data("https://example.com/formResponse", df)
        assert len(results) == 1

    @patch("post_to_google_form._submit.get_form_response_url")
    @patch("post_to_google_form._submit.requests.post")
    def test_resolves_url(
        self, mock_post: MagicMock, mock_resolve: MagicMock
    ) -> None:
        mock_resolve.return_value = "https://example.com/formResponse"
        mock_post.return_value.status_code = 200
        post_data("https://forms.gle/abc", [{"e.1": "v"}])
        mock_resolve.assert_called_once_with("https://forms.gle/abc")
        mock_post.assert_called_once_with(
            "https://example.com/formResponse",
            data={"e.1": "v"},
            timeout=20,
        )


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
        mock_get.return_value.url = "https://docs.google.com/forms/d/e/ID/viewform"
        short = "https://forms.gle/abc123"
        expected = "https://docs.google.com/forms/d/e/ID/formResponse"
        assert get_form_response_url(short) == expected
        mock_get.assert_called_once_with(short, allow_redirects=True, timeout=15)


class TestParseArgs:
    def test_defaults(self) -> None:
        args = parse_args([])
        assert args.file is None
        assert args.url is None
        assert args.key_mappings is None

    def test_with_flags(self) -> None:
        args = parse_args([
            "--file", "data.json",
            "--url", "https://example.com",
            "--key-mappings", "mapping.json",
        ])
        assert args.file == "data.json"
        assert args.url == "https://example.com"
        assert args.key_mappings == "mapping.json"


class TestMain:
    def test_missing_file_exits(self) -> None:
        with pytest.raises(SystemExit):
            main(["--url", "https://example.com/formResponse"])

    @patch("post_to_google_form.cli.load_dotenv")
    def test_missing_url_exits(
        self, mock_load_dotenv: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("GOOGLE_FORM_URL", "")
        data_file = Path(__file__).parent / "test_data.json"
        json.dump([{"entry.1": "Test"}], data_file.open("w"))
        try:
            with pytest.raises(SystemExit):
                main(["--file", str(data_file)])
        finally:
            data_file.unlink(missing_ok=True)

    @patch("post_to_google_form._submit.requests.post")
    def test_submits_rows(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 200
        rows = [{"entry.1": "Alice"}, {"entry.1": "Bob"}]
        data_file = Path(__file__).parent / "test_data.json"
        json.dump(rows, data_file.open("w"))
        try:
            main(["--file", str(data_file), "--url", "https://example.com/formResponse"])
        finally:
            data_file.unlink(missing_ok=True)
        assert mock_post.call_count == 2

    @patch("post_to_google_form._submit.requests.post")
    def test_reports_failure(self, mock_post: MagicMock) -> None:
        mock_post.return_value.status_code = 400
        rows = [{"entry.1": "Carol"}]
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
