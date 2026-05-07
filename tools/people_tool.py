"""
tools/people_tool.py
Google People API: search contacts, retrieve emails and phone numbers.
"""

from googleapiclient.discovery import build
from auth.google_auth import get_credentials


def _service():
    return build("people", "v1", credentials=get_credentials())


def search_contacts(query: str, max_results: int = 10) -> list[dict]:
    """Search Google Contacts by name or email."""
    svc = _service()
    result = svc.people().searchContacts(
        query=query,
        readMask="names,emailAddresses,phoneNumbers",
        pageSize=max_results,
    ).execute()
    contacts = []
    for r in result.get("results", []):
        person = r.get("person", {})
        names = person.get("names", [])
        emails = person.get("emailAddresses", [])
        phones = person.get("phoneNumbers", [])
        contacts.append({
            "name": names[0]["displayName"] if names else "(no name)",
            "emails": [e["value"] for e in emails],
            "phones": [p["value"] for p in phones],
        })
    return contacts


def list_contacts(max_results: int = 20) -> list[dict]:
    """List all Google Contacts."""
    svc = _service()
    result = svc.people().connections().list(
        resourceName="people/me",
        pageSize=max_results,
        personFields="names,emailAddresses,phoneNumbers",
    ).execute()
    contacts = []
    for person in result.get("connections", []):
        names = person.get("names", [])
        emails = person.get("emailAddresses", [])
        phones = person.get("phoneNumbers", [])
        contacts.append({
            "name": names[0]["displayName"] if names else "(no name)",
            "emails": [e["value"] for e in emails],
            "phones": [p["value"] for p in phones],
        })
    return contacts


def get_contact_email(name: str) -> str | None:
    """Get the primary email address for a contact by name."""
    results = search_contacts(name, max_results=1)
    if results and results[0]["emails"]:
        return results[0]["emails"][0]
    return None
