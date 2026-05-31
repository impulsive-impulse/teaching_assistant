import json
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.core.config import Settings, get_settings
from app.models import BookSummary, JobSummary, QuestionRequest
from app.services.indexer import index_book
from app.services.rag import answer_question
from app.services.storage import Storage


app = FastAPI(title="Teaching Assistant API")


def get_storage(settings: Settings = Depends(get_settings)) -> Storage:
    return Storage(settings.app_data_dir)


settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "ok": True,
        "app": settings.app_name,
        "online_model": settings.openai_model,
        "openai_configured": bool(settings.openai_api_key),
    }


@app.post("/api/books")
async def upload_book(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    storage: Storage = Depends(get_storage),
) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Upload a PDF file.")

    book_id = uuid4().hex
    job_id = uuid4().hex
    safe_name = Path(file.filename).name
    pdf_path = storage.pdf_dir / f"{book_id}.pdf"

    with pdf_path.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    storage.create_book(book_id, title=Path(safe_name).stem, filename=safe_name, pdf_path=pdf_path)
    storage.create_job(job_id, book_id)
    background_tasks.add_task(index_book, storage, job_id, book_id, pdf_path)
    return {"book_id": book_id, "index_job_id": job_id}


@app.get("/api/books", response_model=list[BookSummary])
def list_books(storage: Storage = Depends(get_storage)) -> list[BookSummary]:
    return [BookSummary(**dict(row)) for row in storage.list_books()]


@app.get("/api/books/{book_id}", response_model=BookSummary)
def get_book(book_id: str, storage: Storage = Depends(get_storage)) -> BookSummary:
    row = storage.get_book(book_id)
    if not row:
        raise HTTPException(status_code=404, detail="Book not found.")
    return BookSummary(**dict(row))


@app.get("/api/jobs/{job_id}", response_model=JobSummary)
def get_job(job_id: str, storage: Storage = Depends(get_storage)) -> JobSummary:
    row = storage.get_job(job_id)
    if not row:
        raise HTTPException(status_code=404, detail="Job not found.")
    return JobSummary(**dict(row))


@app.post("/api/books/{book_id}/questions")
async def ask_question(
    book_id: str,
    request: QuestionRequest,
    settings: Settings = Depends(get_settings),
    storage: Storage = Depends(get_storage),
):
    book = storage.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
    if book["status"] != "ready":
        raise HTTPException(status_code=409, detail="Book is not ready yet.")
    return await answer_question(storage, settings, book_id, request.question)


@app.get("/api/books/{book_id}/questions/stream")
async def stream_question(
    book_id: str,
    question: str,
    settings: Settings = Depends(get_settings),
    storage: Storage = Depends(get_storage),
):
    book = storage.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
    if book["status"] != "ready":
        raise HTTPException(status_code=409, detail="Book is not ready yet.")

    async def events():
        response = await answer_question(storage, settings, book_id, question)
        for word in response.answer.split(" "):
            yield f"event: answer_delta\ndata: {json.dumps({'text': word + ' '})}\n\n"
        yield f"event: final\ndata: {response.model_dump_json()}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")

