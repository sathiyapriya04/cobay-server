from app.services.summary_service import generate_and_send_weekly_summary


async def run_weekly_summary():
    await generate_and_send_weekly_summary()
