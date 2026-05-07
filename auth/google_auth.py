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

# Paths inside the Docker container
TOKEN_PATH = "credentials/token.json"
SECRET_PATH = "credentials/client_secret.json"

def get_credentials(client_secret_path: str = SECRET_PATH) -> Credentials:
    """Returns valid Google credentials by checking disk or refreshing."""
    creds = None
    if os.path.exists(TOKEN_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        except Exception:
            os.remove(TOKEN_PATH)
            creds = None

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_token(creds)
            return creds
        except Exception:
            if os.path.exists(TOKEN_PATH):
                os.remove(TOKEN_PATH)
            creds = None

    if creds and creds.valid:
        return creds
    
    return None

def get_auth_flow(client_secret_path: str = SECRET_PATH):
    """Step 1: Create flow and return the URL for the frontend."""
    if not os.path.exists(client_secret_path):
        raise FileNotFoundError("client_secret.json missing.")
        
    flow = InstalledAppFlow.from_client_secrets_file(
        client_secret_path, 
        SCOPES, 
        redirect_uri='urn:ietf:wg:oauth:2.0:oob' # Crucial for manual code
    )
    auth_url, _ = flow.authorization_url(prompt='consent', access_type='offline')
    return flow, auth_url

def complete_auth(flow, code):
    """Step 2: Exchange the code from the UI for a token."""
    flow.fetch_token(code=code)
    creds = flow.credentials
    _save_token(creds)
    return creds

def _save_token(creds: Credentials):
    """Persist credentials to token.json."""
    os.makedirs("credentials", exist_ok=True)
    with open(TOKEN_PATH, "w") as f:
        f.write(creds.to_json())

def save_uploaded_secret(file_bytes: bytes, path: str = SECRET_PATH) -> str:
    """Validate and save an uploaded client_secret.json to disk."""
    data = json.loads(file_bytes)
    if "installed" not in data and "web" not in data:
        raise ValueError("Invalid client_secret.json format.")
    os.makedirs("credentials", exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path

def is_authenticated() -> bool:
    """Check if a usable token exists on disk."""
    if not os.path.exists(TOKEN_PATH):
        return False
    try:
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        return creds.valid or (creds.expired and bool(creds.refresh_token))
    except Exception:
        return False

def clear_token():
    """Remove saved token."""
    if os.path.exists(TOKEN_PATH):
        os.remove(TOKEN_PATH)