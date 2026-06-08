import { useMemo, useState } from "react";
import { Citation } from "./api";
import { BookSidebar } from "./components/BookSidebar";
import { ChatPanel } from "./components/ChatPanel";
import { SourceDebugPanel } from "./components/SourceDebugPanel";
import { useBooks } from "./hooks/useBooks";
import { useChat } from "./hooks/useChat";

/**
 * Top-level workbench shell.
 *
 * The app intentionally keeps orchestration here very small: book/indexing state
 * lives in `useBooks`, chat/question state lives in `useChat`, and the visual
 * layout is delegated to focused pane components.
 */
export function App() {
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const { books, activeBookId, activeBook, job, busy: booksBusy, error: bookError, setActiveBookId, uploadPdf } = useBooks();
  const { turns, question, setQuestion, busy: chatBusy, askActiveBook } = useChat(activeBookId, setSelectedCitation);

  const busy = booksBusy || chatBusy;
  const latestResponse = useMemo(() => turns.at(-1)?.response ?? null, [turns]);

  return (
    <div className="appShell">
      <BookSidebar
        books={books}
        activeBookId={activeBookId}
        job={job}
        onSelectBook={setActiveBookId}
        onUpload={uploadPdf}
      />
      <ChatPanel
        activeBook={activeBook}
        busy={busy}
        error={bookError}
        turns={turns}
        question={question}
        onQuestionChange={setQuestion}
        onAsk={askActiveBook}
        onSelectCitation={setSelectedCitation}
      />
      <SourceDebugPanel selectedCitation={selectedCitation} latestResponse={latestResponse} />
    </div>
  );
}
