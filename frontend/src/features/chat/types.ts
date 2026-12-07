import { z } from "zod";

/** Контракт /chat: только ответ и журнал шагов. */
export const chatResponseSchema = z.object({
  answer: z.string(),
  steps: z.array(z.string()),
});

export type ChatResponse = z.infer<typeof chatResponseSchema>;

/** Лимит вопроса совпадает с backend (константа `QUESTION_MAX_CHARS`): больше — 422. */
export const QUESTION_MAX_CHARS = 2000;

/** Вопрос и сессия: история живёт на сервере, клиент её не присылает. */
export const chatRequestSchema = z.object({
  question: z.string().trim().min(1).max(QUESTION_MAX_CHARS),
  session_id: z
    .string()
    .min(1)
    .max(64)
    .regex(/^[A-Za-z0-9_-]+$/),
});

export type ChatRequest = z.infer<typeof chatRequestSchema>;

/**
 * Сообщение истории: роль, текст и шаги ответа.
 * Лимит только на вопрос: длину ответа агента backend не ограничивает (data-model.md),
 * поэтому max здесь сломал бы разбор всей истории на длинном ответе.
 */
export const chatTurnSchema = z.object({
  role: z.enum(["user", "assistant"]),
  content: z.string().min(1),
  steps: z.array(z.string()),
});

export type ChatTurn = z.infer<typeof chatTurnSchema>;

export const chatHistorySchema = z.object({
  session_id: z.string(),
  messages: z.array(chatTurnSchema),
});

export type ChatHistory = z.infer<typeof chatHistorySchema>;

/** Ответ сброса сессии. */
export const resetResponseSchema = z.object({ status: z.literal("ok") });

export type ResetResponse = z.infer<typeof resetResponseSchema>;

/** Сообщение в ленте: роль, текст и (для ответа) полный контракт `/chat`. */
export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  response?: ChatResponse;
}
