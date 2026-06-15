from pydantic import BaseModel
from typing import Optional, Any


class PhoneNumber(BaseModel):
    number: str
    label: str


class Template(BaseModel):
    id: str
    name: str
    body: str
    namespace: Optional[str] = None
    header: Optional[str] = None
    footer: Optional[str] = None
    buttons: Optional[list[str]] = None
    variables: list[str] = []
    variable_type: dict[str, Any] = {}
    code: Optional[list[dict]] = None  


class ReviewRequest(BaseModel):
    mobile_numbers: list[str]
    sender: str
    template_id: Optional[str] = None
    message_body: Optional[str] = None
    variables: Optional[dict[str, str]] = None


class ReviewResponse(BaseModel):
    total_recipients: int
    valid_numbers: list[str]
    invalid_numbers: list[str]
    template: Optional[Template] = None
    message_body: Optional[str] = None
    sender: PhoneNumber
    estimated_cost: Optional[str] = None


class SendMessageRequest(BaseModel):
    mobile_numbers: list[str]
    sender: str
    template_id: Optional[str] = None
    message_body: Optional[str] = None
    variables: Optional[dict[str, str]] = None


class SendMessageResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None
    failed_numbers: Optional[list[str]] = None