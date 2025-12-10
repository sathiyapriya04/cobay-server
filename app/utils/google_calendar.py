from __future__ import annotations

from datetime import datetime
from typing import Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build

from app.config import settings


SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _get_calendar_service():
    if not settings.GOOGLE_CREDENTIALS_FILE or not settings.GOOGLE_CALENDAR_ID:
        return None

    creds = service_account.Credentials.from_service_account_file(
        settings.GOOGLE_CREDENTIALS_FILE,
        scopes=SCOPES,
    )
    service = build("calendar", "v3", credentials=creds)
    return service


def create_event(title: str, description: str | None, start: datetime, end: datetime) -> Optional[str]:
    try:
        service = _get_calendar_service()
        if service is None:
            # Not configured, just skip
            return None

        event_body = {
            "summary": title,
            "description": description or "",
            "start": {"dateTime": start.isoformat(), "timeZone": settings.TIMEZONE},
            "end": {"dateTime": end.isoformat(), "timeZone": settings.TIMEZONE},
        }

        event = service.events().insert(
            calendarId=settings.GOOGLE_CALENDAR_ID,
            body=event_body
        ).execute()

        return event.get("id")
    except Exception as e:
        # If Google Calendar fails, log but don't crash
        print(f"Google Calendar error: {e}")
        return None


def update_event(event_id: str, title: str, description: str | None, start: datetime, end: datetime) -> None:
    service = _get_calendar_service()
    if service is None or not event_id:
        return

    event = service.events().get(calendarId=settings.GOOGLE_CALENDAR_ID, eventId=event_id).execute()
    event["summary"] = title
    event["description"] = description or ""
    event["start"]["dateTime"] = start.isoformat()
    event["end"]["dateTime"] = end.isoformat()

    service.events().update(
        calendarId=settings.GOOGLE_CALENDAR_ID,
        eventId=event_id,
        body=event
    ).execute()


def delete_event(event_id: str) -> None:
    service = _get_calendar_service()
    if service is None or not event_id:
        return

    service.events().delete(
        calendarId=settings.GOOGLE_CALENDAR_ID,
        eventId=event_id
    ).execute()
