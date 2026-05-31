const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

// Frontend mirror of the backend `BookSummary` response model.
export type BookSummary = {
  id: string;
  title: string;
  filename: string;
  status: "indexing" | "ready" | "failed";
  page_count: number;
  chunk_count: number;
  created_at: string;
};

// Frontend mirror of the backend `JobSummary` response model.
export type JobSummary = {
  id: string;
  book_id: string;
  state: "queued" | "parsing" | "chunking" | "embedding" | "indexing" | "ready" | "failed";
  message: string;
  progress: number;
  error: string;
  updated_at: string;
};

// A citation points back to the exact retrieved chunk/snippet shown in the source pane.
export type Citation = {
  id: string;
  chunk_id: string;
  page_start: number;
  page_end: number;
  score: number;
  source: string;
  snippet: string;
};

// Full answer payload returned by the blocking question endpoint.
export type QuestionResponse = {
  answer: string;
  citations: Citation[];
  trace: {
    provider: string;
    model: string;
    timings_ms: Record<string, number>;
    retrieved_chunks: Array<{
      chunk_id: string;
      page_start: number;
      page_end: number;
      vector_score: number;
      keyword_score: number;
      combined_score: number;
      text: string;
    }>;
    prompt_preview: string;
    extra: Record<string, unknown>;
  };
};

export async function listBooks(): Promise<BookSummary[]> {
  // The left rail calls this on startup and after indexing jobs complete.
  const res = await fetch(`${API_BASE_URL}/api/books`);
  if (!res.ok) throw new Error("Failed to load books.");
  return res.json();
}

export async function uploadBook(file: File): Promise<{ book_id: string; index_job_id: string }> {
  // Uploads use FormData so the backend receives a normal multipart file.
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE_URL}/api/books`, { method: "POST", body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getJob(jobId: string): Promise<JobSummary> {
  // The UI polls this endpoint while a PDF is being parsed/chunked/indexed.
  const res = await fetch(`${API_BASE_URL}/api/jobs/${jobId}`);
  if (!res.ok) throw new Error("Failed to load indexing job.");
  return res.json();
}

export async function askQuestion(bookId: string, question: string): Promise<QuestionResponse> {
  // Blocking question endpoint used by the scaffold before true SSE streaming is wired in.
  const res = await fetch(`${API_BASE_URL}/api/books/${bookId}/questions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
