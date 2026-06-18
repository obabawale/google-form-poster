from __future__ import annotations

import argparse
import json
import os
import sys

import pandas as pd
from dotenv import load_dotenv

from post_to_google_form._submit import build_payload, post_data
from post_to_google_form._url import get_form_response_url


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
    parser.add_argument(
        "--key-mappings",
        help="Path to a JSON file mapping your data keys to entry IDs "
             "(default: $KEY_MAPPINGS)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    load_dotenv()

    file_path = args.file or os.getenv("FILE_PATH", "")
    form_url = args.url or os.getenv("GOOGLE_FORM_URL", "")
    mappings_path = args.key_mappings or os.getenv("KEY_MAPPINGS", "")

    if not file_path:
        print("Error: FILE_PATH is required")
        sys.exit(1)

    if not form_url:
        print("Error: GOOGLE_FORM_URL is required")
        sys.exit(1)

    try:
        df = pd.read_json(file_path)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error reading {file_path}: {e}")
        sys.exit(1)

    key_mappings: dict[str, str] | None = None
    if mappings_path:
        with open(mappings_path) as f:
            key_mappings = json.load(f)

    submit_url = get_form_response_url(form_url)
    print(f"Submit URL: {submit_url}")

    results = post_data(submit_url, df, key_mappings)
    for r in results:
        status = r["status_code"]
        payload = r["payload"]
        if status >= 400:
            print(f"Submission failed for row {r['index'] + 1}.")
            print(f"Failed payload: {payload}")
        print(f"Row {r['index'] + 1}: payload={payload}, status={status}")

    print("Done!")


if __name__ == "__main__":
    main()
