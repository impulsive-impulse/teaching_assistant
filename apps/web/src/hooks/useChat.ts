import { useState } from "react";
import { askQuestion, Citation } from "../api";
import { ChatTurn } from "../types";

/**
 * Owns question composition and chat turns for the active book.
 *
 * The hook receives the active book ID from `useBooks` so it stays focused on
 * question/answer behavior rather than book selection.
 */
export function useChat(activeBookId: string, onFirstCitation: (citation: Citation | null) => void) {
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [busy, setBusy] = useState(false);

  /**
   * Sends the current question to the backend and updates the last optimistic
   * chat turn with either the answer or a user-visible error.
   */
  async function askActiveBook() {
    if (!activeBookId || !question.trim()) {
      return;
    }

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
      onFirstCitation(response.citations[0] ?? null);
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

  return {
    question,
    setQuestion,
    turns,
    busy,
    askActiveBook,
  };
}

