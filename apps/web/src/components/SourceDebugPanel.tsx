import { Card, Text, Textarea, Title3 } from "@fluentui/react-components";
import { Citation, QuestionResponse } from "../api";

type SourceDebugPanelProps = {
  selectedCitation: Citation | null;
  latestResponse: QuestionResponse | null;
};

/**
 * Right workbench pane.
 *
 * The source section makes citations inspectable. The debug section exposes the
 * current RAG trace so retrieval/provider behavior is visible during development.
 */
export function SourceDebugPanel({ selectedCitation, latestResponse }: SourceDebugPanelProps) {
  return (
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
      {latestResponse ? (
        <Card>
          <Text>Provider: {latestResponse.trace.provider}</Text>
          <Text>Model: {latestResponse.trace.model}</Text>
          <pre>{JSON.stringify(latestResponse.trace.timings_ms, null, 2)}</pre>
        </Card>
      ) : (
        <Text>Retrieval trace appears after the first answer.</Text>
      )}
    </aside>
  );
}

