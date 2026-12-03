import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getHistory, postChat, resetSession } from "../api/chatApi";
import type { ChatHistory, ChatRequest, ChatResponse, ResetResponse } from "../types";

export function useChat() {
  return useMutation<ChatResponse, Error, ChatRequest>({
    mutationFn: (payload) => postChat(payload),
  });
}

export function useHistory(sessionId: string) {
  return useQuery<ChatHistory>({
    queryKey: ["history", sessionId],
    queryFn: () => getHistory(sessionId),
  });
}

export function useResetSession() {
  const queryClient = useQueryClient();
  return useMutation<ResetResponse, Error, string>({
    mutationFn: resetSession,
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: ["history"] });
    },
  });
}
