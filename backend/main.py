import logging
import sys
import tempfile
import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import time

from app.api import router
from services.model_service import model_service

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(os.path.join(tempfile.gettempdir(), 'nids_api.log'), mode='a', encoding='utf-8'),
    ]
)
logger = logging.getLogger(__name__)

# ── FastAPI App ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Network Intrusion Detection System API",
    description="Real-time network attack classification, anomaly detection, and explainability.",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# ── Startup & Middleware ──────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    logger.info("="*60)
    logger.info("Starting NIDS FastAPI service (AI Engine v2.0)...")
    model_service.load_models()

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down NIDS service ...")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    ms = (time.time() - start) * 1000
    if request.url.path not in ["/health", "/stats"]:
        logger.info(f"{request.method} {request.url.path} → {response.status_code} ({ms:.1f} ms)")
    return response

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
