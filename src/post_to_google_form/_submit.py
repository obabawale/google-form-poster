from __future__ import annotations

from typing import Any

import pandas as pd
import requests

from post_to_google_form._url import get_form_response_url


def build_payload(
    row: dict[str, Any],
    key_mappings: dict[str, str] | None = None,
) -> dict[str, str]:
    """Map a row's keys to Google Form entry IDs.

    If *key_mappings* is provided, only mapped keys are kept and renamed.
    Otherwise the row is returned as-is (keys are assumed to be entry IDs).
    """
    if key_mappings is None:
        return {k: str(v) for k, v in row.items()}

    return {key_mappings[k]: str(v) for k, v in row.items() if k in key_mappings}


def post_data(
    url: str,
    data: list[dict[str, Any]] | pd.DataFrame,
    key_mappings: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Submit data rows to a Google Form.

    Parameters
    ----------
    url:
        Google Form URL — a ``viewform``, ``formResponse``, or ``forms.gle``
        short link.  It will be resolved to the correct endpoint automatically.
    data:
        Rows to submit.  Each dict's keys should match the keys in
        *key_mappings* (or be entry IDs directly if no mappings are given).
    key_mappings:
        Optional mapping from your data keys to Google Form entry IDs.
        ``{"name": "entry.12345", "email": "entry.67890"}``

    Returns
    -------
    list[dict[str, Any]]
        One dict per row with keys ``"index"``, ``"status_code"``, and
        ``"payload"`` (the data that was actually POSTed).
    """
    submit_url = get_form_response_url(url)

    if isinstance(data, pd.DataFrame):
        data = data.to_dict(orient="records")

    results: list[dict[str, Any]] = []
    for i, row in enumerate(data):
        payload = build_payload(row, key_mappings)
        resp = requests.post(submit_url, data=payload, timeout=20)
        results.append({
            "index": i,
            "status_code": resp.status_code,
            "payload": payload,
        })

    return results
