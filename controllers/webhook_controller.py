from fastapi import APIRouter, Request, HTTPException
from services import logs_service
import json
from datetime import datetime
router = APIRouter(prefix="/api/webhook", tags=["Webhook"])


@router.post("/msg91/whatsapp", summary="MSG91 WhatsApp delivery status webhook")
async def msg91_whatsapp_webhook(request: Request):
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    events = payload if isinstance(payload, list) else [payload]
    for event in events:
        request_id   = event.get("requestId") or event.get("request_id") or ""
        recipient    = event.get("customerNumber") or event.get("customer_number") or event.get("to") or event.get("mobile") or ""
        sender       = event.get("integratedNumber") or event.get("from") or event.get("sender") or ""
        status       = event.get("eventName") or event.get("status") or event.get("report") or "unknown"
        template     = event.get("templateName") or event.get("template_name") or ""
        sent_at      = event.get("requestedAt") or event.get("sentAt") or event.get("sent_at") or ""
        delivered_at = event.get("statusUpdatedAt") or event.get("deliveredAt") or event.get("delivered_at") or ""
        raw_price    = event.get("price") or event.get("charges") or event.get("cost") or 0
        try:
            price = float(raw_price) if raw_price else 0
        except (ValueError, TypeError):
            price = 0

        if not delivered_at and status.lower() in ["delivered", "read"]:
            delivered_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updated = logs_service.update_message_status(request_id=request_id, new_status=status, delivered_at=delivered_at, recipient=recipient, price=price)
        if not updated:
            logs_service.add_message_log(sender=sender, recipient=recipient, template=template, status=status, sent_at=sent_at, request_id=request_id, price=price)
    return {"success": True, "processed": len(events)}