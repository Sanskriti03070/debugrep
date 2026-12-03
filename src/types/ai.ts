import type { RepositoryFiles } from "./problem";

// A single message in a conversation.
export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: number;
}

// Current state of the candidate's repository.
export interface WorkspaceSnapshot {
  files: RepositoryFiles;
  activeFile: string;
}

// An independent conversation for a problem attempt.
export interface ChatSession {
  id: string;
  problemId: string;
  attemptId: string;
  messages: ChatMessage[];
  createdAt: number;
  updatedAt: number;
}

// Data sent from the frontend to our backend.
export interface ChatRequest {
  sessionId: string;
  problemId: string;
  message: string;
  workspace: WorkspaceSnapshot;
}

// Data returned by our backend.
export interface ChatResponse {
  sessionId: string;
  message: ChatMessage;
}