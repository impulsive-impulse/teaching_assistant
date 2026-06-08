import { useCallback, useEffect, useMemo, useState } from "react";
import { BookSummary, getJob, JobSummary, listBooks, uploadBook } from "../api";

/**
 * Owns book library, active-book selection, upload, and indexing-job polling.
 *
 * This keeps the workbench shell free from API bookkeeping and makes job polling
 * independently testable when we add frontend tests.
 */
export function useBooks() {
  const [books, setBooks] = useState<BookSummary[]>([]);
  const [activeBookId, setActiveBookId] = useState("");
  const [job, setJob] = useState<JobSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const activeBook = useMemo(() => books.find((book) => book.id === activeBookId), [books, activeBookId]);

  /**
   * Refreshes persisted books and chooses a default active book the first time
   * the API returns a non-empty list.
   */
  const refreshBooks = useCallback(async () => {
    const next = await listBooks();
    setBooks(next);
    setActiveBookId((current) => current || next[0]?.id || "");
  }, []);

  useEffect(() => {
    void refreshBooks();
  }, [refreshBooks]);

  /**
   * Polls the current indexing job until it reaches a terminal state. The backend
   * owns the durable job state; the frontend simply mirrors it for progress UI.
   */
  useEffect(() => {
    if (!job || job.state === "ready" || job.state === "failed") {
      return;
    }

    const timer = window.setInterval(async () => {
      const next = await getJob(job.id);
      setJob(next);
      if (next.state === "ready" || next.state === "failed") {
        await refreshBooks();
      }
    }, 1200);

    return () => window.clearInterval(timer);
  }, [job, refreshBooks]);

  /**
   * Uploads a PDF and immediately starts watching the backend indexing job.
   */
  async function uploadPdf(file: File | undefined) {
    if (!file) {
      return;
    }

    setError("");
    setBusy(true);
    try {
      const result = await uploadBook(file);
      setActiveBookId(result.book_id);
      setJob(await getJob(result.index_job_id));
      await refreshBooks();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  return {
    books,
    activeBookId,
    activeBook,
    job,
    busy,
    error,
    setActiveBookId,
    uploadPdf,
    refreshBooks,
  };
}

