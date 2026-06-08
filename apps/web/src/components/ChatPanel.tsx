import { Button, Card, Field, Input, Spinner, Text, Title3 } from "@fluentui/react-components";
import { SendRegular } from "@fluentui/react-icons";
import { BookSummary, Citation } from "../api";
import { ChatTurn } from "../types";

type ChatPanelProps = {
  activeBook: BookSummary | undefined;
  busy: boolean;
  error: string;
  turns: ChatTurn[];
  question: string;
  onQuestionChange: (value: string) => void;
  onAsk: () => void;
  onSelectCitation: (citation: Citation) => void;
};

/**
 * Center workbench pane.
 *
 * This component renders the active book summary, chat transcript, and composer.
 * It deliberately does not know how questions are answered; it only calls `onAsk`.
 */
export function ChatPanel({
  activeBook,
  busy,
  error,
  turns,
  question,
  onQuestionChange,
  onAsk,
  onSelectCitation,
}: ChatPanelProps) {
  const canAsk = Boolean(activeBook && activeBook.status === "ready" && question.trim() && !busy);

  return (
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
                    <Button key={citation.id} size="small" onClick={() => onSelectCitation(citation)}>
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
              onChange={(_, data) => onQuestionChange(data.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  onAsk();
                }
              }}
              disabled={!activeBook || activeBook.status !== "ready"}
            />
            <Button icon={<SendRegular />} appearance="primary" onClick={onAsk} disabled={!canAsk}>
              Ask
            </Button>
          </div>
        </Field>
      </footer>
      {error && <Text className="errorText">{error}</Text>}
    </main>
  );
}

