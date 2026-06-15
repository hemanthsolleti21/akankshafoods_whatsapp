from config.settings import envars
from services import logs_service
from fastapi import APIRouter
from typing import Optional

router = APIRouter(prefix="/api/logs", tags=["Logs"])

@router.get("/messages", summary="Get per-message WhatsApp logs")
async def get_message_logs(
    page: int = 1,
    page_size: int = 100,
    status: Optional[str] = None,
    template: Optional[str] = None,
    log_type: Optional[str] = None,
):
    resolved_status = status
    if log_type == "failed":
        resolved_status = "failed"
    return logs_service.get_message_logs(page=page, page_size=page_size, status=resolved_status, template=template)