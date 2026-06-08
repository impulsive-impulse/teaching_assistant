from pathlib import Path

from app.models import BookStatus, JobState
from app.services.chunker import build_hierarchical_chunks
from app.services.pdf_parser import ScannedPdfError, parse_pdf
from app.services.storage import Storage


def index_book(storage: Storage, job_id: str, book_id: str, pdf_path: Path) -> None:
    """Parse and index one uploaded book.

    This function runs as a FastAPI background task. Each state update is visible
    through `/api/jobs/{job_id}`, which is how the frontend progress UI stays in
    sync with backend work.
    """
    try:
        storage.update_job(job_id, JobState.parsing, "Parsing PDF", 0.1)
        pages = parse_pdf(pdf_path)
        storage.replace_pages(book_id, pages)

        storage.update_job(job_id, JobState.chunking, "Building hierarchical chunks", 0.35)
        chunks = build_hierarchical_chunks(book_id, pages)
        storage.replace_chunks(book_id, chunks)

        storage.update_job(job_id, JobState.embedding, "Preparing local embeddings", 0.65)
        # Embeddings are computed lazily by the bootstrap retriever in this scaffold.

        storage.update_job(job_id, JobState.indexing, "Writing local index metadata", 0.85)
        storage.update_book_status(book_id, BookStatus.ready, page_count=len(pages), chunk_count=len(chunks))
        storage.update_job(job_id, JobState.ready, "Ready", 1.0)
    except ScannedPdfError as exc:
        storage.update_book_status(book_id, BookStatus.failed)
        storage.update_job(job_id, JobState.failed, "OCR required", 1.0, str(exc))
    except Exception as exc:
        storage.update_book_status(book_id, BookStatus.failed)
        storage.update_job(job_id, JobState.failed, "Indexing failed", 1.0, repr(exc))
