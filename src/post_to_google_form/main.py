from __future__ import annotations

import argparse
import os
import sys
from urllib.parse import urlparse

import pandas as pd
import requests
from dotenv import load_dotenv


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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Submit data rows from a JSON file to a Google Form."
    )
    parser.add_argument(
        "--file",
        help="Path to the JSON data file (default: $FILE_PATH)",
    )
    parser.add_argument(
        "--url",
        help="Google Form URL (default: $GOOGLE_FORM_URL)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    load_dotenv()

    file_path = args.file or os.getenv("FILE_PATH", "")
    form_url = args.url or os.getenv("GOOGLE_FORM_URL", "")

    if not file_path:
        print("Error: FILE_PATH is required (--file flag or FILE_PATH env var)")
        sys.exit(1)

    if not form_url:
        print("Error: GOOGLE_FORM_URL is required (--url flag or GOOGLE_FORM_URL env var)")
        sys.exit(1)

    try:
        df = pd.read_json(file_path)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error reading {file_path}: {e}")
        sys.exit(1)

    submit_url = get_form_response_url(form_url)
    print(f"Submit URL: {submit_url}")

    for i, row in df.iterrows():
        title = str(row.get("title", "")).strip()
        name = str(row.get("name", ""))
        address = str(row.get("address", ""))
        extra = str(row.get("extra", "N/A"))

        data = {
            "entry.1757839408": title,
            "entry.1384172894": name,
            "entry.1312575986": address,
            "entry.833810769": extra,
        }

        response = requests.post(submit_url, data=data, timeout=20)
        if response.status_code >= 400:
            print(
                f"Submission failed for row {i + 1}. "
                "Check field validation (for example allowed choice values)."
            )
            print(f"Failed payload: {data}")

        print(
            f"Row {i + 1}: title={title}, name={name}, address={address}, extra={extra}, "
            f"status={response.status_code}"
        )

    print("Done!")


if __name__ == "__main__":
    main()
