from controllers import WhatsappController, scheduler_controller, logs_controller, webhook_controller
from services.scheduler_service import start_scheduler, stop_scheduler
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from fastapi import FastAPI
import uvicorn
import logging
import os

# Configure root logger for normal operation (INFO level)
logging.basicConfig(level=logging.INFO)
# Suppress verbose scheduler logs
logging.getLogger("apscheduler").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()

app = FastAPI(title="WhatsApp Custom Message Sender API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(WhatsappController.router)
app.include_router(scheduler_controller.router)
app.include_router(logs_controller.router)
app.include_router(webhook_controller.router)


static_dir = os.path.join(os.path.dirname(__file__), "ui")
uploads_dir = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(uploads_dir, exist_ok=True)

#Upload files url
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


#Home Screen
@app.get("/", include_in_schema=False)
async def serve_frontend():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "API is running. Visit /docs for documentation."}


#Logs Screen
@app.get("/logs", include_in_schema=False)
async def serve_logs():
    table_path = os.path.join(static_dir, "table.html")
    if os.path.exists(table_path):
        return FileResponse(table_path)
    return {"message": "Logs UI not found."}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)