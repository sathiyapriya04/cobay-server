import asyncio

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pytz import timezone

from app.config import settings

scheduler: AsyncIOScheduler | None = None


def start_scheduler():
    global scheduler
    if scheduler is not None:
        return

    tz = timezone(settings.TIMEZONE)
    scheduler = AsyncIOScheduler(timezone=tz)

    from app.cron.daily_carry_forward import run_daily_carry_forward
    from app.cron.morning_reminder import run_morning_reminder
    from app.cron.weekly_summary import run_weekly_summary

    # Morning reminder – 8:00 AM
    scheduler.add_job(
        lambda: asyncio.create_task(run_morning_reminder()),
        trigger="cron",
        hour=8,
        minute=0,
        id="morning_reminder",
        replace_existing=True,
    )

    # Daily carry-forward – 12:05 AM
    scheduler.add_job(
        lambda: asyncio.create_task(run_daily_carry_forward()),
        trigger="cron",
        hour=0,
        minute=5,
        id="daily_carry_forward",
        replace_existing=True,
    )

    # Weekly summary – Saturday 8:00 AM
    scheduler.add_job(
        lambda: asyncio.create_task(run_weekly_summary()),
        trigger="cron",
        day_of_week="sat",
        hour=8,
        minute=0,
        id="weekly_summary",
        replace_existing=True,
    )

    scheduler.start()
