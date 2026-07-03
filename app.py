"""
app.py — Silicoscan FastAPI Application
==========================================
Sistem Skrining Paru-Paru Berbasis AI untuk Deteksi Dini Silikosis.

Usage:
    python app.py
    # atau
    uvicorn app:app --host 0.0.0.0 --port 8000
"""

import os
import uuid
import time
import base64
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import config
from ai_engine.pipeline import ScreeningPipeline
from database import db_manager
from admin import router as admin_router

# ==================== APP INIT ====================

app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description=config.APP_DESCRIPTION,
)

# CORS (untuk development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files & templates
STATIC_DIR = Path(__file__).parent / "static"
TEMPLATES_DIR = Path(__file__).parent / "templates"

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/data/gallery", StaticFiles(directory=str(config.GALLERY_DIR)), name="gallery")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Include Admin Router
app.include_router(admin_router)

# ==================== AI PIPELINE ====================

pipeline = ScreeningPipeline(config)

@app.on_event("startup")
async def startup_event():
    """Load semua model AI saat server start dan init DB."""
    await db_manager.init_db()
    pipeline.load_models()
    print(f"\n🚀 {config.APP_NAME} v{config.APP_VERSION} ready!")
    print(f"   Open http://localhost:{config.APP_PORT} in your browser\n")


# ==================== ROUTES ====================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Halaman utama (landing page)."""
    client_ip = request.client.host if request.client else "unknown"
    await db_manager.record_visit(client_ip, "/")
    return templates.TemplateResponse("index.html", {
        "request": request,
        "app_name": config.APP_NAME,
        "app_version": config.APP_VERSION,
        "app_description": config.APP_DESCRIPTION,
    })


@app.get("/screening", response_class=HTMLResponse)
async def screening(request: Request):
    """Halaman skrining AI."""
    client_ip = request.client.host if request.client else "unknown"
    await db_manager.record_visit(client_ip, "/screening")
    return templates.TemplateResponse("screening.html", {
        "request": request,
        "app_name": config.APP_NAME,
        "app_version": config.APP_VERSION,
        "app_description": config.APP_DESCRIPTION,
    })


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...), model_type: str = Form("biasa")):
    """
    Upload & analisis gambar rontgen paru.
    Returns JSON dengan hasil deteksi.
    """
    # Validasi file
    if not file.filename:
        raise HTTPException(400, "Tidak ada file yang di-upload")

    ext = Path(file.filename).suffix.lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Format file tidak didukung: {ext}. Gunakan JPG/PNG.")

    # Baca file
    contents = await file.read()
    if len(contents) > config.MAX_UPLOAD_SIZE:
        raise HTTPException(400, f"File terlalu besar (max {config.MAX_UPLOAD_SIZE // 1024 // 1024}MB)")

    if len(contents) == 0:
        raise HTTPException(400, "File kosong")

    # Analisis
    try:
        result = pipeline.analyze(contents, model_type)
    except Exception as e:
        raise HTTPException(500, f"Error saat analisis: {str(e)}")

    # Simpan ke Database & Gallery
    if result["success"]:
        analysis_id = str(uuid.uuid4())
        
        # Save images to gallery
        raw_filename = f"{analysis_id}_raw.jpg"
        annotated_filename = f"{analysis_id}_annotated.jpg"
        
        # Original Image
        with open(config.GALLERY_DIR / "raw" / raw_filename, "wb") as f:
            f.write(contents)
            
        # Annotated Image
        if result["images"].get("annotated"):
            img_data = base64.b64decode(result["images"]["annotated"])
            with open(config.GALLERY_DIR / "annotated" / annotated_filename, "wb") as f:
                f.write(img_data)
                
            # Also save to results dir for temporary download
            with open(config.RESULTS_DIR / annotated_filename, "wb") as f:
                f.write(img_data)
            result["download_id"] = analysis_id

        # Insert to DB (Fire and forget using create_task or await directly since it's an async endpoint)
        is_normal = result.get("is_normal", True)
        num_detections = result["detection"]["num_detections"] if result.get("detection") else 0
        total_time = result.get("total_time_ms", 0)
        image_size = result.get("image_size", "unknown")
        
        await db_manager.insert_analysis(
            analysis_id, model_type, is_normal, num_detections, 
            total_time, raw_filename, annotated_filename, image_size
        )
        
        if not is_normal and result.get("detection") and result["detection"].get("detections"):
            await db_manager.insert_detections(analysis_id, result["detection"]["detections"])

    return JSONResponse(result)

@app.get("/api/download/{result_id}")
async def download_result(result_id: str):
    """Download gambar hasil annotated."""
    file_path = config.RESULTS_DIR / f"{result_id}_annotated.jpg"
    if not file_path.exists():
        raise HTTPException(404, "File tidak ditemukan")
    return FileResponse(
        str(file_path),
        media_type="image/jpeg",
        filename=f"silicoscan_result_{result_id}.jpg",
    )


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "device": str(config.DEVICE),
        "models_loaded": pipeline._loaded,
    }


# ==================== MAIN ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=config.APP_HOST,
        port=config.APP_PORT,
        reload=False,
    )
