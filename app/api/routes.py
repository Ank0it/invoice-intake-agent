from fastapi import FastAPI, UploadFile, File, HTTPException
from app.models.schemas import ProcessingResponse
from app.services.orchestrator import Orchestrator
from app.core.text_extractor import extract_text
import tempfile
import os

app = FastAPI(
    title="Vendor Invoice Intake API",
    description="Document routing, extraction, validation, and n8n filing for vendor invoices.",
    version="1.0.0",
)

orchestrator = Orchestrator()

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/process", response_model=ProcessingResponse)
async def process_document(file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename or "file")[1].lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {suffix}. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        text = extract_text(tmp_path, file.content_type or "")
    finally:
        os.unlink(tmp_path)

    if not text or not text.strip():
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from document. The file may be empty, corrupted, or require OCR.",
        )

    result = await orchestrator.process(text)
    return result
