from models.scheduler_model import ScheduleRequest, ScheduleResponse
from fastapi import HTTPException, APIRouter
from services import scheduler_service
from config.settings import envars

whatsapp_messges_batch_size = envars.BATCH_SIZE
whatsapp_messges_interval = envars.INTERVAL_MINUTES

router = APIRouter(prefix="/api/scheduler", tags=["Scheduler"])


@router.post("/schedule", response_model=ScheduleResponse, summary="Create a scheduled bulk-send job")
async def create_schedule(request: ScheduleRequest):
    job_id, total_batches = scheduler_service.create_job(request)
    total_contacts = len(request.mobile_numbers)
    return ScheduleResponse(
        job_id=job_id,
        total_batches=total_batches,
        total_contacts=total_contacts,
        batch_size=whatsapp_messges_batch_size,
        interval_minutes=whatsapp_messges_interval,
        status="scheduled",
        message=f"Scheduled {total_contacts} contacts in {total_batches} "
                f"batches of {whatsapp_messges_batch_size}. "
                f"First batch fires immediately, then every {whatsapp_messges_interval} minute(s).",
    )