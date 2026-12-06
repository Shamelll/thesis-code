import base64
import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import aiAnalysis
import textExtractor
from preprompt import (
    BEHORIGHETSKRAV_PROMPT,
    EXAMINATION_PROMPT,
    LARANDEMAL_PROMPT,
    SPELLING_PROMPT,
    TAXONOMIN_PROMPT,
)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

# Default token budget per check. The Bloom check writes one or two lines per
# learning goal plus the level estimate, so it gets more room.
DEFAULT_TOKENS = 256
VERB_CHECK_TOKENS = 768

MISSING_SECTION = "Sektionen saknas."

# Frontend origins allowed to call the API (the local dev server by default)
ALLOWED_ORIGINS = os.getenv(
    "PLANPAL_ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
).split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the language model once at startup
    aiAnalysis.load_model()
    yield


app = FastAPI(title="PlanPal", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "Backend running", "model": aiAnalysis.MODEL_NAME}


@app.post("/upload")
async def upload(course: UploadFile = File(...)):
    """Extracts the text from an uploaded PDF and returns it with the PDF as base64."""
    filename = course.filename or ""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext != "pdf":
        raise HTTPException(status_code=400, detail="Endast PDF-filer stöds.")

    file_bytes = await course.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Filen är tom.")
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Filen är för stor (max 10 MB).")

    try:
        text = textExtractor.extract_text_from_pdf(file_bytes)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Kunde inte läsa PDF-filen: {e}")

    if not text:
        raise HTTPException(
            status_code=422,
            detail="Ingen text kunde extraheras. Är PDF-filen inskannad?",
        )

    # base64 so the frontend can show the uploaded PDF without storing it on the server
    pdf_base64 = base64.b64encode(file_bytes).decode("utf-8")

    return {
        "ok": True,
        "filename": filename,
        "raw_text": text,
        "analysis": textExtractor.basic_analysis(text),
        "pdf_base64": pdf_base64,
    }


class AnalyzeRequest(BaseModel):
    text: str = Field(..., max_length=200_000)


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    """Runs every check and returns one result per check, in display order."""
    sections = textExtractor.split_into_sections(req.text, textExtractor.headings)
    found_sections = [h for h in textExtractor.headings if sections.get(h)]

    def get_section(name: str) -> str:
        return re.sub(r"\s+", " ", sections.get(name) or "").strip()

    results = {}

    def check(key: str, section_name: str, prompt: str, max_new_tokens: int = DEFAULT_TOKENS) -> None:
        text = get_section(section_name)
        if not text:
            # Missing section: report it without calling the model
            results[key] = MISSING_SECTION
            return
        results[key] = aiAnalysis.run_prompt(prompt, f"Text: {text}", max_new_tokens)

    for section_name in ["Lärandemål", "Innehåll", "Examination"]:
        check(f"stavning_{section_name}", section_name, SPELLING_PROMPT)

    check("formalia_Lärandemål", "Lärandemål", LARANDEMAL_PROMPT)
    check("verb_Lärandemål", "Lärandemål", TAXONOMIN_PROMPT, VERB_CHECK_TOKENS)
    check("formalia_Examination", "Examination", EXAMINATION_PROMPT)
    check("formalia_Behörighetskrav", "Behörighetskrav", BEHORIGHETSKRAV_PROMPT)

    # Rule-based, no AI
    results["formalia_Litteraturlista"] = aiAnalysis.check_missing_litteraturlista(found_sections)

    return {"ok": True, "model": aiAnalysis.MODEL_NAME, "results": results}
