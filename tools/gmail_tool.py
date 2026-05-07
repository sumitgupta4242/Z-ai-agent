"""
tools/gmail_tool.py
Gmail operations: read, search, draft, send, label management.
"""

import base64
import email as email_lib
from email.mime.text import MIMEText
from googleapiclient.discovery import build
from auth.google_auth import get_credentials


def _service():
    return build("gmail", "v1", credentials=get_credentials())


def search_emails(query: str, max_results: int = 10) -> list[dict]:
    """Search Gmail threads. query uses Gmail search syntax (e.g. 'from:boss@co.com')."""
    svc = _service()
    results = svc.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    messages = results.get("messages", [])
    output = []
    for msg in messages:
        detail = svc.users().messages().get(userId="me", id=msg["id"], format="metadata",
                                             metadataHeaders=["Subject", "From", "Date"]).execute()
        headers = {h["name"]: h["value"] for h in detail["payload"]["headers"]}
        output.append({
            "id": msg["id"],
            "subject": headers.get("Subject", "(no subject)"),
            "from": headers.get("From", ""),
            "date": headers.get("Date", ""),
            "snippet": detail.get("snippet", ""),
        })
    return output


def read_email(message_id: str) -> dict:
    """Read the full body of an email by message ID."""
    svc = _service()
    msg = svc.users().messages().get(userId="me", id=message_id, format="full").execute()
    headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
    body = ""
    payload = msg["payload"]
    if "parts" in payload:
        for part in payload["parts"]:
            if part["mimeType"] == "text/plain":
                data = part["body"].get("data", "")
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                break
    elif payload["body"].get("data"):
        body = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")
    return {
        "id": message_id,
        "subject": headers.get("Subject", ""),
        "from": headers.get("From", ""),
        "to": headers.get("To", ""),
        "date": headers.get("Date", ""),
        "body": body,
    }


def draft_email(to: str, subject: str, body: str) -> dict:
    """Create a draft email."""
    svc = _service()
    mime = MIMEText(body)
    mime["to"] = to
    mime["subject"] = subject
    raw = base64.urlsafe_b64encode(mime.as_bytes()).decode()
    draft = svc.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
    return {"draft_id": draft["id"], "status": "Draft created"}


def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email immediately."""
    svc = _service()
    mime = MIMEText(body)
    mime["to"] = to
    mime["subject"] = subject
    raw = base64.urlsafe_b64encode(mime.as_bytes()).decode()
    sent = svc.users().messages().send(userId="me", body={"raw": raw}).execute()
    return {"message_id": sent["id"], "status": "Email sent"}


def list_labels() -> list[dict]:
    """List all Gmail labels."""
    svc = _service()
    result = svc.users().labels().list(userId="me").execute()
    return [{"id": l["id"], "name": l["name"]} for l in result.get("labels", [])]


def add_label(message_id: str, label_name: str) -> dict:
    """Add a label to a message (creates label if it doesn't exist)."""
    svc = _service()
    labels = {l["name"]: l["id"] for l in list_labels()}
    if label_name not in labels:
        new_label = svc.users().labels().create(userId="me", body={"name": label_name}).execute()
        label_id = new_label["id"]
    else:
        label_id = labels[label_name]
    svc.users().messages().modify(userId="me", id=message_id,
                                   body={"addLabelIds": [label_id]}).execute()
    return {"status": f"Label '{label_name}' added to message {message_id}"}
