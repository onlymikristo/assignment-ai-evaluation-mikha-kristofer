"""
Entry point aplikasi FastAPI — IT Helpdesk Assistant (Optimized).
"""

import re
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from app.rag import build_index
from app.router import handle_query

load_dotenv()

MAX_QUERY_LENGTH = 500


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Bangun FAISS index sekali saat aplikasi startup
    build_index()
    yield


app = FastAPI(title="IT Helpdesk Assistant API", lifespan=lifespan)


class AskRequest(BaseModel):
    query: str


class AskResponse(BaseModel):
    status: str
    intent: str
    data: str


def _validate_input(raw_query: str) -> str | None:
    """
    Validasi guardrail input sebelum memanggil router/LLM:
    1. Tidak boleh kosong/whitespace saja.
    2. Maksimal 500 karakter untuk mencegah resource/token abuse.
    3. Harus mengandung minimal 2 karakter alfanumerik (menolak simbol acak).
    4. Menolak spam pengulangan kata ekstrem (misal 'cuti ' * 300).
    """
    if not raw_query or not raw_query.strip():
        return "Pertanyaan tidak boleh kosong. Mohon masukkan pertanyaan Anda."

    cleaned = raw_query.strip()
    if len(cleaned) > MAX_QUERY_LENGTH:
        return (
            f"Pertanyaan terlalu panjang ({len(cleaned)} karakter). "
            f"Mohon ringkas pertanyaan Anda maksimal {MAX_QUERY_LENGTH} karakter."
        )

    alnum_chars = re.findall(r"[A-Za-z0-9]", cleaned)
    if len(alnum_chars) < 2:
        return (
            "Input tidak valid karena tidak mengandung teks pertanyaan yang jelas. "
            "Silakan ajukan pertanyaan seputar layanan IT & HR Helpdesk."
        )

    words = re.findall(r"\w+", cleaned.lower())
    if len(words) >= 10 and (len(set(words)) / len(words)) < 0.25:
        return (
            "Input terdeteksi mengandung pengulangan kata berlebihan. "
            "Mohon tulis pertanyaan Anda secara singkat dan jelas."
        )

    return None


@app.get("/health")
async def health():
    """Endpoint sederhana untuk memastikan service berjalan."""
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest):
    """
    Endpoint utama dengan validasi guardrail input sebelum diteruskan ke router.
    """
    validation_error = _validate_input(request.query)
    if validation_error:
        return AskResponse(
            status="error",
            intent="invalid_input",
            data=validation_error,
        )

    try:
        result = await handle_query(request.query.strip())
        return AskResponse(**result)
    except Exception as exc:
        return AskResponse(
            status="error",
            intent="error",
            data=f"Terjadi kendala saat memproses permintaan Anda: {str(exc)}",
        )
