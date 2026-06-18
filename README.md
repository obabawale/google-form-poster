# Google Form Poster

Submit data rows from a JSON file to a Google Form via POST requests.

## Installation

```bash
pip install google-form-poster
```

## Usage

```bash
post-to-google-form --file data.json --url https://docs.google.com/forms/d/e/.../viewform
```

Both flags fall back to `FILE_PATH` and `GOOGLE_FORM_URL` environment variables (loaded from `.env` if present).
