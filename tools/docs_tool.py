"""
tools/docs_tool.py
Google Docs operations: create, read, append content.
"""

from googleapiclient.discovery import build
from auth.google_auth import get_credentials


def _service():
    return build("docs", "v1", credentials=get_credentials())


def create_document(title: str, content: str = "") -> dict:
    """Create a new Google Doc, optionally with initial content."""
    svc = _service()
    doc = svc.documents().create(body={"title": title}).execute()
    doc_id = doc["documentId"]
    if content:
        append_text(doc_id, content)
    url = f"https://docs.google.com/document/d/{doc_id}/edit"
    return {"document_id": doc_id, "title": title, "url": url}


def read_document(document_id: str) -> dict:
    """Read the full text content of a Google Doc."""
    svc = _service()
    doc = svc.documents().get(documentId=document_id).execute()
    title = doc.get("title", "")
    full_text = ""
    for element in doc.get("body", {}).get("content", []):
        if "paragraph" in element:
            for pe in element["paragraph"].get("elements", []):
                full_text += pe.get("textRun", {}).get("content", "")
    return {"document_id": document_id, "title": title, "content": full_text}


def append_text(document_id: str, text: str) -> dict:
    """Append text to the end of a Google Doc."""
    svc = _service()
    doc = svc.documents().get(documentId=document_id).execute()
    end_index = doc["body"]["content"][-1]["endIndex"] - 1
    requests = [
        {
            "insertText": {
                "location": {"index": end_index},
                "text": text,
            }
        }
    ]
    svc.documents().batchUpdate(documentId=document_id, body={"requests": requests}).execute()
    return {"status": f"Text appended to document {document_id}"}


def replace_text(document_id: str, find: str, replace_with: str) -> dict:
    """Find and replace text in a Google Doc."""
    svc = _service()
    requests = [
        {
            "replaceAllText": {
                "containsText": {"text": find, "matchCase": True},
                "replaceText": replace_with,
            }
        }
    ]
    result = svc.documents().batchUpdate(documentId=document_id, body={"requests": requests}).execute()
    occurrences = result.get("replies", [{}])[0].get("replaceAllText", {}).get("occurrencesChanged", 0)
    return {"status": f"Replaced {occurrences} occurrence(s) of '{find}'"}
