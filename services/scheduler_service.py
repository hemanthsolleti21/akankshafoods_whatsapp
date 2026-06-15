from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timezone, timedelta
from services.msg91_service import send_whatsapp_message
from services.logs_service import cleanup_old_logs
from models.whatsapp_model import SendMessageRequest
from models.scheduler_model import ScheduleRequest
from config.settings import envars
import uuid


messges_batch_size = envars.BATCH_SIZE
messges_interval = envars.INTERVAL_MINUTES
scheduler = AsyncIOScheduler()


def create_job(request: ScheduleRequest) -> tuple[str, int]:
    job_id = str(uuid.uuid4())
    numbers = request.mobile_numbers
    batch_size = messges_batch_size
    interval = messges_interval
    total_batches = (len(numbers) + batch_size - 1) // batch_size
    now = datetime.now(timezone.utc)

    for i in range(total_batches):
        chunk = numbers[i * batch_size : (i + 1) * batch_size]
        run_time = now + timedelta(minutes=interval * i)
        scheduler.add_job(send_chunk, trigger="date", run_date=run_time,
                          args=[job_id, i, total_batches, chunk, request],
                          id=f"{job_id}_{i}", replace_existing=True, misfire_grace_time=60)
    return job_id, total_batches


async def send_chunk(job_id: str, batch_index: int, total_batches: int, chunk: list[str], request: ScheduleRequest):
    send_req = SendMessageRequest(mobile_numbers=chunk, sender=request.sender,
                                  template_id=request.template_id,message_body=request.message_body,
                                  variables=request.variables)
    try:
        result = await send_whatsapp_message(send_req)
        return result
    except Exception as exc:
        return exc


def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(cleanup_old_logs, trigger="interval", hours=12, id="cleanup_old_logs", replace_existing=True, kwargs={"days": 2})
        scheduler.start()


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)