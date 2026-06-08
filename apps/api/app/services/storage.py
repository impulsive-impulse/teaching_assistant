import json
import sqlite3
from pathlib import Path
from typing import Iterable

from app.models import BookStatus, JobState
from app.services.time_utils import utc_now_iso


SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    pdf_path TEXT NOT NULL,
    status TEXT NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL,
    state TEXT NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    progress REAL NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    FOREIGN KEY(book_id) REFERENCES books(id)
);

CREATE TABLE IF NOT EXISTS pages (
    book_id TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    text TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    PRIMARY KEY(book_id, page_number)
);

CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    book_id TEXT NOT NULL,
    parent_id TEXT NOT NULL,
    page_start INTEGER NOT NULL,
    page_end INTEGER NOT NULL,
    text TEXT NOT NULL,
    token_estimate INTEGER NOT NULL,
    metadata_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chunks_book_id ON chunks(book_id);
"""


class Storage:
    """Small SQLite/filesystem gateway for local-private app data.

    The service intentionally avoids global SQLite connections. Each method opens
    a short-lived connection so request handlers and background indexing jobs do
    not accidentally share connection state.
    """

    def __init__(self, data_dir: Path):
        """Prepare the local data directories and database schema."""
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "teaching_assistant.sqlite3"
        self.pdf_dir = self.data_dir / "pdfs"
        self.embedding_dir = self.data_dir / "embeddings"
        self.trace_dir = self.data_dir / "traces"
        self.pdf_dir.mkdir(exist_ok=True)
        self.embedding_dir.mkdir(exist_ok=True)
        self.trace_dir.mkdir(exist_ok=True)
        self._init_db()

    def connect(self) -> sqlite3.Connection:
        """Open a SQLite connection that returns rows addressable by column name."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Create tables/indexes if this is the first app run."""
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def create_book(self, book_id: str, title: str, filename: str, pdf_path: Path) -> None:
        """Insert a newly uploaded book in indexing state."""
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO books (id, title, filename, pdf_path, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (book_id, title, filename, str(pdf_path), BookStatus.indexing.value, utc_now_iso()),
            )

    def list_books(self) -> list[sqlite3.Row]:
        """Return all known books for the left rail."""
        with self.connect() as conn:
            return list(conn.execute("SELECT * FROM books ORDER BY created_at DESC"))

    def get_book(self, book_id: str) -> sqlite3.Row | None:
        """Look up a single book, returning `None` for unknown IDs."""
        with self.connect() as conn:
            return conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()

    def update_book_status(
        self,
        book_id: str,
        status: BookStatus,
        page_count: int | None = None,
        chunk_count: int | None = None,
    ) -> None:
        """Update final/active book status and optional indexing counts."""
        updates = ["status = ?"]
        params: list[object] = [status.value]
        if page_count is not None:
            updates.append("page_count = ?")
            params.append(page_count)
        if chunk_count is not None:
            updates.append("chunk_count = ?")
            params.append(chunk_count)
        params.append(book_id)
        with self.connect() as conn:
            conn.execute(f"UPDATE books SET {', '.join(updates)} WHERE id = ?", params)

    def create_job(self, job_id: str, book_id: str) -> None:
        """Create the progress record that the frontend will poll."""
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (id, book_id, state, message, progress, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (job_id, book_id, JobState.queued.value, "Queued", 0.0, utc_now_iso()),
            )

    def update_job(
        self,
        job_id: str,
        state: JobState,
        message: str = "",
        progress: float = 0.0,
        error: str = "",
    ) -> None:
        """Move an indexing job through its observable state machine."""
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET state = ?, message = ?, progress = ?, error = ?, updated_at = ?
                WHERE id = ?
                """,
                (state.value, message, progress, error, utc_now_iso(), job_id),
            )

    def get_job(self, job_id: str) -> sqlite3.Row | None:
        """Look up an indexing job by ID."""
        with self.connect() as conn:
            return conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()

    def replace_pages(self, book_id: str, pages: Iterable[dict]) -> None:
        """Replace extracted pages for a book after parsing.

        This delete-and-insert approach keeps the scaffold simple and gives us an
        easy re-index path later when parser settings change.
        """
        with self.connect() as conn:
            conn.execute("DELETE FROM pages WHERE book_id = ?", (book_id,))
            conn.executemany(
                """
                INSERT INTO pages (book_id, page_number, text, metadata_json)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        book_id,
                        page["page_number"],
                        page["text"],
                        json.dumps(page.get("metadata", {})),
                    )
                    for page in pages
                ],
            )

    def replace_chunks(self, book_id: str, chunks: Iterable[dict]) -> None:
        """Replace searchable chunks for a book after chunking."""
        with self.connect() as conn:
            conn.execute("DELETE FROM chunks WHERE book_id = ?", (book_id,))
            conn.executemany(
                """
                INSERT INTO chunks
                (id, book_id, parent_id, page_start, page_end, text, token_estimate, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        chunk["id"],
                        book_id,
                        chunk["parent_id"],
                        chunk["page_start"],
                        chunk["page_end"],
                        chunk["text"],
                        chunk["token_estimate"],
                        json.dumps(chunk.get("metadata", {})),
                    )
                    for chunk in chunks
                ],
            )

    def get_chunks(self, book_id: str) -> list[sqlite3.Row]:
        """Load all chunks for retrieval.

        Exact local retrieval is acceptable for the single-book scaffold. A later
        ANN/vector-store implementation can keep this method contract stable.
        """
        with self.connect() as conn:
            return list(conn.execute("SELECT * FROM chunks WHERE book_id = ?", (book_id,)))
