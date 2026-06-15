from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ScheduleRequest(BaseModel):
    mobile_numbers: list[str]
    sender: str
    template_id: Optional[str] = None
    message_body: Optional[str] = None
    variables: Optional[dict[str, str]] = None


class ScheduleResponse(BaseModel):
    job_id: str
    total_batches: int
    total_contacts: int
    batch_size: int
    interval_minutes: int
    status: str
    message: str