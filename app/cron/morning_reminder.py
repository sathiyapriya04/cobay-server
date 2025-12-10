from app.services.task_service import send_morning_reminders


async def run_morning_reminder():
    await send_morning_reminders()
