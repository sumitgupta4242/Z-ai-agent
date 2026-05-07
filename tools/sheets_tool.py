"""
tools/sheets_tool.py
Google Sheets operations: read, write, append, create spreadsheets.
"""

from googleapiclient.discovery import build
from auth.google_auth import get_credentials


def _service():
    return build("sheets", "v4", credentials=get_credentials())


def create_spreadsheet(title: str) -> dict:
    """Create a new Google Spreadsheet."""
    svc = _service()
    body = {"properties": {"title": title}}
    sheet = svc.spreadsheets().create(body=body, fields="spreadsheetId,spreadsheetUrl").execute()
    return {"spreadsheet_id": sheet["spreadsheetId"], "url": sheet["spreadsheetUrl"]}


def read_range(spreadsheet_id: str, range_notation: str) -> list[list]:
    """
    Read values from a sheet range.
    range_notation example: 'Sheet1!A1:D10' or 'A1:Z100'
    """
    svc = _service()
    result = svc.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id, range=range_notation
    ).execute()
    return result.get("values", [])


def write_range(spreadsheet_id: str, range_notation: str, values: list[list]) -> dict:
    """
    Write values to a specific range.
    values: 2D list, e.g. [['Name', 'Amount'], ['Alice', 500]]
    """
    svc = _service()
    body = {"values": values}
    result = svc.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=range_notation,
        valueInputOption="USER_ENTERED",
        body=body,
    ).execute()
    return {"updated_cells": result.get("updatedCells", 0), "status": "Values written"}


def append_rows(spreadsheet_id: str, range_notation: str, values: list[list]) -> dict:
    """
    Append rows after the last row with data in the given range.
    values: 2D list of rows to append.
    """
    svc = _service()
    body = {"values": values}
    result = svc.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=range_notation,
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body=body,
    ).execute()
    return {"updates": result.get("updates", {}), "status": "Rows appended"}


def clear_range(spreadsheet_id: str, range_notation: str) -> dict:
    """Clear all values in a range."""
    svc = _service()
    svc.spreadsheets().values().clear(
        spreadsheetId=spreadsheet_id, range=range_notation
    ).execute()
    return {"status": f"Range '{range_notation}' cleared"}


def get_sheet_names(spreadsheet_id: str) -> list[str]:
    """Return a list of sheet tab names in the spreadsheet."""
    svc = _service()
    meta = svc.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    return [s["properties"]["title"] for s in meta.get("sheets", [])]
