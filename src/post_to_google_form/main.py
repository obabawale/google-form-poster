#! env/bin/python
import os
import pandas as pd
import requests
from dotenv import load_dotenv
from urllib.parse import urlparse

load_dotenv()

try:
    df = pd.read_json(os.getenv("FILE_PATH", ""))
except (FileNotFoundError, ValueError) as e:
    print(f"Error reading {os.getenv('FILE_PATH', '')}: {e}")
    exit(1)

# print(df)
FORM_URL = os.getenv("GOOGLE_FORM_URL")


def get_form_response_url(url: str) -> str:
    parsed = urlparse(url)

    # Resolve short share links to the real forms URL.
    if "forms.gle" in parsed.netloc:
        resolved = requests.get(url, allow_redirects=True, timeout=15).url
        parsed = urlparse(resolved)

    if parsed.path.endswith("/viewform"):
        return f"{parsed.scheme}://{parsed.netloc}{parsed.path.replace('/viewform', '/formResponse')}"

    if parsed.path.endswith("/formResponse"):
        return url

    return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}/formResponse"


if not FORM_URL:
    print("Error: GOOGLE_FORM_URL is missing in .env")
    exit(1)

submit_url = get_form_response_url(FORM_URL)
print(f"Submit URL: {submit_url}")


for i, row in df.iterrows():
    title = row.get("title", "")
    name = row.get("name", "")
    address = row.get("address", "")
    extra = row.get("extra", "N/A")

    # Choice fields in Google Forms may reject punctuation variants like "Dr.".
    title = title.strip("")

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
