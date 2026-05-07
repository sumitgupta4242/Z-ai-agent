"""
tools/drive_tool.py
Google Drive operations: search, upload, share, delete.
"""

import os
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload
from auth.google_auth import get_credentials
import io


def _service():
    return build("drive", "v3", credentials=get_credentials())


def search_files(query: str, max_results: int = 10) -> list[dict]:
    """
    Search Drive files. query uses Drive query syntax.
    Examples: "name contains 'invoice'", "mimeType='application/pdf'"
    """
    svc = _service()
    result = svc.files().list(
        q=query,
        pageSize=max_results,
        fields="files(id, name, mimeType, modifiedTime, webViewLink, size)",
    ).execute()
    return result.get("files", [])


def upload_file(local_path: str, parent_folder_id: str = None, mime_type: str = None) -> dict:
    """Upload a local file to Google Drive."""
    svc = _service()
    filename = os.path.basename(local_path)
    if not mime_type:
        import mimetypes
        mime_type, _ = mimetypes.guess_type(local_path)
        mime_type = mime_type or "application/octet-stream"
    metadata = {"name": filename}
    if parent_folder_id:
        metadata["parents"] = [parent_folder_id]
    media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)
    file = svc.files().create(body=metadata, media_body=media, fields="id, name, webViewLink").execute()
    return {"file_id": file["id"], "name": file["name"], "link": file.get("webViewLink", "")}


def upload_bytes(content: bytes, filename: str, mime_type: str = "text/plain",
                  parent_folder_id: str = None) -> dict:
    """Upload in-memory bytes content as a Drive file."""
    svc = _service()
    metadata = {"name": filename}
    if parent_folder_id:
        metadata["parents"] = [parent_folder_id]
    media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mime_type)
    file = svc.files().create(body=metadata, media_body=media, fields="id, name, webViewLink").execute()
    return {"file_id": file["id"], "name": file["name"], "link": file.get("webViewLink", "")}


def share_file(file_id: str, email: str, role: str = "reader") -> dict:
    """
    Share a Drive file with someone.
    role: 'reader', 'commenter', 'writer', 'owner'
    """
    svc = _service()
    svc.permissions().create(
        fileId=file_id,
        body={"type": "user", "role": role, "emailAddress": email},
        sendNotificationEmail=True,
    ).execute()
    return {"status": f"File {file_id} shared with {email} as {role}"}


def make_public(file_id: str) -> dict:
    """Make a Drive file publicly readable."""
    svc = _service()
    svc.permissions().create(fileId=file_id, body={"type": "anyone", "role": "reader"}).execute()
    file = svc.files().get(fileId=file_id, fields="webViewLink").execute()
    return {"status": "File is now public", "link": file.get("webViewLink", "")}


def delete_file(file_id: str) -> dict:
    """Move a file to trash."""
    svc = _service()
    svc.files().update(fileId=file_id, body={"trashed": True}).execute()
    return {"status": f"File {file_id} moved to trash"}


def create_folder(name: str, parent_folder_id: str = None) -> dict:
    """Create a folder in Drive."""
    svc = _service()
    metadata = {"name": name, "mimeType": "application/vnd.google-apps.folder"}
    if parent_folder_id:
        metadata["parents"] = [parent_folder_id]
    folder = svc.files().create(body=metadata, fields="id, name").execute()
    return {"folder_id": folder["id"], "name": folder["name"]}
