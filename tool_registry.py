"""
tool_registry.py
Maps tool names (as understood by the LLM) to Python callables and their schemas.
This is the single source of truth for what tools the agent can use.
"""

from tools.gmail_tool import search_emails, read_email, draft_email, send_email, list_labels, add_label
from tools.calendar_tool import list_upcoming_events, create_event, delete_event, check_availability
from tools.drive_tool import search_files, upload_file, share_file, make_public, delete_file, create_folder
from tools.sheets_tool import create_spreadsheet, read_range, write_range, append_rows, get_sheet_names
from tools.docs_tool import create_document, read_document, append_text, replace_text
from tools.people_tool import search_contacts, list_contacts, get_contact_email

# Registry: tool_name → {function, description, parameters}
TOOLS = {
    # ── Gmail ──────────────────────────────────────────────────────────────
    "gmail_search": {
        "fn": search_emails,
        "description": "Search Gmail messages. Use Gmail search syntax.",
        "params": {"query": "str", "max_results": "int (optional, default 10)"},
    },
    "gmail_read": {
        "fn": read_email,
        "description": "Read full body of an email by its message ID.",
        "params": {"message_id": "str"},
    },
    "gmail_draft": {
        "fn": draft_email,
        "description": "Create a draft email (does NOT send it).",
        "params": {"to": "str", "subject": "str", "body": "str"},
    },
    "gmail_send": {
        "fn": send_email,
        "description": "Send an email immediately.",
        "params": {"to": "str", "subject": "str", "body": "str"},
    },
    "gmail_list_labels": {
        "fn": list_labels,
        "description": "List all Gmail labels.",
        "params": {},
    },
    "gmail_add_label": {
        "fn": add_label,
        "description": "Add a label to a Gmail message.",
        "params": {"message_id": "str", "label_name": "str"},
    },
    # ── Calendar ───────────────────────────────────────────────────────────
    "calendar_list": {
        "fn": list_upcoming_events,
        "description": "List upcoming Google Calendar events.",
        "params": {"max_results": "int (optional, default 10)"},
    },
    "calendar_create": {
        "fn": create_event,
        "description": "Create a Google Calendar event.",
        "params": {
            "summary": "str",
            "start_datetime": "ISO8601 str e.g. 2025-01-15T10:00:00+05:30",
            "end_datetime": "ISO8601 str",
            "description": "str (optional)",
            "location": "str (optional)",
            "attendees": "list[str] of email addresses (optional)",
        },
    },
    "calendar_delete": {
        "fn": delete_event,
        "description": "Delete a calendar event by its ID.",
        "params": {"event_id": "str"},
    },
    "calendar_availability": {
        "fn": check_availability,
        "description": "Check what events exist on a specific date.",
        "params": {"date_str": "str YYYY-MM-DD"},
    },
    # ── Drive ──────────────────────────────────────────────────────────────
    "drive_search": {
        "fn": search_files,
        "description": "Search Google Drive files using Drive query syntax.",
        "params": {"query": "str", "max_results": "int (optional)"},
    },
    "drive_upload": {
        "fn": upload_file,
        "description": "Upload a local file to Google Drive.",
        "params": {"local_path": "str", "parent_folder_id": "str (optional)", "mime_type": "str (optional)"},
    },
    "drive_share": {
        "fn": share_file,
        "description": "Share a Drive file with a specific user.",
        "params": {"file_id": "str", "email": "str", "role": "str: reader|commenter|writer"},
    },
    "drive_make_public": {
        "fn": make_public,
        "description": "Make a Drive file publicly accessible via link.",
        "params": {"file_id": "str"},
    },
    "drive_delete": {
        "fn": delete_file,
        "description": "Move a Drive file to the trash.",
        "params": {"file_id": "str"},
    },
    "drive_create_folder": {
        "fn": create_folder,
        "description": "Create a folder in Google Drive.",
        "params": {"name": "str", "parent_folder_id": "str (optional)"},
    },
    # ── Sheets ─────────────────────────────────────────────────────────────
    "sheets_create": {
        "fn": create_spreadsheet,
        "description": "Create a new Google Spreadsheet.",
        "params": {"title": "str"},
    },
    "sheets_read": {
        "fn": read_range,
        "description": "Read cell values from a Google Sheet range.",
        "params": {"spreadsheet_id": "str", "range_notation": "str e.g. Sheet1!A1:D10"},
    },
    "sheets_write": {
        "fn": write_range,
        "description": "Write values to a specific range in a Google Sheet.",
        "params": {"spreadsheet_id": "str", "range_notation": "str", "values": "list[list]"},
    },
    "sheets_append": {
        "fn": append_rows,
        "description": "Append rows to the end of data in a Google Sheet.",
        "params": {"spreadsheet_id": "str", "range_notation": "str", "values": "list[list]"},
    },
    "sheets_get_names": {
        "fn": get_sheet_names,
        "description": "Get the names of all sheet tabs in a spreadsheet.",
        "params": {"spreadsheet_id": "str"},
    },
    # ── Docs ───────────────────────────────────────────────────────────────
    "docs_create": {
        "fn": create_document,
        "description": "Create a new Google Doc.",
        "params": {"title": "str", "content": "str (optional initial content)"},
    },
    "docs_read": {
        "fn": read_document,
        "description": "Read the text content of a Google Doc.",
        "params": {"document_id": "str"},
    },
    "docs_append": {
        "fn": append_text,
        "description": "Append text to the end of a Google Doc.",
        "params": {"document_id": "str", "text": "str"},
    },
    "docs_replace": {
        "fn": replace_text,
        "description": "Find and replace text in a Google Doc.",
        "params": {"document_id": "str", "find": "str", "replace_with": "str"},
    },
    # ── People ─────────────────────────────────────────────────────────────
    "people_search": {
        "fn": search_contacts,
        "description": "Search Google Contacts by name or email.",
        "params": {"query": "str", "max_results": "int (optional)"},
    },
    "people_list": {
        "fn": list_contacts,
        "description": "List all Google Contacts.",
        "params": {"max_results": "int (optional, default 20)"},
    },
    "people_get_email": {
        "fn": get_contact_email,
        "description": "Get the primary email address of a contact by name.",
        "params": {"name": "str"},
    },
}


def get_tool_schemas_text() -> str:
    """Return a formatted text description of all tools for inclusion in LLM prompts."""
    lines = []
    for name, info in TOOLS.items():
        param_str = ", ".join(f"{k}: {v}" for k, v in info["params"].items()) or "none"
        lines.append(f"- {name}({param_str})\n  → {info['description']}")
    return "\n".join(lines)


def execute_tool(tool_name: str, params: dict):
    """Execute a tool by name with the given parameters."""
    if tool_name not in TOOLS:
        raise ValueError(f"Unknown tool: '{tool_name}'. Available: {list(TOOLS.keys())}")
    fn = TOOLS[tool_name]["fn"]
    return fn(**params)
