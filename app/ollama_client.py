import asyncio
import logging
from typing import Optional, List, Dict, Any
import ollama
from app.config import settings
from app.prompts import (
    VISION_EXTRACT_SYSTEM_PROMPT,
    CODEGEN_SYSTEM_PROMPT_HTML_CSS,
    CODEGEN_SYSTEM_PROMPT_TAILWIND,
    REFINEMENT_SYSTEM_PROMPT
)

logger = logging.getLogger("sketch2code.ollama")

# Global async lock to ensure single-worker queue for Ollama VRAM hardware safety
ollama_lock = asyncio.Lock()

def get_client() -> ollama.AsyncClient:
    return ollama.AsyncClient(host=settings.OLLAMA_HOST)

async def check_ollama_status() -> Dict[str, Any]:
    """Check if Ollama server is running and list available models."""
    try:
        client = get_client()
        response = await client.list()
        models = [m.model for m in response.models] if hasattr(response, 'models') else []
        return {"status": "online", "models": models}
    except Exception as e:
        logger.warning(f"Failed to connect to Ollama server at {settings.OLLAMA_HOST}: {e}")
        return {"status": "offline", "error": str(e), "models": []}

async def extract_sketch_structure(
    image_base64: str,
    model: Optional[str] = None
) -> str:
    """
    Stage 1: Send processed image to Ollama VLM to extract structured UI JSON description.
    Wrapped in single-worker lock for VRAM safety.
    """
    model_name = model or settings.OLLAMA_VLM_MODEL
    async with ollama_lock:
        logger.info(f"Starting VLM vision extraction using model: {model_name}")
        client = get_client()
        
        response = await client.chat(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": VISION_EXTRACT_SYSTEM_PROMPT,
                    "images": [image_base64]
                }
            ],
            options={
                "num_ctx": settings.OLLAMA_NUM_CTX,
                "temperature": 0.2
            },
            keep_alive="5m"
        )
        
        raw_text = response.message.content
        return raw_text

async def generate_code_from_json(
    structured_json: str,
    framework: str = "html_css",
    model: Optional[str] = None
) -> str:
    """
    Stage 2: Send structured JSON description to Ollama codegen model.
    Wrapped in single-worker lock.
    """
    model_name = model or settings.OLLAMA_CODEGEN_MODEL
    system_prompt = CODEGEN_SYSTEM_PROMPT_TAILWIND if framework.lower() == "tailwind" else CODEGEN_SYSTEM_PROMPT_HTML_CSS
    
    async with ollama_lock:
        logger.info(f"Starting code generation using model: {model_name}, framework: {framework}")
        client = get_client()
        
        response = await client.chat(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Structured UI Layout JSON:\n{structured_json}"}
            ],
            options={
                "num_ctx": settings.OLLAMA_NUM_CTX,
                "temperature": 0.3
            },
            keep_alive="5m"
        )
        
        return response.message.content

async def refine_code(
    current_html: str,
    instruction: str,
    model: Optional[str] = None
) -> str:
    """
    Iterative refinement: update existing code based on user prompt.
    Wrapped in single-worker lock.
    """
    model_name = model or settings.OLLAMA_CODEGEN_MODEL
    async with ollama_lock:
        logger.info(f"Refining code using model: {model_name}")
        client = get_client()
        
        response = await client.chat(
            model=model_name,
            messages=[
                {"role": "system", "content": REFINEMENT_SYSTEM_PROMPT},
                {"role": "user", "content": f"Existing HTML Code:\n{current_html}\n\nUser Modification Request:\n{instruction}"}
            ],
            options={
                "num_ctx": settings.OLLAMA_NUM_CTX,
                "temperature": 0.3
            },
            keep_alive="5m"
        )
        
        return response.message.content
