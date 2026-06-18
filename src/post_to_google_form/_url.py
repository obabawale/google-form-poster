from __future__ import annotations

from urllib.parse import urlparse

import requests


def get_form_response_url(url: str) -> str:
    """Resolve a Google Forms view URL to its formResponse endpoint."""
    parsed = urlparse(url)

    if "forms.gle" in parsed.netloc:
        resolved = requests.get(url, allow_redirects=True, timeout=15).url
        parsed = urlparse(resolved)

    if parsed.path.endswith("/viewform"):
        return f"{parsed.scheme}://{parsed.netloc}{parsed.path.replace('/viewform', '/formResponse')}"

    if parsed.path.endswith("/formResponse"):
        return url

    return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}/formResponse"
