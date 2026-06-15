from services.msg91_service import (get_sender_numbers, get_templates, send_whatsapp_message, upload_media_to_host, clean_number)
from models.whatsapp_model import (SendMessageRequest, SendMessageResponse, PhoneNumber, Template,)
from fastapi import APIRouter, HTTPException, UploadFile, File, Request
import csv
import io


router = APIRouter(prefix="/api/whatsapp", tags=["WhatsApp"])


# Sender Numbers
@router.get("/numbers", response_model=list[PhoneNumber], summary="Get available sender numbers")
async def get_numbers():
    numbers = get_sender_numbers()
    if not numbers:
        raise HTTPException(status_code=404, detail="No sender numbers configured.")
    return numbers
     

# Templates
@router.get("/templates", response_model=list[Template], summary="Get WhatsApp templates")
async def get_templates_api():
    templates = await get_templates()
    return templates


@router.get("/templates/{template_id}", response_model=Template, summary="Get a single template")
async def get_template(template_id: str):
    template = await get_templates(template_id)
    if not template:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found.")
    return template


@router.post("/send", response_model=SendMessageResponse, summary="Send WhatsApp message")
async def send_message(request: SendMessageRequest):
    if not request.mobile_numbers:
        raise HTTPException(status_code=400, detail="At least one mobile number is required.")
    if not request.template_id and not request.message_body:
        raise HTTPException(status_code=400, detail="Either template ID or message body is required.")
    if not request.sender:
        raise HTTPException(status_code=400, detail="Sender number is required.")

    result = await send_whatsapp_message(request)
    if not result.success:
        raise HTTPException(status_code=400, detail={  "message": result.message,
            "msg91_response": result.data,
        })
    return result


@router.post("/upload-media", summary="Upload media file and get public URL")
async def upload_media(request: Request, file: UploadFile = File(...)):
    return await upload_media_to_host(file.filename, await file.read(), file.content_type, str(request.base_url))


@router.post("/upload-csv", summary="Parse mobile numbers from CSV file")
async def parse_numbers(file: UploadFile = File(...)):
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    content_bytes = await file.read()
    try:
        content = content_bytes.decode('utf-8')
    except UnicodeDecodeError:
        try:
            content = content_bytes.decode('latin-1')
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to decode file: {e}")

    f = io.StringIO(content)
    reader = csv.reader(f)
    rows = list(reader)
    if not rows:
        return {"success": True, "numbers": [], "count": 0}

    headers = rows[0]
    phone_col_index = -1
    possible_headers = {'phone', 'mobile', 'number', 'to', 'contact', 'mobile_number', 'mobile_numbers', 'phonenumber'}

    for i, h in enumerate(headers):
        cleaned_h = ''.join(c for c in h.lower() if c.isalnum() or c == '_')
        if cleaned_h in possible_headers:
            phone_col_index = i
            break

    numbers = []
    if phone_col_index != -1 and len(rows) > 1:
        for row in rows[1:]:
            if phone_col_index < len(row):
                val = row[phone_col_index]
                cleaned = clean_number(val)
                if cleaned:
                    numbers.append(cleaned)
    else:
        for row in rows:
            for cell in row:
                cleaned = clean_number(cell)
                if cleaned:
                    numbers.append(cleaned)

    unique_numbers = numbers
    return {"success": True, "numbers": unique_numbers, "count": len(unique_numbers)}