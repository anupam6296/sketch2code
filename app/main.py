import os
import uuid
import logging
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Request, File, UploadFile, Form, HTTPException, Body
from fastapi.responses import HTMLResponse, FileResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.config import settings
from app import image_utils
from app import ollama_client
from app import codegen
from app import database

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("sketch2code")

app = FastAPI(title="Sketch2Code - Local VLM UI Code Generator", version="1.0.0")

# Setup directories
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
STORAGE_DIR = BASE_DIR / settings.STORAGE_DIR

STATIC_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)

# Mount static and storage endpoints
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/storage", StaticFiles(directory=str(STORAGE_DIR)), name="storage")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


class RefinementRequest(BaseModel):
    session_id: str
    instruction: str
    model: Optional[str] = None


@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    """Render main application workspace."""
    return templates.TemplateResponse("index.html", {
        "request": request,
        "default_vlm_model": settings.OLLAMA_VLM_MODEL,
        "default_codegen_model": settings.OLLAMA_CODEGEN_MODEL
    })


@app.get("/api/status")
async def get_status():
    """Return backend, database, and Ollama connection status."""
    ollama_info = await ollama_client.check_ollama_status()
    return {
        "app": "Sketch2Code",
        "version": "1.0.0",
        "ollama": ollama_info,
        "config": {
            "vlm_model": settings.OLLAMA_VLM_MODEL,
            "codegen_model": settings.OLLAMA_CODEGEN_MODEL,
            "num_ctx": settings.OLLAMA_NUM_CTX,
            "max_image_dim": settings.MAX_IMAGE_DIM
        }
    }


@app.post("/api/generate")
async def generate_code_endpoint(
    file: Optional[UploadFile] = File(None),
    image_data: Optional[str] = Form(None),
    framework: str = Form("html_css"),
    vlm_model: Optional[str] = Form(None),
    codegen_model: Optional[str] = Form(None),
    enhance_contrast: bool = Form(True),
    sharpen: bool = Form(True)
):
    """
    Core pipeline:
    1. Receive image file or canvas Base64 data.
    2. Preprocess image (resize, RGB, contrast, sharpen).
    3. Save processed image to disk.
    4. Call Ollama VLM to extract structured UI JSON.
    5. Parse & repair JSON output.
    6. Call Ollama codegen model to convert JSON to HTML/CSS or Tailwind code.
    7. Clean HTML & save session to SQLite DB.
    """
    try:
        # Read image input
        if file and file.filename:
            contents = await file.read()
        elif image_data:
            contents = image_data
        else:
            raise HTTPException(status_code=400, detail="No image file or canvas data provided.")

        # 1. Preprocess image
        pil_img, img_b64, jpeg_bytes = image_utils.process_sketch_image(
            contents,
            max_dim=settings.MAX_IMAGE_DIM,
            enhance_contrast=enhance_contrast,
            sharpen=sharpen
        )

        # 2. Save processed image to storage
        filename = f"sketch_{uuid.uuid4().hex[:10]}.jpg"
        file_path = STORAGE_DIR / "sketches" / filename
        with open(file_path, "wb") as f:
            f.write(jpeg_bytes)
        sketch_url = f"/storage/sketches/{filename}"

        # 3. Check Ollama server availability
        selected_vlm = vlm_model or settings.OLLAMA_VLM_MODEL
        selected_codegen = codegen_model or settings.OLLAMA_CODEGEN_MODEL

        ollama_status = await ollama_client.check_ollama_status()
        
        raw_json_str = ""
        structured_json = {}
        was_repaired = False

        if ollama_status["status"] == "online":
            try:
                # Stage 1: VLM Vision Extraction
                raw_json_str = await ollama_client.extract_sketch_structure(
                    image_base64=img_b64,
                    model=selected_vlm
                )
                structured_json, was_repaired = codegen.repair_and_parse_json(raw_json_str)

                # Stage 2: Code Generation
                raw_code = await ollama_client.generate_code_from_json(
                    structured_json=raw_json_str,
                    framework=framework,
                    model=selected_codegen
                )
                generated_html = codegen.clean_and_format_html(raw_code)

            except Exception as e:
                logger.error(f"Ollama inference error: {e}. Falling back to template generation.")
                structured_json, was_repaired = codegen.repair_and_parse_json("Fallback layout")
                generated_html = codegen.generate_fallback_html(structured_json, framework=framework)
        else:
            logger.warning("Ollama offline. Utilizing fallback template generator.")
            structured_json = {
                "page_title": "Offline Demo UI Sketch",
                "theme_suggestion": "dark",
                "layout_type": "landing_page",
                "components": [
                    {"type": "navbar", "label": "Sketch2Code Local", "style_hints": "dark theme flex row"},
                    {"type": "hero", "label": "Hand-Drawn UI to Live Code", "style_hints": "centered hero block"},
                    {"type": "form", "label": "Newsletter Signup", "style_hints": "card form"},
                    {"type": "footer", "label": "Powered by Ollama VLM", "style_hints": "simple footer"}
                ]
            }
            generated_html = codegen.generate_fallback_html(structured_json, framework=framework)

        # 4. Save Session in SQLite Database
        session_id = database.create_session(
            sketch_filename=filename,
            framework=framework,
            vlm_model=selected_vlm,
            codegen_model=selected_codegen,
            structured_json=str(structured_json),
            generated_code=generated_html
        )

        return JSONResponse({
            "success": True,
            "session_id": session_id,
            "sketch_url": sketch_url,
            "structured_json": structured_json,
            "json_repaired": was_repaired,
            "generated_html": generated_html,
            "framework": framework,
            "vlm_model": selected_vlm,
            "codegen_model": selected_codegen
        })

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.exception("Failed to process sketch generation request")
        return JSONResponse(status_code=500, content={"success": False, "detail": str(e)})


@app.post("/api/refine")
async def refine_code_endpoint(payload: RefinementRequest):
    """Iterative chat refinement endpoint."""
    session = database.get_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    current_code = session.get("generated_code", "")
    selected_model = payload.model or session.get("codegen_model") or settings.OLLAMA_CODEGEN_MODEL

    ollama_status = await ollama_client.check_ollama_status()
    if ollama_status["status"] == "online":
        try:
            raw_refined = await ollama_client.refine_code(
                current_html=current_code,
                instruction=payload.instruction,
                model=selected_model
            )
            updated_html = codegen.clean_and_format_html(raw_refined)
        except Exception as e:
            logger.error(f"Refinement Ollama call failed: {e}")
            raise HTTPException(status_code=500, detail=f"Refinement error: {e}")
    else:
        # Simple simulated modification for offline testing
        updated_html = current_code + f"\n<!-- Refinement: {payload.instruction} -->"

    database.update_session_refinement(payload.session_id, updated_html, payload.instruction)

    return {"success": True, "session_id": payload.session_id, "updated_html": updated_html}


@app.get("/api/history")
async def get_history():
    """List recent sessions."""
    sessions = database.list_recent_sessions(limit=30)
    return {"sessions": sessions}


@app.get("/api/session/{session_id}")
async def get_session_detail(session_id: str):
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    session["sketch_url"] = f"/storage/sketches/{session['sketch_filename']}"
    return session


@app.get("/api/export/{session_id}")
async def export_html(session_id: str):
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    html_content = session.get("generated_code", "")
    return Response(
        content=html_content,
        media_type="text/html",
        headers={"Content-Disposition": f"attachment; filename=sketch2code_{session_id[:8]}.html"}
    )
