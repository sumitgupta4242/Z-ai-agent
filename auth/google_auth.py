"""
auth/google_auth.py
Handles OAuth2 authentication and token persistence for Google APIs.
"""

import os
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/contacts.readonly",
]

# Use absolute path in home directory — works regardless of working directory
TOKEN_PATH = os.path.join(os.path.expanduser("~"), ".workspace_ai_token.json")
SECRET_PATH = "client_secret.json"


def get_credentials(client_secret_path: str = SECRET_PATH) -> Credentials:
    """
    Returns valid Google credentials.
    - If token exists and is valid, uses it directly.
    - If token is expired but has refresh_token, refreshes it.
    - If token is missing/broken/incomplete, deletes it and runs fresh OAuth flow.
    """
    creds = None

    # Try loading existing token
    if os.path.exists(TOKEN_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
            # Validate it has the required fields
            if not creds.client_id or not creds.client_secret:
                raise ValueError("Token missing client_id or client_secret")
        except Exception as e:
            # Broken token — delete it and start fresh
            try:
                os.remove(TOKEN_PATH)
            except Exception:
                pass
            creds = None

    # Try refreshing if expired
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_token(creds)
            return creds
        except Exception:
            # Refresh failed — delete and re-auth
            try:
                os.remove(TOKEN_PATH)
            except Exception:
                pass
            creds = None

    # Already valid
    if creds and creds.valid:
        return creds

    # Fresh OAuth flow
    if not os.path.exists(client_secret_path):
        raise FileNotFoundError(
            "client_secret.json not found. Please upload it via the setup page."
        )

    flow = InstalledAppFlow.from_client_secrets_file(client_secret_path, SCOPES)
    creds = flow.run_local_server(
        port=0,
        prompt="consent",          # always ask for consent so we get refresh_token
        access_type="offline",     # ensure refresh_token is returned
    )
    _save_token(creds)
    return creds


def _save_token(creds: Credentials):
    """Persist credentials to TOKEN_PATH."""
    with open(TOKEN_PATH, "w") as f:
        f.write(creds.to_json())


def save_uploaded_secret(file_bytes: bytes, path: str = SECRET_PATH) -> str:
    """Validate and save an uploaded client_secret.json to disk."""
    data = json.loads(file_bytes)
    if "installed" not in data and "web" not in data:
        raise ValueError(
            "Invalid client_secret.json. Must be a Desktop App OAuth credential "
            "downloaded from Google Cloud Console."
        )
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


def is_authenticated() -> bool:
    """Check if a usable token exists on disk."""
    if not os.path.exists(TOKEN_PATH):
        return False
    try:
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        if not creds.client_id or not creds.client_secret:
            return False
        return creds.valid or (creds.expired and bool(creds.refresh_token))
    except Exception:
        return False


def clear_token():
    """Remove saved token — forces re-auth on next run."""
    if os.path.exists(TOKEN_PATH):
        try:
            os.remove(TOKEN_PATH)
            return True
        except Exception as e:
            raise Exception(f"Failed to delete token: {e}")
    return True