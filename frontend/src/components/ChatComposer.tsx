import type { JSX, RefObject } from "react";

import { QUESTION_MAX_CHARS } from "@/features/chat";
import { UIButton, UIInput } from "@/shared/ui";

export interface ChatComposerProps {
  draft: string; // текст в поле ввода
  canSend: boolean; // непустой текст и нет активного запроса
  isPending: boolean; // ответ ещё идёт
  inputRef: RefObject<HTMLInputElement>; // фокус возвращается в это поле
  onDraftChange: (value: string) => void; // ввод
  onSend: () => void; // отправка вопроса
}

/** Нижняя строка ввода: поле, кнопка отправки, Enter без Shift. */
export function ChatComposer({
  draft,
  canSend,
  isPending,
  inputRef,
  onDraftChange,
  onSend,
}: ChatComposerProps): JSX.Element {
  return (
    <footer className="app-footer border-t border-slate-800 bg-slate-900 px-4 py-3 sm:px-4 sm:py-4">
      <div className="relative mx-auto max-w-3xl">
        <UIInput
          ref={inputRef}
          value={draft}
          onChange={(event) => {
            onDraftChange(event.target.value);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              if (canSend) onSend();
            }
          }}
          placeholder="Задайте вопрос..."
          maxLength={QUESTION_MAX_CHARS}
          className="pr-16 sm:pr-16"
        />
        <UIButton
          type="button"
          aria-label="Отправить"
          aria-busy={isPending}
          disabled={!canSend}
          onClick={() => {
            if (canSend) onSend();
          }}
          className="absolute right-2 top-1/2 h-11 w-11 -translate-y-1/2 !p-0 sm:h-10 sm:w-10"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 24 24"
            fill="currentColor"
            aria-hidden="true"
            className="h-6 w-6 sm:h-5 sm:w-5"
          >
            <path d="M3.478 2.404a.75.75 0 00-.926.941l2.432 7.905H13.5a.75.75 0 010 1.5H4.984l-2.432 7.905a.75.75 0 00.926.94 60.519 60.519 0 0018.445-8.986.75.75 0 000-1.218A60.517 60.517 0 003.478 2.404z" />
          </svg>
        </UIButton>
      </div>
    </footer>
  );
}
