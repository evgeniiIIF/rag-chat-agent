import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";

import type { ChatMessage, ChatTurn } from "./types";

import { getSessionId, resetSessionId } from "./session";
import { useChat, useHistory, useResetSession } from "./stores/useChat";

/** Модель ленты: состояние, эффекты и действия страницы чата. */
export interface ChatPageModel {
  messages: ChatMessage[]; // лента «вопрос — ответ»
  draft: string; // текст в поле ввода
  setDraft: (value: string) => void; // ввод текста
  isPending: boolean; // ответ ещё идёт: поле и кнопка заблокированы
  canSend: boolean; // есть непустой текст и нет активного запроса
  historyError: boolean; // историю не удалось загрузить
  retryHistory: () => void; // повторная загрузка истории
  resetError: boolean; // старую сессию не удалось сбросить на сервере
  inputRef: RefObject<HTMLInputElement>; // поле ввода: фокус
  scrollRef: RefObject<HTMLDivElement>; // лента: автоскролл вниз
  send: () => void; // отправить вопрос
  clearChat: () => void; // «Новый чат»: новый session_id + сброс старого
}

const FAILED_ANSWER = "Не удалось получить ответ. Попробуйте ещё раз."; // текст ошибки агента

/** Реплика из истории сервера -> сообщение ленты (у ответа есть шаги). */
const fromHistory = (turn: ChatTurn, index: number): ChatMessage => ({
  id: `h${String(index)}`,
  role: turn.role,
  text: turn.content,
  response: turn.role === "assistant" ? { answer: turn.content, steps: turn.steps } : undefined,
});

export function useChatPage(): ChatPageModel {
  const [messages, setMessages] = useState<ChatMessage[]>([]); // лента: вопрос + ответ
  const [draft, setDraft] = useState(""); // текст в поле ввода
  const [sessionId, setSessionId] = useState(getSessionId); // id сессии: читаем localStorage один раз при монтировании
  const idSeq = useRef(0); // счётчик id сообщений: стабильный ключ списка
  const nextId = (): string => `m${String(++idSeq.current)}`; // id нового сообщения
  const inputRef = useRef<HTMLInputElement>(null); // фокус в поле и возврат после ответа
  const scrollRef = useRef<HTMLDivElement>(null); // контейнер, который докручиваем вниз
  const seededFor = useRef<string | null>(null); // сессия, историю которой уже показали
  const historyQuery = useHistory(sessionId); // GET /session/history
  const { mutateAsync: sendTurn, isPending } = useChat(); // POST /chat
  const resetSession = useResetSession(); // POST /session/reset для старой сессии

  // история приходит асинхронно: засеваем ленту один раз на сессию и не затираем живую переписку
  useEffect(() => {
    if (historyQuery.data === undefined || seededFor.current === sessionId) return;
    seededFor.current = sessionId;
    setMessages((prev) => (prev.length > 0 ? prev : historyQuery.data.messages.map(fromHistory)));
  }, [historyQuery.data, sessionId]);

  // новый вопрос или «печатает…» — держим последнее сообщение в поле зрения
  useEffect(() => {
    const el = scrollRef.current;
    if (el !== null) el.scrollTop = el.scrollHeight;
  }, [messages, isPending]);

  // фокус возвращаем после любого рендера: пользователь пришёл задавать вопрос
  useLayoutEffect(() => {
    const el = inputRef.current;
    if (el !== null && document.activeElement !== el) {
      el.focus({ preventScroll: true });
    }
  });

  const canSend = draft.trim().length > 0 && !isPending; // пустое не отправляем, второй запрос — тоже

  async function ask(): Promise<void> {
    const question = draft.trim();
    if (!question || isPending) return;
    setDraft("");
    inputRef.current?.focus({ preventScroll: true });
    setMessages((prev) => [...prev, { id: nextId(), role: "user", text: question }]);
    try {
      const response = await sendTurn({ question, session_id: sessionId });
      setMessages((prev) => [
        ...prev,
        { id: nextId(), role: "assistant", text: response.answer, response },
      ]);
    } catch {
      setMessages((prev) => [...prev, { id: nextId(), role: "assistant", text: FAILED_ANSWER }]);
    }
  }

  function clearChat(): void {
    const oldSession = sessionId; // сбрасываем на сервере именно её
    const fresh = resetSessionId(); // новый id в localStorage: следующая загрузка истории пустая
    seededFor.current = null;
    setSessionId(fresh);
    setMessages([]);
    setDraft("");
    resetSession.mutate(oldSession);
  }

  return {
    messages,
    draft,
    setDraft,
    isPending,
    canSend,
    historyError: historyQuery.isError,
    retryHistory: () => void historyQuery.refetch(),
    resetError: resetSession.isError,
    inputRef,
    scrollRef,
    send: () => void ask(),
    clearChat,
  };
}
