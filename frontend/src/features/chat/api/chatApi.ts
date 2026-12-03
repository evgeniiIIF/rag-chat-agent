import { httpClient } from "@/shared/api";
import {
  chatHistorySchema,
  chatResponseSchema,
  resetResponseSchema,
  type ChatHistory,
  type ChatRequest,
  type ChatResponse,
  type ResetResponse,
} from "../types";

export async function postChat(payload: ChatRequest): Promise<ChatResponse> {
  return httpClient.send(chatResponseSchema, {
    method: "POST",
    path: "/chat",
    body: payload,
  });
}

export async function getHistory(sessionId: string): Promise<ChatHistory> {
  return httpClient.send(chatHistorySchema, {
    method: "GET",
    path: `/session/history?session_id=${encodeURIComponent(sessionId)}`,
  });
}

export async function resetSession(sessionId: string): Promise<ResetResponse> {
  return httpClient.send(resetResponseSchema, {
    method: "POST",
    path: `/session/reset?session_id=${encodeURIComponent(sessionId)}`,
  });
}
