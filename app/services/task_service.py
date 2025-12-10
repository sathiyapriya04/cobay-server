from datetime import datetime, timedelta
from typing import List, Optional

from bson import ObjectId
from pytz import timezone

from app.config import settings
from app.models.task_model import tasks_collection
from app.schemas.task_schema import TaskCreate, TaskOut, TaskUpdate
from app.utils import google_calendar
from app.utils.email_service import send_email


def _to_str_id(doc):
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    return doc


async def create_task(task_in: TaskCreate) -> TaskOut:
    now = datetime.now(timezone(settings.TIMEZONE))

    # Create calendar event end = deadline + 1 hour
    # Wrap in try-except to avoid blocking task creation if Google Calendar fails
    event_id = None
    try:
        end_time = task_in.deadline + timedelta(hours=1)
        event_id = google_calendar.create_event(
            title=task_in.title,
            description=task_in.description,
            start=task_in.deadline,
            end=end_time,
        )
    except Exception as e:
        # Log error but don't fail task creation
        print(f"Warning: Failed to create Google Calendar event: {e}")
        event_id = None

    doc = {
        "title": task_in.title,
        "description": task_in.description,
        "deadline": task_in.deadline,
        "status": "pending",
        "priority": "normal",
        "carry_count": 0,
        "google_event_id": event_id,
        "created_at": now,
        "updated_at": now,
    }

    try:
        result = await tasks_collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return TaskOut(**_to_str_id(doc))
    except Exception as e:
        # Database connection error
        raise Exception(f"Database error: Failed to connect to MongoDB. Please ensure MongoDB is running. {str(e)}")


async def list_tasks(status: Optional[str] = None) -> List[TaskOut]:
    try:
        query = {}
        if status:
            query["status"] = status

        cursor = tasks_collection.find(query).sort("deadline", 1)
        tasks: List[TaskOut] = []
        async for doc in cursor:
            tasks.append(TaskOut(**_to_str_id(doc)))
        return tasks
    except Exception as e:
        # Return empty list if database connection fails
        print(f"Database error in list_tasks: {e}")
        return []


async def get_task(task_id: str) -> Optional[TaskOut]:
    doc = await tasks_collection.find_one({"_id": ObjectId(task_id)})
    if not doc:
        return None
    return TaskOut(**_to_str_id(doc))


async def update_task_status(task_id: str, status: str) -> Optional[TaskOut]:
    now = datetime.now(timezone(settings.TIMEZONE))
    update = {"$set": {"status": status, "updated_at": now}}

    doc = await tasks_collection.find_one_and_update(
        {"_id": ObjectId(task_id)},
        update,
        return_document=True,
    )
    if not doc:
        return None
    return TaskOut(**_to_str_id(doc))


async def update_task(task_id: str, task_in: TaskUpdate) -> Optional[TaskOut]:
    """
    Update editable fields of a task (title, description, deadline) and keep
    Google Calendar in sync when those fields change.
    """
    now = datetime.now(timezone(settings.TIMEZONE))

    update_fields: dict = {}
    if task_in.title is not None:
        update_fields["title"] = task_in.title
    if task_in.description is not None:
        update_fields["description"] = task_in.description
    if task_in.deadline is not None:
        update_fields["deadline"] = task_in.deadline

    if not update_fields:
        # Nothing to update; just return current task if it exists
        return await get_task(task_id)

    update_fields["updated_at"] = now

    doc = await tasks_collection.find_one_and_update(
        {"_id": ObjectId(task_id)},
        {"$set": update_fields},
        return_document=True,
    )

    if not doc:
        return None

    # Keep Google Calendar event aligned with any changed fields
    try:
        if any(k in update_fields for k in ("title", "description", "deadline")):
            google_calendar.update_event(
                event_id=doc.get("google_event_id"),
                title=doc["title"],
                description=doc.get("description"),
                start=doc["deadline"],
                end=doc["deadline"] + timedelta(hours=1),
            )
    except Exception as e:
        # Log but don't fail the request
        print(f"Warning: Failed to update Google Calendar event: {e}")

    return TaskOut(**_to_str_id(doc))


async def delete_task(task_id: str) -> bool:
    """
    Delete a task and its associated Google Calendar event (if any).
    """
    doc = await tasks_collection.find_one({"_id": ObjectId(task_id)})
    if not doc:
        return False

    try:
        google_calendar.delete_event(doc.get("google_event_id"))
    except Exception as e:
        # Log but don't block deletion
        print(f"Warning: Failed to delete Google Calendar event: {e}")

    result = await tasks_collection.delete_one({"_id": doc["_id"]})
    return result.deleted_count == 1


async def get_pending_tasks_for_today() -> List[dict]:
    tz = timezone(settings.TIMEZONE)
    now = datetime.now(tz)
    start_of_day = tz.localize(datetime(now.year, now.month, now.day, 0, 0, 0))
    end_of_day = start_of_day + timedelta(days=1)

    cursor = tasks_collection.find({
        "status": "pending",
        "deadline": {"$gte": start_of_day, "$lt": end_of_day},
    }).sort("deadline", 1)

    tasks = []
    async for doc in cursor:
        tasks.append(_to_str_id(doc))
    return tasks


async def carry_forward_overdue_tasks() -> None:
    """
    At end of day: for all tasks where deadline < now and status = pending,
    push deadline to next day and increment carry_count.
    If carry_count >= 2 => mark priority high and send alert email.
    """
    tz = timezone(settings.TIMEZONE)
    now = datetime.now(tz)

    cursor = tasks_collection.find({
        "status": "pending",
        "deadline": {"$lt": now},
    })

    async for doc in cursor:
        carry_count = doc.get("carry_count", 0) + 1
        new_deadline = doc["deadline"] + timedelta(days=1)

        update_fields = {
            "deadline": new_deadline,
            "carry_count": carry_count,
            "updated_at": now,
        }

        if carry_count >= 2:
            update_fields["priority"] = "high"

        await tasks_collection.update_one(
            {"_id": doc["_id"]},
            {"$set": update_fields}
        )

        # Update calendar event
        google_calendar.update_event(
            event_id=doc.get("google_event_id"),
            title=doc["title"],
            description=doc.get("description"),
            start=new_deadline,
            end=new_deadline + timedelta(hours=1),
        )

        # Send additional alert email if high priority
        if carry_count >= 2:
            subject = f"High Priority Task: {doc['title']}"
            body = (
                f"Task '{doc['title']}' has been pending for {carry_count} days.\n"
                f"New deadline: {new_deadline}"
            )
            send_email(subject, body)


async def send_morning_reminders() -> None:
    """
    Send smart morning reminder for today's pending tasks.
    """
    tasks = await get_pending_tasks_for_today()
    if not tasks:
        return

    titles = [t["title"] for t in tasks]
    subject = f"You have {len(tasks)} tasks pending today"
    body = "Pending tasks for today:\n" + "\n".join(f"- {t}" for t in titles)
    send_email(subject, body)
