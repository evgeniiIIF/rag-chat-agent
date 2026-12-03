import { describe, expect, it } from "vitest";
import { chatHistorySchema, chatRequestSchema, chatResponseSchema } from "@/features/chat";

describe("chat zod schemas", () => {
  it("parses an answer with ordered steps", () => {
    const parsed = chatResponseSchema.parse({
      answer: "С 2017 года.",
      steps: ["Нашёл фрагмент", "Сформировал ответ"],
    });

    expect(parsed.answer).toBe("С 2017 года.");
    expect(parsed.steps).toEqual(["Нашёл фрагмент", "Сформировал ответ"]);
  });

  it("rejects a response without steps", () => {
    expect(() => chatResponseSchema.parse({ answer: "С 2017 года." })).toThrow();
  });

  it("validates question length in request", () => {
    expect(() => chatRequestSchema.parse({ question: "", session_id: "session-1" })).toThrow();
    expect(() => chatRequestSchema.parse({ question: "   ", session_id: "session-1" })).toThrow();
    expect(() =>
      chatRequestSchema.parse({ question: "x".repeat(2001), session_id: "session-1" }),
    ).toThrow();
    expect(() =>
      chatRequestSchema.parse({ question: "x".repeat(2000), session_id: "session-1" }),
    ).not.toThrow();
  });

  it("accepts an answer longer than the question limit in history", () => {
    const parsed = chatHistorySchema.parse({
      session_id: "session-1",
      messages: [
        { role: "user", content: "Короткий вопрос", steps: [] },
        { role: "assistant", content: "x".repeat(5000), steps: ["Нашёл фрагмент"] },
      ],
    });

    expect(parsed.messages[1]?.content).toHaveLength(5000);
    expect(parsed.messages[1]?.steps).toEqual(["Нашёл фрагмент"]);
  });

  it("requires a bounded session_id", () => {
    expect(() => chatRequestSchema.parse({ question: "q" })).toThrow();
    expect(() => chatRequestSchema.parse({ question: "q", session_id: "" })).toThrow();
    expect(() => chatRequestSchema.parse({ question: "q", session_id: "x".repeat(65) })).toThrow();
    expect(() => chatRequestSchema.parse({ question: "q", session_id: "session-1" })).not.toThrow();
  });
});
