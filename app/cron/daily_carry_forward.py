from app.services.task_service import carry_forward_overdue_tasks


async def run_daily_carry_forward():
    await carry_forward_overdue_tasks()
