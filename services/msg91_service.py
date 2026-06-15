from models.whatsapp_model import PhoneNumber, Template, SendMessageRequest, SendMessageResponse
from config.settings import envars
from services import logs_service
from datetime import date
import json
import httpx
import re
import os

auth_key = envars.MSG91_AUTH_KEY
msg91_whatsapp_url = envars.MSG91_WHATSAPP_URL
msg91_sender_number = envars.MSG91_SENDER_NUMBER
msg91_sender_numbers = envars.MSG91_SENDER_NUMBER
default_header = {"authkey": auth_key, "Content-Type": "application/json"}


template_ids = [
    ("MSG91_ORDER_ACCEPTED_TEMPLATE_ID", "Order Accepted"),
    ("MSG91_FOOD_PREPARING_TEMPLATE_ID", "Food Preparing"),
    ("MSG91_OUT_FOR_DELIVERY_TEMPLATE_ID", "Out For Delivery"),
    ("MSG91_DELIVERED_SUCCESSFULLY_TEMPLATE_ID", "Delivered Successfully"),
    ("MSG91_DELAY_MESSAGE_TEMPLATE_ID", "Delay Message"),
    ("MSG91_PAYMENT_SUCCESS_TEMPLATE_ID", "Payment Success"),
    ("MSG91_RESERVATION_CONFIRMATION_TEMPLATE_ID", "Reservation Confirmation"),
    ("MSG91_DRIVER_ARRIVED_TEMPLATE_ID", "Driver Arrived"),
    ("MSG91_BRAND_INTRODUCTION_TEMPLATE_ID", "Brand Introduction"),
    ("MSG91_PROMO_WEDDING_TEMPLATE_ID","Wedding Promo"),
]


def clean_number(val: str) -> str | None:
    cleaned = re.sub(r'[\s\-+]', '', val)
    if re.fullmatch(r'\d{10,12}', cleaned):
        return cleaned
    return None


def decode_msg91_text(text: str) -> str:
    try:
        if text.startswith('"') and text.endswith('"'):
            return json.loads(text)
        return json.loads(f'"{text}"')
    except Exception:
        return text

def get_sender_numbers() -> list[PhoneNumber]:
    return [PhoneNumber(number=p[0], label=p[-1]) for e in (msg91_sender_numbers or "").split(",") if e.strip() for p in [[x.strip() for x in e.split(":", 1)]]]


def validate_mobile_numbers(numbers: list[str]) -> tuple[list[str], list[str]]:
    valid, invalid = [], []
    for raw in numbers:
        cleaned = raw.strip().replace(" ", "").replace("-", "").replace("+", "")
        if cleaned.startswith("91") and len(cleaned) == 12:
            digits = cleaned
        elif len(cleaned) == 10:
            digits = "91" + cleaned
        else:
            invalid.append(raw.strip())
            continue

        if re.fullmatch(r"91[6-9]\d{9}", digits):
            valid.append('+' + digits)
        else:
            invalid.append(raw.strip())

    return valid, invalid


async def get_templates(template_id: str = None) -> list[Template] | Template | None:
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(f"https://control.msg91.com/api/v5/whatsapp/get-template-client/{msg91_sender_number}", headers={"authkey": auth_key})
            if r.status_code != 200 or r.json().get("hasError"): return [] if not template_id else None
            allowed = {getattr(envars, k, None) for k, _ in template_ids} - {None}
            t_list = [
                Template(
                    id=l.get("name"),
                    name=l.get("name").replace("_", " ").title(),
                    body=decode_msg91_text(next((b.get("text", "") for b in l.get("code", []) if b.get("type") == "BODY"), "")),
                    namespace=t.get("namespace"),
                    variables=l.get("variables", []),
                    variable_type=l.get("variable_type", {}),
                    code=l.get("code", []),
                )
                for t in r.json().get("data", []) for l in t.get("languages", []) if l.get("status", "").lower() in ("approved", "enabled") and (not allowed or l.get("name") in allowed)
            ]

            return next((t for t in t_list if t.id == template_id), None) if template_id else t_list
    except Exception: return [] if not template_id else None


async def send_whatsapp_message(request: SendMessageRequest) -> SendMessageResponse:
    valid_numbers, invalid_numbers = validate_mobile_numbers(request.mobile_numbers)

    if invalid_numbers:
        pass
    if not valid_numbers:
        return SendMessageResponse(success=False,message="No valid mobile numbers provided.",failed_numbers=invalid_numbers,)

    payload = {"integrated_number": request.sender or msg91_sender_number,"content_type": "template" if request.template_id else "text",}
    if request.template_id:
        template = await get_templates(request.template_id)
        if not template:
            return SendMessageResponse(success=False,message=f"Template '{request.template_id}' not found",
                                       failed_numbers=invalid_numbers)

        components: dict = {}
        var_type_map = template.variable_type or {}
        for var in (template.variables or []):
            raw_val = (request.variables or {}).get(var, "")
            var_meta = var_type_map.get(var, {})
            var_type = (var_meta.get("type") or "text").lower()
            if var_type == "image":
                components[var] = {"type": "image", "value": str(raw_val)}

        payload["payload"] = {
            "messaging_product": "whatsapp",
            "type": "template",
            "template": {
                "name": request.template_id,
                "language": {"code": "en", "policy": "deterministic"},
                **(({"namespace": template.namespace}) if template.namespace else {}),
                "to_and_components": [{"to": valid_numbers, "components": components}]}
            }
    else:
        payload["payload"] = {"messaging_product": "whatsapp", "to": valid_numbers, "type": "text", "text": {"body": request.message_body}}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(msg91_whatsapp_url,json=payload,headers=default_header)

        result = resp.json()
        if resp.status_code == 200 and (result.get("status") == "success" or not result.get("hasError", False)):
            request_id = ""
            if isinstance(result, dict):
                request_id = result.get("requestId") or result.get("request_id")
                if not request_id:
                    data = result.get("data")
                    if isinstance(data, dict):
                        request_id = data.get("requestId") or data.get("request_id")
                    elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                        request_id = data[0].get("requestId") or data[0].get("request_id")
            request_id = str(request_id) if request_id else ""

            for num in valid_numbers:
                logs_service.add_message_log(sender=request.sender or msg91_sender_number, recipient=num,template=request.template_id or "",
                                             status="Submitted",request_id=request_id)

            return SendMessageResponse(success=True, message=f"Message sent successfully to {len(valid_numbers)} recipients.", data=result, failed_numbers=invalid_numbers or None)

        err_detail = result.get("message") or result.get("error") or result.get("errors") or result.get("data") or f"MSG91 returned status {resp.status_code}"
        for num in valid_numbers:
            logs_service.add_message_log(sender=request.sender or msg91_sender_number, recipient=num, template=request.template_id or "", status="Failed")
        return SendMessageResponse(success=False, message=str(err_detail), data=result, failed_numbers=invalid_numbers or None)

    except httpx.TimeoutException:
        for num in valid_numbers:
            logs_service.add_message_log(sender=request.sender or msg91_sender_number, recipient=num, template=request.template_id or "", status="Failed")
        return SendMessageResponse(success=False, message="MSG91 request timed out.", failed_numbers=invalid_numbers)

    except Exception as exc:
        for num in valid_numbers:
            logs_service.add_message_log(sender=request.sender or msg91_sender_number, recipient=num, template=request.template_id or "", status="Failed")
        return SendMessageResponse(success=False, message=str(exc), failed_numbers=invalid_numbers)


async def upload_media_to_host(filename: str, file_content: bytes, content_type: str, base_url: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post("https://catbox.moe/user/api.php", data={"reqtype": "fileupload"}, files={"fileToUpload": (filename, file_content, content_type)})
            if r.status_code == 200 and r.text.strip().startswith("https://"): return {"url": r.text.strip(), "filename": filename}
    except Exception: pass
    d = os.path.join(os.path.dirname(__file__), "..", "uploads")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, filename), "wb") as f: f.write(file_content)
    return {"url": f"{base_url.rstrip('/')}/uploads/{filename}", "filename": filename}