import { QuestionResponse } from "./api";

/**
 * One user question and its eventual result.
 *
 * The UI appends a pending turn immediately so the user gets instant feedback,
 * then replaces it with either a response or an error after the backend returns.
 */
export type ChatTurn = {
  question: string;
  response?: QuestionResponse;
  error?: string;
};

