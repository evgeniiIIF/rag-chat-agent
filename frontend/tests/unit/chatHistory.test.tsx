import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ChatPage } from "@/pages/ChatPage";

const SESSION_KEY = "rag_chat_session_id";
const OLD_SESSION = "session-old";

const HISTORY = {
  session_id: OLD_SESSION,
  messages: [
    { role: "user", content: "Исторический вопрос", steps: [] },
    { role: "assistant", content: "Исторический ответ", steps: ["Нашёл фрагмент"] },
  ],
};

const fetchMock = vi.fn();

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function pathOf(input: RequestInfo | URL): string {
  if (typeof input === "string") return new URL(input, "http://localhost").pathname;
  if (input instanceof URL) return input.pathname;
  return new URL(input.url).pathname;
}

function queryOf(input: RequestInfo | URL): URL {
  if (typeof input === "string") return new URL(input, "http://localhost");
  if (input instanceof URL) return input;
  return new URL(input.url);
}

function renderPage(): void {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <ChatPage />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
  localStorage.setItem(SESSION_KEY, OLD_SESSION);
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
  fetchMock.mockImplementation((input: RequestInfo | URL) => {
    const path = pathOf(input);
    if (path === "/api/session/history") {
      const sessionId = queryOf(input).searchParams.get("session_id");
      const messages = sessionId === OLD_SESSION ? HISTORY.messages : [];
      return Promise.resolve(jsonResponse({ session_id: sessionId, messages }));
    }
    if (path === "/api/session/reset") return Promise.resolve(jsonResponse({ status: "ok" }));
    if (path === "/api/chat") return Promise.resolve(jsonResponse({ answer: "Новый ответ", steps: [] }));
    return Promise.resolve(jsonResponse({ detail: "not found" }, 404));
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("ChatPage history", () => {
  it("restores turns and steps from the server", async () => {
    renderPage();

    expect(await screen.findByText("Исторический вопрос")).toBeInTheDocument();
    expect(screen.getByText("Исторический ответ")).toBeInTheDocument();
    expect(screen.getByText("Шаги (1)")).toBeInTheDocument();
  });

  it("starts a new chat and resets the previous session on the server", async () => {
    renderPage();
    expect(await screen.findByText("Исторический ответ")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Новый чат" }));

    await waitFor(() => {
      expect(screen.getByText("Задайте вопрос")).toBeInTheDocument();
    });
    expect(localStorage.getItem(SESSION_KEY)).not.toBe(OLD_SESSION);

    await waitFor(() => {
      const resetCall = fetchMock.mock.calls.find(([input]) => pathOf(input as RequestInfo | URL) === "/api/session/reset");
      expect(resetCall).toBeDefined();
      expect(String(resetCall?.[0])).toContain(`session_id=${OLD_SESSION}`);
    });
  });

  it("shows a retry banner when history loading fails", async () => {
    let historyCalls = 0;
    fetchMock.mockImplementation((input: RequestInfo | URL) => {
      const path = pathOf(input);
      if (path === "/api/session/history") {
        historyCalls += 1;
        if (historyCalls === 1) return Promise.resolve(jsonResponse({ detail: "boom" }, 500));
        return Promise.resolve(jsonResponse({ session_id: OLD_SESSION, messages: [] }));
      }
      return Promise.resolve(jsonResponse({ status: "ok" }));
    });

    renderPage();

    expect(await screen.findByText("Не удалось загрузить историю")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Повторить" }));

    expect(await screen.findByText("Задайте вопрос")).toBeInTheDocument();
  });
});
