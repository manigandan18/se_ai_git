from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from openai import OpenAIError
from pydantic import BaseModel, Field
from pypdf.errors import PyPdfError

from config import DEFAULT_K, DEFAULT_TEMPERATURE, PROJECT_DIR
from rag_pipeline import answer_question, index_pdf, list_documents

UPLOAD_DIR = PROJECT_DIR / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="RAG Document Scrapper")


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    k: int = Field(default=DEFAULT_K, ge=1, le=20)
    temperature: float = Field(default=DEFAULT_TEMPERATURE, ge=0, le=1)
    source: str | None = None  # search only this PDF


@app.get("/health")
def health():
    """Tell the caller that the API is running."""
    return {"status": "ok"}


@app.get("/documents")
def documents():
    """List the PDFs that have been indexed."""
    return {"documents": list_documents()}


@app.post("/upload")
def upload(file: UploadFile):
    """Save a PDF, then index it for searching."""
    filename = Path(file.filename or "").name  # drops any folder path
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    pdf_path = UPLOAD_DIR / filename
    pdf_path.write_bytes(file.file.read())

    try:
        chunks = index_pdf(str(pdf_path))
    except (ValueError, PyPdfError) as error:
        raise HTTPException(status_code=400, detail=f"Could not read this PDF: {error}")
    except OpenAIError as error:
        raise HTTPException(status_code=502, detail=f"OpenAI error: {error}")
    return {"filename": filename, "chunks": chunks}


@app.post("/ask")
def ask(request: AskRequest):
    """Answer a question from the indexed PDFs."""
    try:
        return answer_question(
            request.question, request.k, request.temperature, request.source
        )
    except OpenAIError as error:
        raise HTTPException(status_code=502, detail=f"OpenAI error: {error}")