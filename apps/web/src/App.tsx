import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Badge,
  Button,
  Card,
  Field,
  Input,
  ProgressBar,
  Spinner,
  Text,
  Textarea,
  Title3,
  Toolbar,
  ToolbarButton,
} from "@fluentui/react-components";
import { ArrowUploadRegular, BookOpenRegular, SendRegular } from "@fluentui/react-icons";
import { askQuestion, BookSummary, Citation, getJob, JobSummary, listBooks, QuestionResponse, uploadBook } from "./api";

type ChatTurn = {
  question: string;
  response?: QuestionResponse;
  error?: string;
};

export function App() {
  const [books, setBooks] = useState<BookSummary[]>([]);
  const [activeBookId, setActiveBookId] = useState<string>("");
  const [job, setJob] = useState<JobSummary | null>(null);
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const activeBook = useMemo(() => books.find((book) => book.id === activeBookId), [books, activeBookId]);

  const refreshBooks = useCallback(async () => {
    const next = await listBooks();
    setBooks(next);
    setActiveBookId((current) => current || next[0]?.id || "");
  }, []);

  useEffect(() => {
    void refreshBooks();
  }, [refreshBooks]);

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

  async function onUpload(file: File | undefined) {
    if (!file) return;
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

  async function onAsk() {
    if (!activeBookId || !question.trim()) return;
    const asked = question.trim();
    setQuestion("");
    setBusy(true);
    setTurns((existing) => [...existing, { question: asked }]);
    try {
      const response = await askQuestion(activeBookId, asked);
      setTurns((existing) => {
        const next = [...existing];
        next[next.length - 1] = { question: asked, response };
        return next;
      });
      setSelectedCitation(response.citations[0] ?? null);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Question failed.";
      setTurns((existing) => {
        const next = [...existing];
        next[next.length - 1] = { question: asked, error: message };
        return next;
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="appShell">
      <aside className="leftPane">
        <Toolbar className="topToolbar">
          <ToolbarButton icon={<BookOpenRegular />} appearance="subtle">
            Books
          </ToolbarButton>
        </Toolbar>
        <label className="uploadTarget">
          <ArrowUploadRegular />
          <span>Upload PDF</span>
          <input type="file" accept="application/pdf" onChange={(event) => void onUpload(event.target.files?.[0])} />
        </label>
        {job && job.state !== "ready" && (
          <Card className="jobCard">
            <Text weight="semibold">{job.message}</Text>
            <ProgressBar value={job.progress} />
            {job.error && <Text className="errorText">{job.error}</Text>}
          </Card>
        )}
        <div className="bookList">
          {books.map((book) => (
            <button
              className={book.id === activeBookId ? "bookItem active" : "bookItem"}
              key={book.id}
              onClick={() => setActiveBookId(book.id)}
            >
              <span>{book.title}</span>
              <Badge appearance={book.status === "ready" ? "filled" : "outline"}>{book.status}</Badge>
            </button>
          ))}
        </div>
      </aside>

      <main className="chatPane">
        <header className="chatHeader">
          <div>
            <Title3>{activeBook?.title ?? "Teaching Assistant"}</Title3>
            <Text>{activeBook ? `${activeBook.page_count} pages, ${activeBook.chunk_count} chunks` : "Upload a PDF to begin."}</Text>
          </div>
          {busy && <Spinner size="tiny" />}
        </header>

        <section className="chatTurns">
          {turns.map((turn, index) => (
            <Card key={`${turn.question}-${index}`} className="turnCard">
              <Text weight="semibold">Q: {turn.question}</Text>
              {turn.response && (
                <>
                  <Text>{turn.response.answer}</Text>
                  <div className="citationRow">
                    {turn.response.citations.map((citation) => (
                      <Button key={citation.id} size="small" onClick={() => setSelectedCitation(citation)}>
                        p. {citation.page_start}
                      </Button>
                    ))}
                  </div>
                </>
              )}
              {turn.error && <Text className="errorText">{turn.error}</Text>}
            </Card>
          ))}
        </section>

        <footer className="composer">
          <Field label="Ask a question grounded in the active book">
            <div className="composerRow">
              <Input
                value={question}
                onChange={(_, data) => setQuestion(data.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") void onAsk();
                }}
                disabled={!activeBook || activeBook.status !== "ready"}
              />
              <Button icon={<SendRegular />} appearance="primary" onClick={() => void onAsk()} disabled={!question.trim() || busy}>
                Ask
              </Button>
            </div>
          </Field>
        </footer>
        {error && <Text className="errorText">{error}</Text>}
      </main>

      <aside className="rightPane">
        <Title3>Source</Title3>
        {selectedCitation ? (
          <Card>
            <Text weight="semibold">Page {selectedCitation.page_start}</Text>
            <Text size={200}>Score {selectedCitation.score.toFixed(3)}</Text>
            <Textarea value={selectedCitation.snippet} readOnly resize="vertical" />
          </Card>
        ) : (
          <Text>Select a citation to inspect the grounded snippet.</Text>
        )}
        <Title3>Debug</Title3>
        {turns.at(-1)?.response ? (
          <Card>
            <Text>Provider: {turns.at(-1)?.response?.trace.provider}</Text>
            <Text>Model: {turns.at(-1)?.response?.trace.model}</Text>
            <pre>{JSON.stringify(turns.at(-1)?.response?.trace.timings_ms, null, 2)}</pre>
          </Card>
        ) : (
          <Text>Retrieval trace appears after the first answer.</Text>
        )}
      </aside>
    </div>
  );
}
