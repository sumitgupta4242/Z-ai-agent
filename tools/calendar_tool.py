"""
tools/calendar_tool.py
Google Calendar operations: list events, create events, check availability.
"""

from datetime import datetime, timezone, timedelta
from googleapiclient.discovery import build
from auth.google_auth import get_credentials


def _service():
    return build("calendar", "v3", credentials=get_credentials())


def list_upcoming_events(max_results: int = 10, calendar_id: str = "primary") -> list[dict]:
    """List upcoming calendar events."""
    svc = _service()
    now = datetime.now(timezone.utc).isoformat()
    result = svc.events().list(
        calendarId=calendar_id,
        timeMin=now,
        maxResults=max_results,
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    events = []
    for e in result.get("items", []):
        start = e["start"].get("dateTime", e["start"].get("date", ""))
        end = e["end"].get("dateTime", e["end"].get("date", ""))
        events.append({
            "id": e["id"],
            "summary": e.get("summary", "(no title)"),
            "start": start,
            "end": end,
            "location": e.get("location", ""),
            "description": e.get("description", ""),
            "attendees": [a["email"] for a in e.get("attendees", [])],
        })
    return events


def create_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    description: str = "",
    location: str = "",
    attendees: list[str] = None,
    calendar_id: str = "primary",
) -> dict:
    """
    Create a calendar event.
    start_datetime / end_datetime must be ISO 8601, e.g. '2025-01-15T10:00:00+05:30'
    """
    svc = _service()
    event_body = {
        "summary": summary,
        "description": description,
        "location": location,
        "start": {"dateTime": start_datetime},
        "end": {"dateTime": end_datetime},
    }
    if attendees:
        event_body["attendees"] = [{"email": a} for a in attendees]
    created = svc.events().insert(calendarId=calendar_id, body=event_body,
                                   sendNotifications=True).execute()
    return {"event_id": created["id"], "link": created.get("htmlLink", ""), "status": "Event created"}


def delete_event(event_id: str, calendar_id: str = "primary") -> dict:
    """Delete a calendar event by ID."""
    svc = _service()
    svc.events().delete(calendarId=calendar_id, eventId=event_id).execute()
    return {"status": f"Event {event_id} deleted"}


def check_availability(date_str: str, calendar_id: str = "primary") -> list[dict]:
    """List events for a specific date to check availability. date_str: 'YYYY-MM-DD'"""
    svc = _service()
    day_start = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)
    result = svc.events().list(
        calendarId=calendar_id,
        timeMin=day_start.isoformat(),
        timeMax=day_end.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    events = []
    for e in result.get("items", []):
        events.append({
            "summary": e.get("summary", "(no title)"),
            "start": e["start"].get("dateTime", e["start"].get("date")),
            "end": e["end"].get("dateTime", e["end"].get("date")),
        })
    return events
